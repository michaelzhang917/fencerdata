#!/usr/bin/env python3
"""
Script to add opponent names to the bouts table by extracting them from JSON files.
"""

import sqlite3
import json
import os
import re
from urllib.parse import urlparse

def get_db_connection():
    """Create a database connection"""
    conn = sqlite3.connect("fencer_data_comprehensive.db")
    conn.row_factory = sqlite3.Row
    return conn

def extract_fencer_id_from_url(url):
    """Extract fencer ID from FencingTracker URL"""
    if not url:
        return None
    
    # Pattern: https://fencingtracker.com/p/100253541/Elena-Orlova/history
    match = re.search(r'/p/(\d+)/', url)
    if match:
        return match.group(1)
    return None

def create_url_to_id_mapping():
    """Create a mapping from FencingTracker URLs to fencer IDs"""
    conn = get_db_connection()
    
    # Get all fencers with their URLs
    cursor = conn.execute("SELECT id, url FROM fencers WHERE url IS NOT NULL")
    url_to_id = {}
    fencertracker_id_to_db_id = {}
    
    for row in cursor.fetchall():
        fencer_id = row['id']
        url = row['url']
        if url:
            url_to_id[url] = fencer_id
            
            # Extract FencingTracker ID from URL
            fencertracker_id = extract_fencer_id_from_url(url)
            if fencertracker_id:
                fencertracker_id_to_db_id[fencertracker_id] = fencer_id
    
    conn.close()
    return url_to_id, fencertracker_id_to_db_id

def add_opponent_names_column():
    """Add opponent_name column to bouts table if it doesn't exist"""
    conn = get_db_connection()
    
    # Check if column exists
    cursor = conn.execute("PRAGMA table_info(bouts)")
    columns = [row['name'] for row in cursor.fetchall()]
    
    if 'opponent_name' not in columns:
        print("Adding opponent_name column to bouts table...")
        conn.execute("ALTER TABLE bouts ADD COLUMN opponent_name TEXT")
        conn.commit()
        print("Column added successfully!")
    else:
        print("opponent_name column already exists")
    
    conn.close()

def update_opponent_names():
    """Update opponent names in the bouts table from JSON files"""
    conn = get_db_connection()
    
    # Create URL to ID mapping
    url_to_id, fencertracker_id_to_db_id = create_url_to_id_mapping()
    print(f"Created mapping for {len(fencertracker_id_to_db_id)} fencers")
    
    # Get all JSON files
    json_files = []
    for root, dirs, files in os.walk("fencer_data"):
        for file in files:
            if file.endswith('.json'):
                json_files.append(os.path.join(root, file))
    
    print(f"Found {len(json_files)} JSON files")
    
    total_bouts_updated = 0
    total_opponents_found = 0
    
    # Debug: Check first few files
    debug_count = 0
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            fencer_name = data.get('name', 'Unknown')
            fencer_url = data.get('url', '')
            
            # Get fencer's database ID
            fencer_db_id = url_to_id.get(fencer_url)
            if not fencer_db_id:
                if debug_count < 3:
                    print(f"DEBUG: No DB ID found for {fencer_name} with URL {fencer_url}")
                continue
            
            events = data.get('events', [])
            if debug_count < 3:
                print(f"DEBUG: {fencer_name} has {len(events)} events")
            
            for event in events:
                event_name = event.get('event_name', '')
                event_date = event.get('event_date', '')
                event_type = event.get('event_type', '')
                
                # Get event's database ID
                event_cursor = conn.execute(
                    "SELECT id FROM events WHERE event_name = ? AND event_date = ? AND event_type = ?",
                    (event_name, event_date, event_type)
                )
                event_row = event_cursor.fetchone()
                if not event_row:
                    if debug_count < 3:
                        print(f"DEBUG: No event found for {event_name} on {event_date}")
                    continue
                
                event_db_id = event_row['id']
                
                bouts = event.get('bouts', [])
                if debug_count < 3:
                    print(f"DEBUG: Event {event_name} has {len(bouts)} bouts")
                
                for bout in bouts:
                    opponent_name = bout.get('opponent_name', '')
                    opponent_link = bout.get('opponent_link', '')
                    bout_type = bout.get('bout_type', '')
                    score = bout.get('score', '')
                    
                    if opponent_name and opponent_link:
                        total_opponents_found += 1
                        
                        # Update the bout record
                        update_cursor = conn.execute("""
                            UPDATE bouts 
                            SET opponent_name = ? 
                            WHERE fencer_id = ? AND event_id = ? AND bout_type = ? AND score = ?
                        """, (opponent_name, fencer_db_id, event_db_id, bout_type, score))
                        
                        if update_cursor.rowcount > 0:
                            total_bouts_updated += 1
                            if debug_count < 3:
                                print(f"DEBUG: Updated bout for {fencer_name} vs {opponent_name}")
                        else:
                            if debug_count < 3:
                                print(f"DEBUG: No bout found to update for {fencer_name} vs {opponent_name}")
                        
        except Exception as e:
            print(f"Error processing {json_file}: {e}")
            continue
        
        debug_count += 1
        if debug_count >= 3:
            break  # Only process first 3 files for debugging
    
    conn.commit()
    conn.close()
    
    print(f"\nUpdate complete!")
    print(f"Total opponents found in JSON files: {total_opponents_found}")
    print(f"Total bouts updated: {total_bouts_updated}")

if __name__ == "__main__":
    print("Adding opponent names to bouts table...")
    add_opponent_names_column()
    update_opponent_names() 