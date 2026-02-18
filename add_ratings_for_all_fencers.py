#!/usr/bin/env python3
"""
Script to add ratings for all fencers in the database by scraping FencingTracker profiles.
This script will:
1. Get all unrated fencers from the database
2. Search for their profiles on FencingTracker
3. Extract their ratings
4. Update the database with the ratings
5. Export the updated data to CSV
"""

import sqlite3
import requests
import time
import re
from bs4 import BeautifulSoup
import csv
import os
from urllib.parse import quote_plus
import random

def get_db_connection():
    """Create a database connection"""
    conn = sqlite3.connect("fencer_data_improved_fixed.db")
    conn.row_factory = sqlite3.Row
    return conn

def search_fencer_on_fencingtracker(name):
    """
    Search for a fencer on FencingTracker and return their profile URL if found.
    """
    # Clean the name for search
    search_name = name.replace(',', '').strip()
    
    # Try different search strategies
    search_queries = [
        search_name,
        search_name.replace('  ', ' '),  # Remove double spaces
        search_name.split(',')[0] if ',' in search_name else search_name,  # Just last name
        ' '.join(search_name.split()[:2]) if len(search_name.split()) > 2 else search_name  # First two words
    ]
    
    for query in search_queries:
        if not query.strip():
            continue
            
        try:
            # Search URL
            search_url = f"https://fencingtracker.com/search?q={quote_plus(query)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(search_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for fencer links in search results
            fencer_links = soup.find_all('a', href=re.compile(r'/fencer/'))
            
            for link in fencer_links:
                profile_url = 'https://fencingtracker.com' + link['href']
                
                # Check if this profile matches our fencer
                profile_name = link.get_text().strip()
                if is_name_match(name, profile_name):
                    return profile_url
            
            # If no exact match, try the first result
            if fencer_links:
                return 'https://fencingtracker.com' + fencer_links[0]['href']
                
        except Exception as e:
            print(f"Error searching for {query}: {e}")
            continue
    
    return None

def is_name_match(db_name, profile_name):
    """
    Check if the database name matches the profile name.
    """
    # Clean names for comparison
    db_clean = re.sub(r'[^\w\s]', '', db_name.lower())
    profile_clean = re.sub(r'[^\w\s]', '', profile_name.lower())
    
    # Split into words
    db_words = set(db_clean.split())
    profile_words = set(profile_clean.split())
    
    # Check for overlap
    if len(db_words) >= 2 and len(profile_words) >= 2:
        # At least 2 words should match
        overlap = db_words.intersection(profile_words)
        return len(overlap) >= 2
    else:
        # For single word names, exact match
        return db_clean == profile_clean

def extract_rating_from_profile(profile_url):
    """
    Extract rating from a FencingTracker profile page.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(profile_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Look for rating information
        # Try different patterns for rating display
        rating_patterns = [
            r'Rating:\s*([A-Z]\d+)',
            r'([A-Z]\d+)\s*Rating',
            r'Current Rating:\s*([A-Z]\d+)',
            r'([A-Z]\d+)',
        ]
        
        page_text = soup.get_text()
        
        for pattern in rating_patterns:
            matches = re.findall(pattern, page_text)
            if matches:
                # Return the first valid rating found
                for match in matches:
                    if re.match(r'^[A-Z]\d+$', match):
                        return match
        
        # If no rating found, return 'U'
        return 'U'
        
    except Exception as e:
        print(f"Error extracting rating from {profile_url}: {e}")
        return 'U'

def update_fencer_rating(fencer_id, rating):
    """
    Update a fencer's rating in the database.
    """
    conn = get_db_connection()
    try:
        conn.execute("UPDATE fencers SET rating = ? WHERE id = ?", (rating, fencer_id))
        conn.commit()
        print(f"Updated fencer ID {fencer_id} with rating: {rating}")
    except Exception as e:
        print(f"Error updating fencer {fencer_id}: {e}")
    finally:
        conn.close()

def get_unrated_fencers():
    """
    Get all fencers that don't have a rating or have 'U' rating.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute("""
            SELECT id, name, birth_year 
            FROM fencers 
            WHERE rating IS NULL OR rating = 'U'
            ORDER BY name
        """)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def export_to_csv():
    """
    Export all fencer data with ratings to CSV.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute("""
            SELECT id, name, birth_year, history_count, rating
            FROM fencers 
            ORDER BY name
        """)
        
        fencers = [dict(row) for row in cursor.fetchall()]
        
        # Write to CSV
        csv_filename = "WF_fencer_rankings_1980_plus_women_only_with_all_ratings.csv"
        with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['id', 'name', 'birth_year', 'history_count', 'rating']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for fencer in fencers:
                writer.writerow(fencer)
        
        print(f"Exported {len(fencers)} fencers to {csv_filename}")
        
    finally:
        conn.close()

def main():
    """
    Main function to add ratings for all fencers.
    """
    print("Starting rating addition for all fencers...")
    print("=" * 50)
    
    # Get unrated fencers
    unrated_fencers = get_unrated_fencers()
    print(f"Found {len(unrated_fencers)} unrated fencers")
    
    # Process fencers in batches to avoid overwhelming the server
    batch_size = 50
    total_processed = 0
    total_rated = 0
    
    for i in range(0, len(unrated_fencers), batch_size):
        batch = unrated_fencers[i:i + batch_size]
        print(f"\nProcessing batch {i//batch_size + 1}/{(len(unrated_fencers) + batch_size - 1)//batch_size}")
        print(f"Fencers {i+1} to {min(i+batch_size, len(unrated_fencers))}")
        
        for fencer in batch:
            print(f"Processing: {fencer['name']} (ID: {fencer['id']})")
            
            # Search for profile
            profile_url = search_fencer_on_fencingtracker(fencer['name'])
            
            if profile_url:
                print(f"  Found profile: {profile_url}")
                
                # Extract rating
                rating = extract_rating_from_profile(profile_url)
                print(f"  Extracted rating: {rating}")
                
                # Update database
                update_fencer_rating(fencer['id'], rating)
                
                if rating != 'U':
                    total_rated += 1
            else:
                print(f"  No profile found, setting rating to 'U'")
                update_fencer_rating(fencer['id'], 'U')
            
            total_processed += 1
            
            # Add delay to be respectful to the server
            time.sleep(random.uniform(1, 3))
        
        # Longer delay between batches
        print(f"Batch completed. Waiting 10 seconds before next batch...")
        time.sleep(10)
    
    print("\n" + "=" * 50)
    print(f"Processing completed!")
    print(f"Total fencers processed: {total_processed}")
    print(f"Fencers with ratings found: {total_rated}")
    print(f"Fencers marked as unrated: {total_processed - total_rated}")
    
    # Export to CSV
    print("\nExporting data to CSV...")
    export_to_csv()
    
    # Show final statistics
    conn = get_db_connection()
    try:
        rated_count = conn.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NOT NULL AND rating != 'U'").fetchone()[0]
        total_count = conn.execute("SELECT COUNT(*) FROM fencers").fetchone()[0]
        print(f"\nFinal statistics:")
        print(f"Total fencers: {total_count}")
        print(f"Fencers with ratings: {rated_count}")
        print(f"Fencers without ratings: {total_count - rated_count}")
        print(f"Rating coverage: {(rated_count/total_count)*100:.1f}%")
    finally:
        conn.close()

if __name__ == "__main__":
    main() 