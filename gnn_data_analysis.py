import pandas as pd
import ast
import numpy as np
from datetime import datetime
import json

def analyze_fencing_data():
    """Analyze the fencing data structure and suggest GNN formats"""
    
    print("=== FENCING DATA ANALYSIS FOR GNN TRAINING ===\n")
    
    # Load data
    df = pd.read_csv('WF_fencer_rankings_1980_plus_women_only_final.csv')
    print(f"Dataset Overview:")
    print(f"- Total fencers: {len(df)}")
    print(f"- Columns: {df.columns.tolist()}")
    
    # Analyze history structure
    sample_history = ast.literal_eval(df.iloc[0]['history'])
    print(f"\nHistory Structure Analysis:")
    print(f"- Bouts per fencer (sample): {len(sample_history)}")
    print(f"- Fields per bout: {list(sample_history[0].keys())}")
    
    # Extract key statistics
    total_bouts = 0
    unique_events = set()
    unique_opponents = set()
    strength_values = []
    victory_chances = []
    
    for idx, row in df.head(100).iterrows():  # Sample first 100 fencers
        history = ast.literal_eval(row['history'])
        total_bouts += len(history)
        
        for bout in history:
            unique_events.add(bout['event_name'])
            unique_opponents.add(bout['opponent'])
            
            if bout['strength'].isdigit():
                strength_values.append(int(bout['strength']))
            
            if bout['victory_chance'].replace('%', '').replace('> ', '').isdigit():
                victory_chances.append(float(bout['victory_chance'].replace('%', '').replace('> ', '')))
    
    print(f"\nData Statistics (from sample):")
    print(f"- Total bouts: {total_bouts}")
    print(f"- Unique events: {len(unique_events)}")
    print(f"- Unique opponents: {len(unique_opponents)}")
    print(f"- Average strength: {np.mean(strength_values):.0f}")
    print(f"- Average victory chance: {np.mean(victory_chances):.1f}%")
    
    return df, sample_history

def suggest_gnn_formats(df, sample_history):
    """Suggest optimal data formats for GNN training"""
    
    print("\n=== RECOMMENDED GNN DATA FORMATS ===\n")
    
    # Format 1: Node-Edge Graph Structure
    print("1. NODE-EDGE GRAPH STRUCTURE")
    print("   Nodes: Fencers")
    print("   Edges: Matches between fencers")
    print("   Node Features:")
    print("     - Current strength rating")
    print("     - Birth year")
    print("     - Club affiliation")
    print("     - Country")
    print("     - Historical performance metrics")
    print("   Edge Features:")
    print("     - Match date")
    print("     - Event type/category")
    print("     - Match score")
    print("     - Difficulty level")
    print("     - Victory chance")
    print("     - Strength difference")
    
    # Format 2: Temporal Graph Structure
    print("\n2. TEMPORAL GRAPH STRUCTURE")
    print("   - Add time dimension to edges")
    print("   - Track fencer strength evolution over time")
    print("   - Use sliding windows for temporal features")
    print("   - Edge weights based on recency")
    
    # Format 3: Multi-Relational Graph
    print("\n3. MULTI-RELATIONAL GRAPH")
    print("   Edge Types:")
    print("     - 'defeated' (winner -> loser)")
    print("     - 'lost_to' (loser -> winner)")
    print("     - 'same_event' (participated in same tournament)")
    print("     - 'same_club' (training partners)")
    print("     - 'same_country' (national teammates)")
    
    return create_gnn_data_structures(df, sample_history)

def create_gnn_data_structures(df, sample_history):
    """Create example data structures for GNN training"""
    
    print("\n=== EXAMPLE DATA STRUCTURES ===\n")
    
    # 1. Node Features Matrix
    print("1. NODE FEATURES MATRIX")
    print("   Shape: [num_fencers, num_features]")
    print("   Features:")
    print("     - Current strength (normalized)")
    print("     - Age (derived from birth year)")
    print("     - Club encoding (one-hot)")
    print("     - Country encoding (one-hot)")
    print("     - Historical win rate")
    print("     - Average opponent strength")
    print("     - Number of matches")
    print("     - Recent performance trend")
    
    # 2. Edge Features Matrix
    print("\n2. EDGE FEATURES MATRIX")
    print("   Shape: [num_matches, num_edge_features]")
    print("   Features:")
    print("     - Match date (temporal encoding)")
    print("     - Event importance (A1, A2, A3, A4, B1, B2, C1, C2, etc.)")
    print("     - Score difference")
    print("     - Strength difference")
    print("     - Difficulty level")
    print("     - Bout type (Pool, DE, etc.)")
    print("     - Victory margin")
    
    # 3. Adjacency Matrix
    print("\n3. ADJACENCY MATRIX")
    print("   Shape: [num_fencers, num_fencers]")
    print("   Values:")
    print("     - 0: No direct match")
    print("     - 1: Direct match exists")
    print("     - Weighted: Based on match frequency/recency")
    
    # 4. Target Variables
    print("\n4. TARGET VARIABLES")
    print("   For Strength Prediction:")
    print("     - Current strength rating")
    print("     - Future strength rating (t+1, t+2, etc.)")
    print("   For Match Outcome Prediction:")
    print("     - Win probability")
    print("     - Expected score difference")
    print("     - Victory margin")
    
    return create_sample_implementation()

def create_sample_implementation():
    """Create a sample implementation structure"""
    
    print("\n=== SAMPLE IMPLEMENTATION STRUCTURE ===\n")
    
    sample_code = '''
# Recommended Data Structure for GNN Training

class FencingGraphDataset:
    def __init__(self, csv_path):
        self.df = pd.read_csv(csv_path)
        self.fencer_to_idx = {}
        self.idx_to_fencer = {}
        self.create_mappings()
        
    def create_mappings(self):
        """Create fencer ID mappings"""
        for idx, name in enumerate(self.df['name'].unique()):
            self.fencer_to_idx[name] = idx
            self.idx_to_fencer[idx] = name
    
    def get_node_features(self):
        """Extract node features for all fencers"""
        features = []
        for fencer_name in self.df['name'].unique():
            fencer_data = self.df[self.df['name'] == fencer_name].iloc[0]
            history = ast.literal_eval(fencer_data['history'])
            
            # Calculate features
            current_strength = self.get_current_strength(history)
            age = 2025 - fencer_data['year']
            win_rate = self.calculate_win_rate(history)
            avg_opponent_strength = self.calculate_avg_opponent_strength(history)
            
            features.append([
                current_strength / 3000,  # Normalized strength
                age / 20,  # Normalized age
                win_rate,
                avg_opponent_strength / 3000,  # Normalized
                len(history) / 100  # Normalized match count
            ])
        
        return np.array(features)
    
    def get_edge_features(self):
        """Extract edge features for all matches"""
        edges = []
        edge_features = []
        
        for _, row in self.df.iterrows():
            history = ast.literal_eval(row['history'])
            fencer_idx = self.fencer_to_idx[row['name']]
            
            for bout in history:
                opponent_name = bout['opponent']
                if opponent_name in self.fencer_to_idx:
                    opponent_idx = self.fencer_to_idx[opponent_name]
                    
                    # Create edge
                    edges.append([fencer_idx, opponent_idx])
                    
                    # Edge features
                    score_diff = self.parse_score(bout['score'])
                    strength_diff = (int(bout['strength']) - int(bout['opponent_strength'])) / 3000
                    event_importance = self.get_event_importance(bout['event_categories'])
                    
                    edge_features.append([
                        score_diff,
                        strength_diff,
                        event_importance,
                        self.encode_difficulty(bout['difficulty'])
                    ])
        
        return np.array(edges), np.array(edge_features)
    
    def get_targets(self):
        """Get target variables for training"""
        # For strength prediction
        strengths = []
        for fencer_name in self.df['name'].unique():
            fencer_data = self.df[self.df['name'] == fencer_name].iloc[0]
            history = ast.literal_eval(fencer_data['history'])
            current_strength = self.get_current_strength(history)
            strengths.append(current_strength / 3000)  # Normalized
        
        return np.array(strengths)
'''
    
    print(sample_code)
    
    print("\n=== RECOMMENDED FILE STRUCTURE ===\n")
    print("fencing_gnn/")
    print("├── data/")
    print("│   ├── raw/")
    print("│   │   └── WF_fencer_rankings_full.csv")
    print("│   ├── processed/")
    print("│   │   ├── node_features.npy")
    print("│   │   ├── edge_features.npy")
    print("│   │   ├── adjacency_matrix.npy")
    print("│   │   └── targets.npy")
    print("│   └── splits/")
    print("│       ├── train_indices.npy")
    print("│       ├── val_indices.npy")
    print("│       └── test_indices.npy")
    print("├── models/")
    print("│   ├── gnn_models.py")
    print("│   └── training.py")
    print("├── utils/")
    print("│   ├── data_processing.py")
    print("│   └── evaluation.py")
    print("└── configs/")
    print("    └── model_config.yaml")

if __name__ == "__main__":
    df, sample_history = analyze_fencing_data()
    suggest_gnn_formats(df, sample_history) 