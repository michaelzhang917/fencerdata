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
    name = name.replace(',', ' ')
    name = re.sub(r'\s+', ' ', name).strip().lower()
    return name

def calculate_final_placement(bouts):
    if not bouts:
        return None
    for bout in bouts:
        event_placement = bout.get('event_placement', '')
        if event_placement:
            match = re.search(r'Place\s+(\d+)\s+of\s+\d+', event_placement)
            if match:
                return int(match.group(1))
    bout_types_order = {
        'Pool': 1,
        'DE': 2,
        'T256': 3,
        'T128': 4,
        'T64': 5,
        'T32': 6,
        'T16': 7,
        'T8': 8,
        'T4': 9,
        'T2': 10,
        'Final': 10,
        'Finals': 10
    }
    final_bouts = []
    highest_level = 0
    for bout in bouts:
        bout_type = bout.get('bout_type', '').strip()
        if not bout_type:
            continue
        bout_level = 0
        for type_key, level in bout_types_order.items():
            if type_key in bout_type:
                bout_level = level
                break
        if bout_level > highest_level:
            highest_level = bout_level
            final_bouts = [bout]
        elif bout_level == highest_level:
            final_bouts.append(bout)
    if not final_bouts:
        return None
    for bout in final_bouts:
        score = bout.get('score', '')
        bout_type = bout.get('bout_type', '')
        if any(keyword in bout_type for keyword in ['T2', 'Final', 'Finals']):
            if score.startswith('V'):
                return 1
            elif score.startswith('D'):
                return 2
            else:
                parts = score.split(':')
                if len(parts) == 2:
                    try:
                        score1 = int(parts[0])
                        score2 = int(parts[1])
                        if score1 > score2:
                            return 1
                        else:
                            return 2
                    except ValueError:
                        pass
        elif 'T4' in bout_type:
            if score.startswith('D') or (':' in score and int(score.split(':')[0]) < int(score.split(':')[1])):
                return 3
        elif 'T8' in bout_type:
            if score.startswith('D') or (':' in score and int(score.split(':')[0]) < int(score.split(':')[1])):
                return 5
        elif 'T16' in bout_type:
            if score.startswith('D') or (':' in score and int(score.split(':')[0]) < int(score.split(':')[1])):
                return 9
        elif 'T32' in bout_type:
            if score.startswith('D') or (':' in score and int(score.split(':')[0]) < int(score.split(':')[1])):
                return 17
        elif 'T64' in bout_type:
            if score.startswith('D') or (':' in score and int(score.split(':')[0]) < int(score.split(':')[1])):
                return 33
        elif 'T128' in bout_type:
            if score.startswith('D') or (':' in score and int(score.split(':')[0]) < int(score.split(':')[1])):
                return 65
    return None

def create_2000plus_women_only_database():
    print("Loading CSV data...")
    df = pd.read_csv("WF_fencer_rankings_1980_plus_women_only_final.csv")
    print(f"Loaded {len(df)} fencers")
    print("Filtering for fencers born after 2000...")
    df = df[df['year'] > 2000].copy()
    print(f"Filtered dataset: {len(df)} fencers born after 2000")
    print("Creating a normalized name-to-ID lookup map...")
    name_to_id_map = {normalize_name(row['name']): idx for idx, row in df.iterrows()}
    all_names = list(name_to_id_map.keys())
    db_file = 'fencer_data_2000plus_women_only.db'
    if os.path.exists(db_file):
        os.remove(db_file)
        print(f"Removing existing database file: {db_file}")
    print("Creating improved database tables...")
    conn = sqlite3.connect(db_file)
    conn.execute('''
        CREATE TABLE fencers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            url TEXT,
            birth_year REAL,
            history_count INTEGER
        )
    ''')
    conn.execute('''
        CREATE TABLE events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_name TEXT NOT NULL,
            event_date TEXT NOT NULL,
            event_type TEXT NOT NULL,
            UNIQUE(event_name, event_date, event_type)
        )
    ''')
    conn.execute('''
        CREATE TABLE event_placements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fencer_id INTEGER,
            event_id INTEGER,
            final_placement INTEGER,
            rank INTEGER,
            seed INTEGER,
            rating TEXT,
            club TEXT,
            FOREIGN KEY (fencer_id) REFERENCES fencers (id),
            FOREIGN KEY (event_id) REFERENCES events (id)
        )
    ''')
    conn.execute('''
        CREATE TABLE bouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fencer_id INTEGER,
            event_id INTEGER,
            opponent_name TEXT,
            opponent_id INTEGER,
            score TEXT,
            bout_type TEXT,
            difficulty TEXT,
            country TEXT,
            opponent_strength REAL,
            strength REAL,
            change REAL,
            victory_chance REAL,
            place INTEGER,
            seed INTEGER,
            rank INTEGER,
            rating TEXT,
            club TEXT,
            FOREIGN KEY (fencer_id) REFERENCES fencers (id),
            FOREIGN KEY (event_id) REFERENCES events (id),
            FOREIGN KEY (opponent_id) REFERENCES fencers (id)
        )
    ''')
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
        INSERT INTO fencers (id, name, url, birth_year, history_count)
        VALUES (?, ?, ?, ?, ?)
    ''', fencer_data)
    print("Processing events and placements...")
    events_data = set()
    placements_data = []
    bouts_data = []
    for idx, row in df.iterrows():
        try:
            history = ast.literal_eval(row['history'])
        except (ValueError, SyntaxError):
            print(f"Warning: Could not parse history for fencer ID {idx} ({row['name']}). Skipping.")
            continue
        event_bouts = {}
        for bout in history:
            event_key = (
                bout.get('event_name', ''),
                bout.get('event_date', ''),
                bout.get('event_type', '')
            )
            if event_key not in event_bouts:
                event_bouts[event_key] = []
            event_bouts[event_key].append(bout)
        for event_key, bouts in event_bouts.items():
            event_name, event_date, event_type = event_key
            events_data.add(event_key)
            final_placement = calculate_final_placement(bouts)
            first_bout = bouts[0]
            placements_data.append((
                idx,
                event_name,
                event_date,
                event_type,
                final_placement,
                first_bout.get('rank'),
                first_bout.get('seed'),
                first_bout.get('rating', ''),
                first_bout.get('club', '')
            ))
            for bout in bouts:
                opponent_name = bout.get('opponent')
                norm_opp = normalize_name(opponent_name)
                opponent_id = name_to_id_map.get(norm_opp)
                if opponent_id is None and norm_opp and len(norm_opp) > 3:
                    search_names = all_names[:1000]
                    match, score, match_idx = process.extractOne(
                        norm_opp, search_names, scorer=fuzz.token_sort_ratio
                    ) or (None, 0, None)
                    if score >= 90:
                        opponent_id = name_to_id_map[match]
                bouts_data.append((
                    idx,
                    event_name,
                    event_date,
                    event_type,
                    opponent_name or '',
                    opponent_id,
                    bout.get('score', ''),
                    bout.get('bout_type', ''),
                    bout.get('difficulty', ''),
                    bout.get('country', ''),
                    bout.get('opponent_strength'),
                    bout.get('strength'),
                    bout.get('change'),
                    bout.get('victory_chance'),
                    bout.get('place'),
                    bout.get('seed'),
                    bout.get('rank'),
                    bout.get('rating', ''),
                    bout.get('club', '')
                ))
    print("Inserting events...")
    events_list = list(events_data)
    conn.executemany('''
        INSERT INTO events (event_name, event_date, event_type)
        VALUES (?, ?, ?)
    ''', events_list)
    event_lookup = {}
    for event_name, event_date, event_type in events_list:
        cursor = conn.execute('''
            SELECT id FROM events 
            WHERE event_name = ? AND event_date = ? AND event_type = ?
        ''', (event_name, event_date, event_type))
        event_id = cursor.fetchone()[0]
        event_lookup[(event_name, event_date, event_type)] = event_id
    print("Inserting event placements...")
    placements_with_event_ids = []
    for placement in placements_data:
        fencer_id, event_name, event_date, event_type, final_placement, rank, seed, rating, club = placement
        event_id = event_lookup.get((event_name, event_date, event_type))
        if event_id:
            placements_with_event_ids.append((
                fencer_id, event_id, final_placement, rank, seed, rating, club
            ))
    conn.executemany('''
        INSERT INTO event_placements (fencer_id, event_id, final_placement, rank, seed, rating, club)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', placements_with_event_ids)
    print("Inserting bouts...")
    bouts_with_event_ids = []
    for bout in bouts_data:
        fencer_id, event_name, event_date, event_type, opponent_name, opponent_id, score, bout_type, difficulty, country, opponent_strength, strength, change, victory_chance, place, seed, rank, rating, club = bout
        event_id = event_lookup.get((event_name, event_date, event_type))
        if event_id:
            bouts_with_event_ids.append((
                fencer_id, event_id, opponent_name, opponent_id, score, bout_type, difficulty, country, opponent_strength, strength, change, victory_chance, place, seed, rank, rating, club
            ))
    conn.executemany('''
        INSERT INTO bouts (fencer_id, event_id, opponent_name, opponent_id, score, bout_type, difficulty, country, opponent_strength, strength, change, victory_chance, place, seed, rank, rating, club)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', bouts_with_event_ids)
    print("Creating indexes...")
    conn.execute('CREATE INDEX IF NOT EXISTS idx_fencers_name ON fencers(name)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_events_name_date ON events(event_name, event_date)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_placements_fencer_id ON event_placements(fencer_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_placements_event_id ON event_placements(event_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_bouts_fencer_id ON bouts(fencer_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_bouts_event_id ON bouts(event_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_bouts_opponent_id ON bouts(opponent_id)')
    conn.commit()
    conn.close()
    print("Database created successfully!")
    print(f"Database file: {db_file}")
    conn = sqlite3.connect(db_file)
    fencer_count = conn.execute('SELECT COUNT(*) FROM fencers').fetchone()[0]
    event_count = conn.execute('SELECT COUNT(*) FROM events').fetchone()[0]
    placement_count = conn.execute('SELECT COUNT(*) FROM event_placements').fetchone()[0]
    bout_count = conn.execute('SELECT COUNT(*) FROM bouts').fetchone()[0]
    connection_count = conn.execute('''
        SELECT COUNT(*) FROM bouts 
        WHERE opponent_id IS NOT NULL
    ''').fetchone()[0]
    print(f"Database contains:")
    print(f"  - {fencer_count:,} fencers")
    print(f"  - {event_count:,} unique events")
    print(f"  - {placement_count:,} event placements")
    print(f"  - {bout_count:,} total bouts")
    print(f"  - {connection_count:,} connections between fencers")
    conn.close()

if __name__ == "__main__":
    create_2000plus_women_only_database() 