import pandas as pd
import ast
import json
from datetime import datetime
import networkx as nx
from pyvis.network import Network
import re

def extract_last_name(full_name):
    """Extract last name from full name"""
    name = full_name.strip()
    if ',' in name:
        return name.split(',')[0].strip()
    parts = name.split()
    if len(parts) > 1:
        return parts[-1]
    return name

def normalize_name(name):
    """Normalize name for comparison"""
    name = re.sub(r'\s+', ' ', name.strip()).lower()
    name = re.sub(r'[^\w\s]', '', name)
    return name

def create_fencer_graph():
    """Create an interactive web graph of fencer connections"""
    
    print("Loading final women-only dataset...")
    df = pd.read_csv("WF_fencer_rankings_1980_plus_women_only_final.csv")
    print(f"Loaded {len(df)} fencers")
    
    # Convert history to actual list
    df['history'] = df['history'].apply(ast.literal_eval)
    
    # Create a mapping of normalized names to fencer data
    fencer_map = {}
    for idx, row in df.iterrows():
        normalized_name = normalize_name(row['name'])
        fencer_map[normalized_name] = {
            'id': idx,
            'name': row['name'],
            'url': row['url'],
            'year': row['year'],
            'history': row['history']
        }
    
    # Create NetworkX graph
    G = nx.Graph()
    
    # Add nodes (fencers)
    print("Adding fencer nodes...")
    for normalized_name, fencer_data in fencer_map.items():
        G.add_node(fencer_data['id'], 
                  name=fencer_data['name'],
                  year=fencer_data['year'],
                  url=fencer_data['url'],
                  history_count=len(fencer_data['history']))
    
    # Add edges (opponent relationships)
    print("Adding opponent relationships...")
    edge_count = 0
    for normalized_name, fencer_data in fencer_map.items():
        fencer_id = fencer_data['id']
        fencer_year = fencer_data['year']
        
        for bout in fencer_data['history']:
            opponent_name = bout.get('opponent', '')
            if opponent_name:
                opponent_normalized = normalize_name(opponent_name)
                
                # Check if opponent is in our dataset
                if opponent_normalized in fencer_map:
                    opponent_data = fencer_map[opponent_normalized]
                    opponent_id = opponent_data['id']
                    opponent_year = opponent_data['year']
                    
                    # Only add edge if not already present
                    if not G.has_edge(fencer_id, opponent_id):
                        G.add_edge(fencer_id, opponent_id, 
                                 event_name=bout.get('event_name', ''),
                                 event_date=bout.get('event_date', ''),
                                 score=bout.get('score', ''),
                                 event_type=bout.get('event_type', ''))
                        edge_count += 1
    
    print(f"Created graph with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")
    
    # Create Pyvis network
    net = Network(height="800px", width="100%", bgcolor="#ffffff", font_color="#000000")
    net.from_nx(G)
    
    # Configure node appearance
    for node in net.nodes:
        # Node size based on number of bouts
        history_count = node.get('history_count', 0)
        node['size'] = min(20 + history_count // 10, 50)  # Size between 20-50
        
        # Node color based on birth year
        year = node.get('year', 2000)
        if pd.isna(year) or year == '':
            node['color'] = '#cccccc'  # Gray for unknown year
        else:
            try:
                year = float(year)
                if year < 1990:
                    node['color'] = '#ff6b6b'  # Red for older fencers
                elif year < 2000:
                    node['color'] = '#4ecdc4'  # Teal for 90s
                elif year < 2010:
                    node['color'] = '#45b7d1'  # Blue for 2000s
                else:
                    node['color'] = '#96ceb4'  # Green for 2010s
            except:
                node['color'] = '#cccccc'
        
        # Node title (tooltip)
        node['title'] = f"Name: {node['name']}<br>Birth Year: {node['year']}<br>Bouts: {history_count}"
    
    # Configure edge appearance
    for edge in net.edges:
        edge['width'] = 1
        edge['color'] = '#666666'
        edge['title'] = f"Event: {edge.get('event_name', 'Unknown')}<br>Date: {edge.get('event_date', 'Unknown')}<br>Score: {edge.get('score', 'Unknown')}"
    
    # Add physics configuration
    net.set_options("""
    var options = {
      "physics": {
        "forceAtlas2Based": {
          "gravitationalConstant": -50,
          "centralGravity": 0.01,
          "springLength": 100,
          "springConstant": 0.08
        },
        "maxVelocity": 50,
        "minVelocity": 0.1,
        "solver": "forceAtlas2Based",
        "timestep": 0.35
      },
      "interaction": {
        "hover": true,
        "navigationButtons": true,
        "keyboard": true
      },
      "edges": {
        "smooth": {
          "type": "continuous"
        }
      }
    }
    """)
    
    # Save the interactive graph
    output_file = "fencer_network_graph.html"
    net.save(output_file)
    print(f"Interactive graph saved to: {output_file}")
    
    # Create a simple search interface
    create_search_interface(fencer_map, output_file)
    
    return net, fencer_map

def create_search_interface(fencer_map, graph_file):
    """Create a simple HTML search interface"""
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Fencer Network Graph</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
                background-color: white;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            h1 {{
                color: #333;
                text-align: center;
                margin-bottom: 30px;
            }}
            .search-section {{
                margin-bottom: 30px;
                padding: 20px;
                background-color: #f8f9fa;
                border-radius: 8px;
            }}
            .search-box {{
                width: 100%;
                padding: 12px;
                font-size: 16px;
                border: 2px solid #ddd;
                border-radius: 6px;
                margin-bottom: 15px;
            }}
            .search-button {{
                background-color: #007bff;
                color: white;
                padding: 12px 24px;
                border: none;
                border-radius: 6px;
                cursor: pointer;
                font-size: 16px;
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
                background-color: #f8f9fa;
            }}
            .fencer-name {{
                font-weight: bold;
                color: #333;
                margin-bottom: 5px;
            }}
            .fencer-details {{
                color: #666;
                font-size: 14px;
            }}
            .graph-section {{
                margin-top: 30px;
            }}
            iframe {{
                width: 100%;
                height: 800px;
                border: none;
                border-radius: 8px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            .instructions {{
                background-color: #e7f3ff;
                padding: 15px;
                border-radius: 6px;
                margin-bottom: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Women's Fencer Network Graph</h1>
            
            <div class="instructions">
                <h3>How to use:</h3>
                <ul>
                    <li>Search for a fencer by name (partial matches work)</li>
                    <li>Click on a fencer result to highlight them in the graph</li>
                    <li>In the graph, click on any node to focus on that fencer</li>
                    <li>Hover over nodes to see details</li>
                    <li>Drag nodes to rearrange the network</li>
                </ul>
            </div>
            
            <div class="search-section">
                <h3>Search Fencers</h3>
                <input type="text" id="searchInput" class="search-box" placeholder="Enter fencer name...">
                <button onclick="searchFencers()" class="search-button">Search</button>
                
                <div id="searchResults" class="results"></div>
            </div>
            
            <div class="graph-section">
                <h3>Interactive Network Graph</h3>
                <iframe src="{graph_file}"></iframe>
            </div>
        </div>
        
        <script>
            const fencerData = {json.dumps({k: {'name': v['name'], 'year': v['year'], 'history_count': len(v['history'])} for k, v in fencer_map.items()})};
            
            function searchFencers() {{
                const searchTerm = document.getElementById('searchInput').value.toLowerCase();
                const resultsDiv = document.getElementById('searchResults');
                resultsDiv.innerHTML = '';
                
                if (searchTerm.length < 2) {{
                    resultsDiv.innerHTML = '<p>Please enter at least 2 characters to search.</p>';
                    return;
                }}
                
                const matches = [];
                for (const [normalizedName, data] of Object.entries(fencerData)) {{
                    if (normalizedName.includes(searchTerm) || data.name.toLowerCase().includes(searchTerm)) {{
                        matches.push({{normalizedName, ...data}});
                    }}
                }}
                
                if (matches.length === 0) {{
                    resultsDiv.innerHTML = '<p>No fencers found matching your search.</p>';
                    return;
                }}
                
                // Sort by relevance (exact matches first, then by name)
                matches.sort((a, b) => {{
                    const aExact = a.name.toLowerCase().includes(searchTerm);
                    const bExact = b.name.toLowerCase().includes(searchTerm);
                    if (aExact && !bExact) return -1;
                    if (!aExact && bExact) return 1;
                    return a.name.localeCompare(b.name);
                }});
                
                // Display results
                matches.slice(0, 20).forEach(fencer => {{
                    const div = document.createElement('div');
                    div.className = 'fencer-result';
                    div.innerHTML = `
                        <div class="fencer-name">${{fencer.name}}</div>
                        <div class="fencer-details">
                            Birth Year: ${{fencer.year || 'Unknown'}} | 
                            Total Bouts: ${{fencer.history_count}}
                        </div>
                    `;
                    div.onclick = () => highlightFencer(fencer.name);
                    resultsDiv.appendChild(div);
                }});
                
                if (matches.length > 20) {{
                    const moreDiv = document.createElement('div');
                    moreDiv.innerHTML = `<p>... and ${{matches.length - 20}} more results. Refine your search.</p>`;
                    resultsDiv.appendChild(moreDiv);
                }}
            }}
            
            function highlightFencer(fencerName) {{
                // This would integrate with the graph to highlight the selected fencer
                console.log('Selected fencer:', fencerName);
                // In a full implementation, this would communicate with the iframe
            }}
            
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
    
    with open("fencer_search_interface.html", "w") as f:
        f.write(html_content)
    
    print("Search interface saved to: fencer_search_interface.html")

if __name__ == "__main__":
    net, fencer_map = create_fencer_graph()
    print("\nGraph creation complete!")
    print("Open 'fencer_search_interface.html' in your browser to explore the network.") 