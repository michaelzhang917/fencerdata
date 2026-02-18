import pandas as pd
import sqlite3
import ast
import os
import re
from datetime import datetime
from rapidfuzz import process, fuzz

def normalize_name(name):
    if not isinstance(name, str):
        return ''
    # Remove commas, extra spaces, lowercase
    name = name.replace(',', ' ')
    name = re.sub(r'\s+', ' ', name).strip().lower()
    return name

def create_database():
    """Convert CSV data to SQLite database for faster access"""
    
    print("Loading CSV data...")
    df = pd.read_csv("WF_fencer_rankings_1980_plus_women_only_final.csv")
    print(f"Loaded {len(df)} fencers")
    
    # --- Normalized name-to-ID map ---
    print("Creating a normalized name-to-ID lookup map...")
    name_to_id_map = {normalize_name(row['name']): idx for idx, row in df.iterrows()}
    all_names = list(name_to_id_map.keys())
    
    # --- Remove old DB to ensure a fresh start ---
    db_file = 'fencer_data.db'
    if os.path.exists(db_file):
        print(f"Removing existing database file: {db_file}")
        os.remove(db_file)

    # Create SQLite database
    conn = sqlite3.connect(db_file)
    
    # Create tables
    print("Creating database tables...")
    conn.execute('''
        CREATE TABLE IF NOT EXISTS fencers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            url TEXT,
            year REAL,
            history_count INTEGER
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS bouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fencer_id INTEGER,
            opponent_name TEXT,
            opponent_id INTEGER,
            event_name TEXT,
            event_date TEXT,
            event_type TEXT,
            score TEXT,
            bout_type TEXT,
            difficulty TEXT,
            country TEXT,
            seed INTEGER,
            rank INTEGER,
            rating TEXT,
            place INTEGER,
            club TEXT,
            opponent_strength REAL,
            strength REAL,
            change REAL,
            victory_chance REAL,
            FOREIGN KEY (fencer_id) REFERENCES fencers (id),
            FOREIGN KEY (opponent_id) REFERENCES fencers (id)
        )
    ''')
    
    # Insert fencers
    print("Inserting fencers...")
    fencer_data = []
    for idx, row in df.iterrows():
        fencer_data.append((
            idx,
            row['name'],
            row['url'],
            row['year'],
            len(ast.literal_eval(row['history']))
        ))
    conn.executemany('''
        INSERT INTO fencers (id, name, url, year, history_count)
        VALUES (?, ?, ?, ?, ?)
    ''', fencer_data)
    
    # Insert bouts (with normalized and fuzzy matching)
    print("Inserting bouts (with normalized & fuzzy matching)...")
    bout_data = []
    for idx, row in df.iterrows():
        try:
            history = ast.literal_eval(row['history'])
        except (ValueError, SyntaxError):
            print(f"Warning: Could not parse history for fencer ID {idx} ({row['name']}). Skipping.")
            continue
        for bout in history:
            opponent_name = bout.get('opponent')
            norm_opp = normalize_name(opponent_name)
            opponent_id = name_to_id_map.get(norm_opp)
            # Fuzzy match if not found
            if opponent_id is None and norm_opp:
                match, score, match_idx = process.extractOne(
                    norm_opp, all_names, scorer=fuzz.token_sort_ratio
                ) or (None, 0, None)
                if score >= 90:
                    opponent_id = name_to_id_map[match]
            bout_data.append((
                idx,  # fencer_id
                opponent_name or '',
                opponent_id,
                bout.get('event_name', ''),
                bout.get('event_date', ''),
                bout.get('event_type', ''),
                bout.get('score', ''),
                bout.get('bout', ''),
                bout.get('difficulty', ''),
                bout.get('country', ''),
                bout.get('seed'),
                bout.get('rank'),
                bout.get('rating', ''),
                bout.get('place'),
                bout.get('club', ''),
                bout.get('opponent_strength'),
                bout.get('strength'),
                bout.get('change'),
                bout.get('victory_chance')
            ))
    conn.executemany('''
        INSERT INTO bouts (
            fencer_id, opponent_name, opponent_id, event_name, event_date,
            event_type, score, bout_type, difficulty, country, seed, rank,
            rating, place, club, opponent_strength, strength, change, victory_chance
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', bout_data)
    
    # Create indexes for faster queries
    print("Creating indexes...")
    conn.execute('CREATE INDEX IF NOT EXISTS idx_fencers_name ON fencers(name)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_bouts_fencer_id ON bouts(fencer_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_bouts_opponent_id ON bouts(opponent_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_bouts_opponent_name ON bouts(opponent_name)')
    
    # Commit and close
    conn.commit()
    conn.close()
    
    print("Database created successfully!")
    print("Database file: fencer_data.db")
    
    # Show some statistics
    conn = sqlite3.connect('fencer_data.db')
    fencer_count = conn.execute('SELECT COUNT(*) FROM fencers').fetchone()[0]
    bout_count = conn.execute('SELECT COUNT(*) FROM bouts').fetchone()[0]
    connection_count = conn.execute('''
        SELECT COUNT(*) FROM bouts 
        WHERE opponent_id IS NOT NULL
    ''').fetchone()[0]
    print(f"Database contains:")
    print(f"  - {fencer_count:,} fencers")
    print(f"  - {bout_count:,} total bouts")
    print(f"  - {connection_count:,} connections between fencers")
    conn.close()

if __name__ == "__main__":
    create_database() 