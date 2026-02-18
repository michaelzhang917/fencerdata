#!/usr/bin/env python3
"""
Script to populate opponent_id field in the bouts table by extracting opponent information
from JSON files and linking them to fencer IDs in the database.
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
        return int(match.group(1))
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

def process_json_files(url_to_id_mapping, fencertracker_id_to_db_id):
    """Process JSON files to extract opponent information and update database"""
    conn = get_db_connection()
    
    # Get all JSON files
    json_files = []
    for root, dirs, files in os.walk('fencer_data'):
        for file in files:
            if file.endswith('.json'):
                json_files.append(os.path.join(root, file))
    
    print(f"Found {len(json_files)} JSON files to process")
    
    total_opponents_found = 0
    total_opponents_linked = 0
    
    for i, json_file in enumerate(json_files):
        if i % 100 == 0:
            print(f"Processing file {i+1}/{len(json_files)}: {json_file}")
        
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Get fencer URL to identify this fencer
            fencer_url = data.get('profile_url')
            if not fencer_url:
                continue
            
            # Find this fencer's ID
            fencer_id = url_to_id_mapping.get(fencer_url)
            if not fencer_id:
                continue
            
            # Process all events and bouts
            history = data.get('history', [])
            for event in history:
                event_name = event.get('event_name')
                event_type = event.get('event_type')
                event_date = event.get('event_date')
                
                # Find the event ID
                event_cursor = conn.execute("""
                    SELECT id FROM events 
                    WHERE event_name = ? AND event_type = ? AND event_date = ?
                """, (event_name, event_type, event_date))
                event_row = event_cursor.fetchone()
                if not event_row:
                    continue
                
                event_id = event_row['id']
                
                # Process bouts in this event
                bouts = event.get('bouts', [])
                for bout in bouts:
                    opponent_link = bout.get('opponent_link')
                    if not opponent_link:
                        continue
                    
                    total_opponents_found += 1
                    
                    # Extract opponent FencingTracker ID from URL
                    opponent_fencertracker_id = extract_fencer_id_from_url(opponent_link)
                    if opponent_fencertracker_id:
                        # Map to database ID
                        opponent_db_id = fencertracker_id_to_db_id.get(opponent_fencertracker_id)
                        if opponent_db_id:
                            # Update the bout with opponent_id
                            update_cursor = conn.execute("""
                                UPDATE bouts 
                                SET opponent_id = ? 
                                WHERE fencer_id = ? AND event_id = ? AND bout_type = ? AND score = ?
                            """, (opponent_db_id, fencer_id, event_id, bout.get('bout_type'), bout.get('score')))
                            
                            if update_cursor.rowcount > 0:
                                total_opponents_linked += 1
                
        except Exception as e:
            print(f"Error processing {json_file}: {e}")
            continue
    
    conn.commit()
    conn.close()
    
    print(f"\nSummary:")
    print(f"Total opponents found in JSON files: {total_opponents_found}")
    print(f"Total opponents successfully linked: {total_opponents_linked}")
    print(f"Success rate: {(total_opponents_linked/total_opponents_found*100):.1f}%" if total_opponents_found > 0 else "No opponents found")

def main():
    print("Creating URL to ID mapping...")
    url_to_id_mapping, fencertracker_id_to_db_id = create_url_to_id_mapping()
    print(f"Found {len(url_to_id_mapping)} fencers with URLs")
    print(f"Found {len(fencertracker_id_to_db_id)} FencingTracker ID mappings")
    
    print("\nProcessing JSON files to populate opponent IDs...")
    process_json_files(url_to_id_mapping, fencertracker_id_to_db_id)
    
    print("\nDone!")

if __name__ == "__main__":
    main() 