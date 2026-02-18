import pandas as pd
import ast
import json
import re

def normalize_name(name):
    """Normalize name for comparison"""
    name = re.sub(r'\s+', ' ', name.strip()).lower()
    name = re.sub(r'[^\w\s]', '', name)
    return name

def create_simple_graph():
    """Create a simple interactive web graph of fencer connections"""
    
    print("Loading final women-only dataset...")
    df = pd.read_csv("WF_fencer_rankings_1980_plus_women_only_final.csv")
    print(f"Loaded {len(df)} fencers")
    
    # Convert history to actual list
    df['history'] = df['history'].apply(ast.literal_eval)
    
    # Create nodes and edges data
    nodes = []
    edges = []
    
    print("Processing fencer connections...")
    
    for idx, row in df.iterrows():
        # Add node
        nodes.append({
            'id': idx,
            'name': row['name'],
            'year': row['year'],
            'history_count': len(row['history'])
        })
        
        # Add edges (opponent relationships)
        for bout in row['history']:
            opponent_name = bout.get('opponent', '')
            if opponent_name:
                # Find opponent in dataset
                opponent_match = df[df['name'] == opponent_name]
                if not opponent_match.empty:
                    opponent_id = opponent_match.index[0]
                    if idx != opponent_id:  # Avoid self-loops
                        edges.append({
                            'from': idx,
                            'to': opponent_id,
                            'event': bout.get('event_name', ''),
                            'score': bout.get('score', '')
                        })
    
    print(f"Created graph with {len(nodes)} nodes and {len(edges)} edges")
    
    # Create HTML file
    create_html_interface(nodes, edges)
    
    return nodes, edges

def create_html_interface(nodes, edges):
    """Create a simple HTML interface"""
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Fencer Network Graph</title>
        <script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .container {{ max-width: 1200px; margin: 0 auto; }}
            .search {{ margin-bottom: 20px; }}
            #searchInput {{ padding: 10px; width: 300px; }}
            #graph {{ width: 100%; height: 600px; border: 1px solid #ccc; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Women's Fencer Network Graph</h1>
            <div class="search">
                <input type="text" id="searchInput" placeholder="Search fencer...">
                <button onclick="searchFencer()">Search</button>
            </div>
            <div id="graph"></div>
        </div>
        
        <script>
            const nodesData = {json.dumps(nodes)};
            const edgesData = {json.dumps(edges)};
            
            // Create vis.js nodes
            const nodes = new vis.DataSet(nodesData.map(node => ({{
                id: node.id,
                label: node.name,
                title: `${{node.name}} (b. ${{node.year}}) - ${{node.history_count}} bouts`,
                size: Math.min(20 + node.history_count / 5, 40)
            }})));
            
            // Create vis.js edges
            const edges = new vis.DataSet(edgesData.map(edge => ({{
                from: edge.from,
                to: edge.to,
                title: `${{edge.event}} - ${{edge.score}}`
            }})));
            
            // Create network
            const container = document.getElementById('graph');
            const data = {{ nodes: nodes, edges: edges }};
            const options = {{
                physics: {{ enabled: true }},
                interaction: {{ hover: true }}
            }};
            
            const network = new vis.Network(container, data, options);
            
            function searchFencer() {{
                const searchTerm = document.getElementById('searchInput').value.toLowerCase();
                const node = nodesData.find(n => n.name.toLowerCase().includes(searchTerm));
                if (node) {{
                    network.focus(node.id);
                    network.selectNodes([node.id]);
                }}
            }}
        </script>
    </body>
    </html>
    """
    
    with open("fencer_graph.html", "w") as f:
        f.write(html_content)
    
    print("Graph saved to: fencer_graph.html")

if __name__ == "__main__":
    nodes, edges = create_simple_graph()
    print("Graph creation complete!")
    print("Open 'fencer_graph.html' in your browser to view the network.") 