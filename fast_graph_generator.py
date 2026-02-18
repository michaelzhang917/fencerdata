import sqlite3
import json
import time
from collections import defaultdict

def generate_graph_from_database():
    """Generate graph data much faster using database queries"""
    
    print("Connecting to database...")
    conn = sqlite3.connect('fencer_data.db')
    
    # Get all fencers
    print("Loading fencers...")
    fencers = conn.execute('''
        SELECT id, name, url, year, history_count 
        FROM fencers 
        ORDER BY id
    ''').fetchall()
    
    # Create nodes
    nodes = []
    fencer_map = {}
    
    for fencer_id, name, url, year, history_count in fencers:
        nodes.append({
            'id': fencer_id,
            'name': name,
            'year': year,
            'history_count': history_count,
            'url': url
        })
        fencer_map[fencer_id] = {
            'name': name,
            'year': year,
            'history_count': history_count
        }
    
    print(f"Created {len(nodes)} nodes")
    
    # Get all connections between fencers in our dataset
    print("Loading connections...")
    connections = conn.execute('''
        SELECT DISTINCT 
            f1.id as fencer1_id,
            f2.id as fencer2_id,
            b1.event_name,
            b1.event_date,
            b1.score,
            b1.event_type
        FROM bouts b1
        JOIN fencers f1 ON b1.fencer_id = f1.id
        JOIN bouts b2 ON b1.opponent_name = b2.opponent_name 
            AND b1.event_name = b2.event_name 
            AND b1.event_date = b2.event_date
        JOIN fencers f2 ON b2.fencer_id = f2.id
        WHERE f1.id < f2.id  -- Avoid duplicate edges
    ''').fetchall()
    
    # Create edges
    edges = []
    edge_count = 0
    
    for fencer1_id, fencer2_id, event_name, event_date, score, event_type in connections:
        edges.append({
            'from': fencer1_id,
            'to': fencer2_id,
            'event_name': event_name or '',
            'event_date': event_date or '',
            'score': score or '',
            'event_type': event_type or ''
        })
        edge_count += 1
    
    print(f"Created {len(edges)} edges")
    
    # Get search data (for the JavaScript interface)
    search_data = {}
    for fencer_id, name, url, year, history_count in fencers:
        search_data[fencer_id] = {
            'name': name,
            'year': year,
            'history_count': history_count
        }
    
    conn.close()
    
    return nodes, edges, search_data

def create_fast_interactive_interface(nodes, edges, search_data):
    """Create the HTML interface with optimized data loading"""
    
    # Prepare data for JavaScript
    nodes_data = json.dumps(nodes)
    edges_data = json.dumps(edges)
    search_data_json = json.dumps(search_data)
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Women's Fencer Network Graph (Fast)</title>
        <script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 1400px;
                margin: 0 auto;
                background-color: white;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                overflow: hidden;
            }}
            .header {{
                background-color: #007bff;
                color: white;
                padding: 20px;
                text-align: center;
            }}
            .content {{
                display: flex;
                height: 800px;
            }}
            .sidebar {{
                width: 350px;
                background-color: #f8f9fa;
                padding: 20px;
                border-right: 1px solid #ddd;
                overflow-y: auto;
            }}
            .graph-container {{
                flex: 1;
                position: relative;
            }}
            #graph {{
                width: 100%;
                height: 100%;
                border: none;
            }}
            .search-box {{
                width: 100%;
                padding: 12px;
                font-size: 16px;
                border: 2px solid #ddd;
                border-radius: 6px;
                margin-bottom: 15px;
                box-sizing: border-box;
            }}
            .search-button {{
                background-color: #007bff;
                color: white;
                padding: 12px 24px;
                border: none;
                border-radius: 6px;
                cursor: pointer;
                font-size: 16px;
                width: 100%;
                margin-bottom: 20px;
            }}
            .search-button:hover {{
                background-color: #0056b3;
            }}
            .results {{
                margin-top: 20px;
            }}
            .fencer-result {{
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 15px;
                margin-bottom: 10px;
                cursor: pointer;
                transition: background-color 0.2s;
            }}
            .fencer-result:hover {{
                background-color: #e9ecef;
            }}
            .fencer-result.selected {{
                background-color: #007bff;
                color: white;
            }}
            .fencer-name {{
                font-weight: bold;
                margin-bottom: 5px;
            }}
            .fencer-details {{
                font-size: 14px;
                opacity: 0.8;
            }}
            .instructions {{
                background-color: #e7f3ff;
                padding: 15px;
                border-radius: 6px;
                margin-bottom: 20px;
                font-size: 14px;
            }}
            .stats {{
                background-color: #f8f9fa;
                padding: 15px;
                border-radius: 6px;
                margin-bottom: 20px;
                font-size: 14px;
            }}
            .loading {{
                text-align: center;
                padding: 20px;
                color: #666;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Women's Fencer Network Graph (Fast)</h1>
                <p>Interactive visualization using database backend</p>
            </div>
            
            <div class="content">
                <div class="sidebar">
                    <div class="instructions">
                        <h3>How to use:</h3>
                        <ul>
                            <li>Search for a fencer by name</li>
                            <li>Click on a fencer to highlight them</li>
                            <li>Click on any node in the graph to focus</li>
                            <li>Hover over nodes for details</li>
                            <li>Drag nodes to rearrange</li>
                        </ul>
                    </div>
                    
                    <div class="stats">
                        <h3>Dataset Stats:</h3>
                        <p>Total Fencers: {len(nodes):,}</p>
                        <p>Total Connections: {len(edges):,}</p>
                        <p>Loading: Database optimized</p>
                    </div>
                    
                    <h3>Search Fencers</h3>
                    <input type="text" id="searchInput" class="search-box" placeholder="Enter fencer name...">
                    <button onclick="searchFencers()" class="search-button">Search</button>
                    
                    <div id="searchResults" class="results"></div>
                </div>
                
                <div class="graph-container">
                    <div id="graph">
                        <div class="loading">Loading graph...</div>
                    </div>
                </div>
            </div>
        </div>
        
        <script>
            // Data loaded from database
            const nodesData = {nodes_data};
            const edgesData = {edges_data};
            const searchData = {search_data_json};
            
            // Create nodes for vis.js
            const nodes = new vis.DataSet(nodesData.map(node => ({{
                id: node.id,
                label: node.name,
                title: `Name: ${{node.name}}<br>Birth Year: ${{node.year || 'Unknown'}}<br>Bouts: ${{node.history_count}}`,
                size: Math.min(20 + node.history_count / 10, 50),
                color: getNodeColor(node.year),
                font: {{ size: 12 }}
            }})));
            
            // Create edges for vis.js
            const edges = new vis.DataSet(edgesData.map(edge => ({{
                from: edge.from,
                to: edge.to,
                title: `Event: ${{edge.event_name}}<br>Date: ${{edge.event_date}}<br>Score: ${{edge.score}}`,
                width: 1,
                color: {{ color: '#666666' }}
            }})));
            
            // Create network
            const container = document.getElementById('graph');
            const data = {{ nodes: nodes, edges: edges }};
            const options = {{
                physics: {{
                    forceAtlas2Based: {{
                        gravitationalConstant: -50,
                        centralGravity: 0.01,
                        springLength: 100,
                        springConstant: 0.08
                    }},
                    maxVelocity: 50,
                    minVelocity: 0.1,
                    solver: 'forceAtlas2Based',
                    timestep: 0.35
                }},
                interaction: {{
                    hover: true,
                    navigationButtons: true,
                    keyboard: true
                }},
                edges: {{
                    smooth: {{ type: 'continuous' }}
                }}
            }};
            
            const network = new vis.Network(container, data, options);
            
            // Node color function
            function getNodeColor(year) {{
                if (!year || year === '') return '#cccccc';
                try {{
                    year = parseFloat(year);
                    if (year < 1990) return '#ff6b6b';
                    if (year < 2000) return '#4ecdc4';
                    if (year < 2010) return '#45b7d1';
                    return '#96ceb4';
                }} catch {{
                    return '#cccccc';
                }}
            }}
            
            // Fast search function using pre-loaded data
            function searchFencers() {{
                const searchTerm = document.getElementById('searchInput').value.toLowerCase();
                const resultsDiv = document.getElementById('searchResults');
                resultsDiv.innerHTML = '';
                
                if (searchTerm.length < 2) {{
                    resultsDiv.innerHTML = '<p>Please enter at least 2 characters to search.</p>';
                    return;
                }}
                
                const matches = [];
                for (const [fencerId, data] of Object.entries(searchData)) {{
                    if (data.name.toLowerCase().includes(searchTerm)) {{
                        matches.push({{fencerId: parseInt(fencerId), ...data}});
                    }}
                }}
                
                if (matches.length === 0) {{
                    resultsDiv.innerHTML = '<p>No fencers found matching your search.</p>';
                    return;
                }}
                
                // Sort by relevance and name
                matches.sort((a, b) => {{
                    const aExact = a.name.toLowerCase().startsWith(searchTerm);
                    const bExact = b.name.toLowerCase().startsWith(searchTerm);
                    if (aExact && !bExact) return -1;
                    if (!aExact && bExact) return 1;
                    return a.name.localeCompare(b.name);
                }});
                
                // Display results
                matches.slice(0, 15).forEach(fencer => {{
                    const div = document.createElement('div');
                    div.className = 'fencer-result';
                    div.innerHTML = `
                        <div class="fencer-name">${{fencer.name}}</div>
                        <div class="fencer-details">
                            Birth Year: ${{fencer.year || 'Unknown'}} | 
                            Bouts: ${{fencer.history_count}}
                        </div>
                    `;
                    div.onclick = () => highlightFencer(fencer.fencerId);
                    resultsDiv.appendChild(div);
                }});
                
                if (matches.length > 15) {{
                    const moreDiv = document.createElement('div');
                    moreDiv.innerHTML = `<p>... and ${{matches.length - 15}} more results.</p>`;
                    resultsDiv.appendChild(moreDiv);
                }}
            }}
            
            // Highlight fencer in graph
            function highlightFencer(fencerId) {{
                // Focus on the node
                network.focus(fencerId, {{ scale: 1.5 }});
                
                // Highlight the node
                network.selectNodes([fencerId]);
                
                // Update search results styling
                document.querySelectorAll('.fencer-result').forEach(el => el.classList.remove('selected'));
                event.target.closest('.fencer-result').classList.add('selected');
            }}
            
            // Network events
            network.on('click', function(params) {{
                if (params.nodes.length > 0) {{
                    const nodeId = params.nodes[0];
                    const node = nodesData.find(n => n.id === nodeId);
                    if (node) {{
                        console.log('Clicked on:', node.name);
                    }}
                }}
            }});
            
            // Allow Enter key to trigger search
            document.getElementById('searchInput').addEventListener('keypress', function(e) {{
                if (e.key === 'Enter') {{
                    searchFencers();
                }}
            }});
        </script>
    </body>
    </html>
    """
    
    with open("fencer_fast_graph.html", "w") as f:
        f.write(html_content)
    
    print("Fast interactive graph saved to: fencer_fast_graph.html")

def main():
    """Main function to create the fast graph"""
    start_time = time.time()
    
    print("Generating fast graph from database...")
    nodes, edges, search_data = generate_graph_from_database()
    
    print("Creating interactive interface...")
    create_fast_interactive_interface(nodes, edges, search_data)
    
    end_time = time.time()
    print(f"\nGraph creation completed in {end_time - start_time:.2f} seconds!")
    print("Open 'fencer_fast_graph.html' in your browser to explore the network.")

if __name__ == "__main__":
    main() 