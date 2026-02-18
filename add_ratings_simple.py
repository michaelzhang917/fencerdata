#!/usr/bin/env python3
"""
Simple script to add ratings for all fencers in the database.
This script processes fencers in small batches and can be stopped/resumed.
"""

import sqlite3
import requests
import time
import re
from bs4 import BeautifulSoup
import csv
from urllib.parse import quote_plus
import random
import json

def get_db_connection():
    conn = sqlite3.connect("fencer_data_improved_fixed.db")
    conn.row_factory = sqlite3.Row
    return conn

def load_progress():
    try:
        with open('rating_progress.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {'last_id': 0, 'processed': 0, 'rated': 0}

def save_progress(progress):
    with open('rating_progress.json', 'w') as f:
        json.dump(progress, f)

def search_and_get_rating(name):
    """Search for a fencer and get their rating."""
    try:
        # Clean name for search
        search_name = name.replace(',', '').strip()
        
        # Search URL
        search_url = f"https://fencingtracker.com/search?q={quote_plus(search_name)}"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(search_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find fencer links
        fencer_links = soup.find_all('a', href=re.compile(r'/fencer/'))
        
        if fencer_links:
            # Get first result
            profile_url = 'https://fencingtracker.com' + fencer_links[0]['href']
            
            # Get rating from profile
            profile_response = requests.get(profile_url, headers=headers, timeout=10)
            profile_response.raise_for_status()
            
            profile_soup = BeautifulSoup(profile_response.text, 'html.parser')
            page_text = profile_soup.get_text()
            
            # Look for rating patterns
            rating_match = re.search(r'([A-Z]\d+)', page_text)
            if rating_match:
                return rating_match.group(1)
        
        return 'U'
        
    except Exception as e:
        print(f"Error processing {name}: {e}")
        return 'U'

def update_fencer_rating(fencer_id, rating):
    conn = get_db_connection()
    try:
        conn.execute("UPDATE fencers SET rating = ? WHERE id = ?", (rating, fencer_id))
        conn.commit()
    finally:
        conn.close()

def get_unrated_batch(last_id, batch_size=10):
    conn = get_db_connection()
    try:
        cursor = conn.execute("""
            SELECT id, name FROM fencers 
            WHERE (rating IS NULL OR rating = 'U') AND id > ?
            ORDER BY id LIMIT ?
        """, (last_id, batch_size))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def export_to_csv():
    conn = get_db_connection()
    try:
        cursor = conn.execute("""
            SELECT id, name, birth_year, history_count, rating
            FROM fencers ORDER BY name
        """)
        
        fencers = [dict(row) for row in cursor.fetchall()]
        
        filename = "WF_fencer_rankings_1980_plus_women_only_with_all_ratings.csv"
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['id', 'name', 'birth_year', 'history_count', 'rating']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for fencer in fencers:
                writer.writerow(fencer)
        
        print(f"Exported {len(fencers)} fencers to {filename}")
        
    finally:
        conn.close()

def show_stats():
    conn = get_db_connection()
    try:
        rated = conn.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NOT NULL AND rating != 'U'").fetchone()[0]
        total = conn.execute("SELECT COUNT(*) FROM fencers").fetchone()[0]
        unrated = conn.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NULL OR rating = 'U'").fetchone()[0]
        
        print(f"Total: {total}, Rated: {rated}, Unrated: {unrated}")
        print(f"Coverage: {(rated/total)*100:.1f}%")
        
    finally:
        conn.close()

def main():
    print("Starting rating addition for all fencers...")
    
    progress = load_progress()
    print(f"Resuming from ID: {progress['last_id']}")
    print(f"Previously processed: {progress['processed']}")
    print(f"Previously rated: {progress['rated']}")
    
    show_stats()
    
    batch_size = 10
    processed = progress['processed']
    rated = progress['rated']
    
    try:
        while True:
            batch = get_unrated_batch(progress['last_id'], batch_size)
            
            if not batch:
                print("No more fencers to process!")
                break
            
            print(f"\nProcessing batch of {len(batch)} fencers...")
            
            for fencer in batch:
                print(f"Processing: {fencer['name']} (ID: {fencer['id']})")
                
                rating = search_and_get_rating(fencer['name'])
                print(f"  Rating: {rating}")
                
                update_fencer_rating(fencer['id'], rating)
                
                if rating != 'U':
                    rated += 1
                
                processed += 1
                progress['last_id'] = fencer['id']
                progress['processed'] = processed
                progress['rated'] = rated
                
                save_progress(progress)
                
                # Delay between requests
                time.sleep(random.uniform(2, 4))
            
            print(f"Batch completed. Progress: {processed} processed, {rated} rated")
            show_stats()
            
            response = input("\nContinue? (y/n): ").lower().strip()
            if response != 'y':
                break
            
            print("Waiting 10 seconds...")
            time.sleep(10)
    
    except KeyboardInterrupt:
        print("\nInterrupted by user. Progress saved.")
    
    finally:
        print("\nExporting to CSV...")
        export_to_csv()
        print("Final stats:")
        show_stats()

if __name__ == "__main__":
    main() 