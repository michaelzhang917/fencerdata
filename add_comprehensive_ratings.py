#!/usr/bin/env python3

import os
import json
import sqlite3
from collections import defaultdict

DB_PATH = 'fencer_data_comprehensive.db'
DATA_ROOT = 'fencer_data/WF'

def get_all_json_files(root):
    for dirpath, _, files in os.walk(root):
        for f in files:
            if f.endswith('.json'):
                yield os.path.join(dirpath, f)

def main():
    # Connect to SQLite
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Create tables
    c.execute('''CREATE TABLE IF NOT EXISTS fencers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        url TEXT UNIQUE,
        birth_year INTEGER,
        rating_history TEXT,
        gender TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_name TEXT,
        event_type TEXT,
        event_class TEXT,
        event_date TEXT,
        UNIQUE(event_name, event_type, event_class, event_date)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS fencer_event_placements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fencer_id INTEGER,
        event_id INTEGER,
        placement TEXT,
        seed TEXT,
        rank TEXT,
        FOREIGN KEY(fencer_id) REFERENCES fencers(id),
        FOREIGN KEY(event_id) REFERENCES events(id)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS bouts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fencer_id INTEGER,
        event_id INTEGER,
        bout_type TEXT,
        score TEXT,
        opponent_id INTEGER,
        opponent_seed TEXT,
        opponent_rank TEXT,
        opponent_place TEXT,
        opponent_strength TEXT,
        fencer_strength TEXT,
        change TEXT,
        victory_chance TEXT,
        FOREIGN KEY(fencer_id) REFERENCES fencers(id),
        FOREIGN KEY(event_id) REFERENCES events(id),
        FOREIGN KEY(opponent_id) REFERENCES fencers(id)
    )''')
    conn.commit()

    # Index fencers by url for quick lookup
    fencer_url_to_id = {}
    event_key_to_id = {}
    fencer_count = 0
    event_count = 0
    placement_count = 0
    bout_count = 0

    # First pass: insert all fencers
    for file in get_all_json_files(DATA_ROOT):
        with open(file, 'r') as f:
            data = json.load(f)
        name = data.get('name')
        url = data.get('profile_url') or data.get('url')
        birth_year = data.get('birth_year')
        rating_history = json.dumps(data.get('rating_history', []))
        gender = 'female'
        try:
            c.execute('INSERT OR IGNORE INTO fencers (name, url, birth_year, rating_history, gender) VALUES (?, ?, ?, ?, ?)',
                      (name, url, birth_year, rating_history, gender))
            conn.commit()
        except Exception as e:
            print(f"Error inserting fencer {name}: {e}")
        c.execute('SELECT id FROM fencers WHERE url=?', (url,))
        row = c.fetchone()
        if row:
            fencer_url_to_id[url] = row[0]
            fencer_count += 1

    # Second pass: insert events, placements, and bouts
    for file in get_all_json_files(DATA_ROOT):
        with open(file, 'r') as f:
            data = json.load(f)
        fencer_url = data.get('profile_url') or data.get('url')
        fencer_id = fencer_url_to_id.get(fencer_url)
        if not fencer_id:
            continue
        history = data.get('history', [])
        for event in history:
            event_name = event.get('event_name')
            event_type = event.get('event_type')
            event_class = event.get('event_class')
            event_date = event.get('event_date')
            placement = event.get('placement')
            seed = event.get('seed')
            rank = event.get('rank')
            # Insert event
            event_key = (event_name, event_type, event_class, event_date)
            if event_key not in event_key_to_id:
                try:
                    c.execute('INSERT OR IGNORE INTO events (event_name, event_type, event_class, event_date) VALUES (?, ?, ?, ?)',
                              event_key)
                    conn.commit()
                except Exception as e:
                    print(f"Error inserting event {event_key}: {e}")
                c.execute('SELECT id FROM events WHERE event_name=? AND event_type=? AND event_class=? AND event_date=?', event_key)
                row = c.fetchone()
                if row:
                    event_key_to_id[event_key] = row[0]
                    event_count += 1
            event_id = event_key_to_id.get(event_key)
            # Insert placement
            try:
                c.execute('INSERT INTO fencer_event_placements (fencer_id, event_id, placement, seed, rank) VALUES (?, ?, ?, ?, ?)',
                          (fencer_id, event_id, placement, seed, rank))
                conn.commit()
                placement_count += 1
            except Exception as e:
                print(f"Error inserting placement for fencer {fencer_id}, event {event_id}: {e}")
            # Insert bouts
            for bout in event.get('bouts', []):
                bout_type = bout.get('bout_type')
                score = bout.get('score')
                opponent_url = bout.get('opponent_link') or bout.get('opponent_url')
                opponent_id = fencer_url_to_id.get(opponent_url)
                opponent_seed = bout.get('opponent_seed')
                opponent_rank = bout.get('opponent_rank')
                opponent_place = bout.get('opponent_place')
                opponent_strength = bout.get('opponent_strength')
                fencer_strength = bout.get('fencer_strength')
                change = bout.get('change')
                victory_chance = bout.get('victory_chance')
                try:
                    c.execute('''INSERT INTO bouts (fencer_id, event_id, bout_type, score, opponent_id, opponent_seed, opponent_rank, opponent_place, opponent_strength, fencer_strength, change, victory_chance) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                              (fencer_id, event_id, bout_type, score, opponent_id, opponent_seed, opponent_rank, opponent_place, opponent_strength, fencer_strength, change, victory_chance))
                    conn.commit()
                    bout_count += 1
                except Exception as e:
                    print(f"Error inserting bout for fencer {fencer_id}, event {event_id}: {e}")

    print(f"\nDatabase created: {DB_PATH}")
    print(f"Fencers: {fencer_count}")
    print(f"Events: {event_count}")
    print(f"Placements: {placement_count}")
    print(f"Bouts: {bout_count}")
    conn.close()

if __name__ == '__main__':
    main()
