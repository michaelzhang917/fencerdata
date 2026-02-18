#!/usr/bin/env python3
"""
Complete database rebuild script with tracker IDs for proper fencer and opponent linking.
This script creates a new comprehensive database with all the necessary fields for proper
opponent name display and linking.
"""

import sqlite3
import json
import os
import re
from datetime import datetime

def extract_tracker_id(url):
    """Extract FencingTracker ID from URL"""
    if not url:
        return None
    match = re.search(r'/p/(\d+)/', url)
    if match:
        return match.group(1)
    return None

def create_database():
    """Create the new database with proper schema"""
    # Remove existing database if it exists
    if os.path.exists("fencer_data_comprehensive_new.db"):
        os.remove("fencer_data_comprehensive_new.db")
    
    conn = sqlite3.connect("fencer_data_comprehensive_new.db")
    cursor = conn.cursor()
    
    # Create tables with tracker IDs
    cursor.executescript("""
        CREATE TABLE fencers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            birth_year INTEGER,
            url TEXT,
            tracker_id TEXT UNIQUE,
            rating_history TEXT,
            club TEXT,
            nationality TEXT
        );
        
        CREATE TABLE events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_name TEXT NOT NULL,
            event_date TEXT NOT NULL,
            event_type TEXT NOT NULL,
            event_class TEXT,
            location TEXT,
            UNIQUE(event_name, event_date, event_type)
        );
        
        CREATE TABLE fencer_event_placements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fencer_id INTEGER NOT NULL,
            event_id INTEGER NOT NULL,
            placement TEXT,
            seed TEXT,
            rank TEXT,
            rating TEXT,
            FOREIGN KEY(fencer_id) REFERENCES fencers(id),
            FOREIGN KEY(event_id) REFERENCES events(id),
            UNIQUE(fencer_id, event_id)
        );
        
        CREATE TABLE bouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fencer_id INTEGER NOT NULL,
            event_id INTEGER NOT NULL,
            bout_type TEXT NOT NULL,
            score TEXT NOT NULL,
            opponent_id INTEGER,
            opponent_tracker_id TEXT,
            opponent_name TEXT,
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
        );
        
        CREATE INDEX idx_fencers_tracker_id ON fencers(tracker_id);
        CREATE INDEX idx_bouts_opponent_tracker_id ON bouts(opponent_tracker_id);
        CREATE INDEX idx_bouts_fencer_id ON bouts(fencer_id);
        CREATE INDEX idx_bouts_event_id ON bouts(event_id);
        CREATE INDEX idx_events_name_date_type ON events(event_name, event_date, event_type);
    """)
    
    conn.commit()
    conn.close()
    print("✅ Database created with new schema")

def load_fencers():
    """Load all fencers from JSON files"""
    conn = sqlite3.connect("fencer_data_comprehensive_new.db")
    cursor = conn.cursor()
    
    json_files = []
    for root, dirs, files in os.walk("fencer_data"):
        for file in files:
            if file.endswith('.json'):
                json_files.append(os.path.join(root, file))
    
    print(f"📁 Found {len(json_files)} JSON files")
    
    fencer_count = 0
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            name = data.get('name', 'Unknown')
            birth_year = data.get('birth_year')
            url = data.get('profile_url', '')
            rating_history = json.dumps(data.get('rating_history', []))
            club = data.get('club', '')
            nationality = data.get('nationality', '')
            
            # Extract tracker ID from URL
            tracker_id = extract_tracker_id(url)
            
            if tracker_id:
                cursor.execute("""
                    INSERT OR REPLACE INTO fencers 
                    (name, birth_year, url, tracker_id, rating_history, club, nationality)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (name, birth_year, url, tracker_id, rating_history, club, nationality))
                fencer_count += 1
            else:
                print(f"⚠️  No tracker ID found for {name} with URL: {url}")
                
        except Exception as e:
            print(f"❌ Error processing {json_file}: {e}")
            continue
    
    conn.commit()
    conn.close()
    print(f"✅ Loaded {fencer_count} fencers")
    return fencer_count

def load_events_and_bouts():
    """Load events and bouts from JSON files"""
    conn = sqlite3.connect("fencer_data_comprehensive_new.db")
    cursor = conn.cursor()
    
    json_files = []
    for root, dirs, files in os.walk("fencer_data"):
        for file in files:
            if file.endswith('.json'):
                json_files.append(os.path.join(root, file))
    
    event_count = 0
    bout_count = 0
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            fencer_name = data.get('name', 'Unknown')
            fencer_url = data.get('profile_url', '')
            tracker_id = extract_tracker_id(fencer_url)
            
            if not tracker_id:
                continue
            
            # Get fencer's database ID
            cursor.execute("SELECT id FROM fencers WHERE tracker_id = ?", (tracker_id,))
            fencer_row = cursor.fetchone()
            if not fencer_row:
                continue
            
            fencer_db_id = fencer_row[0]
            events = data.get('history', [])
            
            for event in events:
                event_name = event.get('event_name', '')
                event_date = event.get('event_date', '')
                event_type = event.get('event_type', '')
                event_class = event.get('event_class', '')
                location = event.get('location', '')
                
                # Insert or get event ID
                cursor.execute("""
                    INSERT OR IGNORE INTO events 
                    (event_name, event_date, event_type, event_class, location)
                    VALUES (?, ?, ?, ?, ?)
                """, (event_name, event_date, event_type, event_class, location))
                
                cursor.execute("""
                    SELECT id FROM events 
                    WHERE event_name = ? AND event_date = ? AND event_type = ?
                """, (event_name, event_date, event_type))
                
                event_row = cursor.fetchone()
                if event_row:
                    event_db_id = event_row[0]
                    event_count += 1
                    
                    # Insert placement if available
                    placement = event.get('placement', '')
                    seed = event.get('seed', '')
                    rank = event.get('rank', '')
                    rating = event.get('rating', '')
                    
                    if placement:
                        cursor.execute("""
                            INSERT OR REPLACE INTO fencer_event_placements
                            (fencer_id, event_id, placement, seed, rank, rating)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (fencer_db_id, event_db_id, placement, seed, rank, rating))
                    
                    # Insert bouts
                    bouts = event.get('bouts', [])
                    for bout in bouts:
                        bout_type = bout.get('bout_type', '')
                        score = bout.get('score', '')
                        opponent_name = bout.get('opponent_name', '')
                        opponent_link = bout.get('opponent_link', '')
                        opponent_tracker_id = extract_tracker_id(opponent_link)
                        opponent_seed = bout.get('opponent_seed', '')
                        opponent_rank = bout.get('opponent_rank', '')
                        opponent_place = bout.get('opponent_place', '')
                        opponent_strength = bout.get('opponent_strength', '')
                        fencer_strength = bout.get('fencer_strength', '')
                        change = bout.get('change', '')
                        victory_chance = bout.get('victory_chance', '')
                        
                        cursor.execute("""
                            INSERT INTO bouts 
                            (fencer_id, event_id, bout_type, score, opponent_tracker_id, 
                             opponent_name, opponent_seed, opponent_rank, opponent_place,
                             opponent_strength, fencer_strength, change, victory_chance)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (fencer_db_id, event_db_id, bout_type, score, opponent_tracker_id,
                              opponent_name, opponent_seed, opponent_rank, opponent_place,
                              opponent_strength, fencer_strength, change, victory_chance))
                        bout_count += 1
                
        except Exception as e:
            print(f"❌ Error processing {json_file}: {e}")
            continue
    
    conn.commit()
    conn.close()
    print(f"✅ Loaded {event_count} events and {bout_count} bouts")

def link_opponents():
    """Link opponents by setting opponent_id in bouts table"""
    conn = sqlite3.connect("fencer_data_comprehensive_new.db")
    cursor = conn.cursor()
    
    print("🔗 Linking opponents...")
    
    # Update bouts with opponent_id where opponent_tracker_id matches
    cursor.execute("""
        UPDATE bouts 
        SET opponent_id = (
            SELECT id FROM fencers WHERE fencers.tracker_id = bouts.opponent_tracker_id
        )
        WHERE opponent_tracker_id IS NOT NULL
    """)
    
    linked_count = cursor.rowcount
    conn.commit()
    conn.close()
    
    print(f"✅ Linked {linked_count} opponents")

def print_statistics():
    """Print database statistics"""
    conn = sqlite3.connect("fencer_data_comprehensive_new.db")
    cursor = conn.cursor()
    
    # Get counts
    cursor.execute("SELECT COUNT(*) FROM fencers")
    fencer_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events")
    event_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM bouts")
    bout_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM fencer_event_placements")
    placement_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM bouts WHERE opponent_id IS NOT NULL")
    linked_bout_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM bouts WHERE opponent_name IS NOT NULL")
    named_bout_count = cursor.fetchone()[0]
    
    conn.close()
    
    print("\n📊 Database Statistics:")
    print(f"   Fencers: {fencer_count}")
    print(f"   Events: {event_count}")
    print(f"   Bouts: {bout_count}")
    print(f"   Placements: {placement_count}")
    print(f"   Bouts with linked opponents: {linked_bout_count}")
    print(f"   Bouts with opponent names: {named_bout_count}")
    if bout_count > 0:
        print(f"   Opponent linking success rate: {linked_bout_count/bout_count*100:.1f}%")
    else:
        print(f"   Opponent linking success rate: N/A (no bouts)")

def main():
    """Main function to rebuild the database"""
    print("🚀 Starting database rebuild with tracker IDs...")
    print(f"⏰ Started at: {datetime.now()}")
    
    # Step 1: Create database
    create_database()
    
    # Step 2: Load fencers
    load_fencers()
    
    # Step 3: Load events and bouts
    load_events_and_bouts()
    
    # Step 4: Link opponents
    link_opponents()
    
    # Step 5: Print statistics
    print_statistics()
    
    print(f"\n✅ Database rebuild complete!")
    print(f"⏰ Finished at: {datetime.now()}")
    print(f"📁 New database: fencer_data_comprehensive_new.db")
    print(f"\n🔧 Next steps:")
    print(f"   1. Test the new database")
    print(f"   2. Update backend to use the new database")
    print(f"   3. Replace old database if everything works")

if __name__ == "__main__":
    main() 