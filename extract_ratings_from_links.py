#!/usr/bin/env python3
"""
Script to extract ratings from FencingTracker profile pages.
Reads from CSV file that contains FencingTracker URLs and extracts ratings from the main profile pages.
"""

import sqlite3
import requests
import time
import re
from bs4 import BeautifulSoup
import csv
import random

def get_db_connection():
    """Create a database connection"""
    conn = sqlite3.connect("fencer_data_improved_fixed.db")
    conn.row_factory = sqlite3.Row
    return conn

def extract_rating_from_profile(profile_url):
    """
    Extract rating from a FencingTracker profile page.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(profile_url, headers=headers, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for rating patterns in the page
            page_text = soup.get_text()
            
            # Common rating patterns
            rating_patterns = [
                r'Rating:\s*([A-Z]\d+)',
                r'([A-Z]\d+)\s*Rating',
                r'Current Rating:\s*([A-Z]\d+)',
                r'([A-Z]\d+)\s*Current',
                r'FIE Rating:\s*([A-Z]\d+)',
                r'([A-Z]\d+)\s*FIE'
            ]
            
            for pattern in rating_patterns:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    rating = match.group(1)
                    if rating and len(rating) >= 2:
                        return rating
            
            # If no rating found, return None
            return None
            
    except Exception as e:
        print(f"Error extracting rating from {profile_url}: {e}")
        return None

def get_profile_url_from_history_url(history_url):
    """
    Convert a FencingTracker history URL to the main profile URL.
    From: https://fencingtracker.com//p/{ID}/{Name}/history
    To:   https://fencingtracker.com//p/{ID}/{Name}
    """
    if history_url and '/history' in history_url:
        return history_url.replace('/history', '')
    return history_url

def update_fencer_rating(fencer_id, rating):
    """Update a fencer's rating in the database."""
    conn = get_db_connection()
    try:
        conn.execute("UPDATE fencers SET rating = ? WHERE id = ?", (rating, fencer_id))
        conn.commit()
        print(f"Updated fencer ID {fencer_id} with rating: {rating}")
        return True
    except Exception as e:
        print(f"Error updating fencer {fencer_id}: {e}")
        return False
    finally:
        conn.close()

def find_fencer_by_name(name):
    """Find a fencer in the database by name."""
    conn = get_db_connection()
    try:
        # Try exact match first
        cursor = conn.execute("SELECT id, name FROM fencers WHERE name = ?", (name,))
        result = cursor.fetchone()
        if result:
            return result
        
        # Try partial match
        cursor = conn.execute("SELECT id, name FROM fencers WHERE name LIKE ?", (f"%{name}%",))
        result = cursor.fetchone()
        return result
    except Exception as e:
        print(f"Error finding fencer {name}: {e}")
        return None
    finally:
        conn.close()

def process_csv_ratings():
    """Process the CSV file to extract ratings from FencingTracker URLs."""
    csv_file = "WF_fencer_rankings_1980_plus_women_only_with_ratings.csv"
    
    print(f"Processing CSV file: {csv_file}")
    print("Reading fencer URLs and extracting ratings...")
    
    total_processed = 0
    total_rated = 0
    total_errors = 0
    
    try:
        with open(csv_file, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            
            for row in reader:
                total_processed += 1
                
                # Get fencer name and URL from CSV
                fencer_name = row.get('name', '').strip()
                history_url = row.get('url', '').strip()
                
                if not fencer_name or not history_url:
                    continue
                
                # Find fencer in database
                fencer = find_fencer_by_name(fencer_name)
                if not fencer:
                    print(f"Fencer not found in database: {fencer_name}")
                    continue
                
                # Skip if already has a rating (not 'U')
                conn = get_db_connection()
                cursor = conn.execute("SELECT rating FROM fencers WHERE id = ?", (fencer['id'],))
                current_rating = cursor.fetchone()
                conn.close()
                
                if current_rating and current_rating['rating'] and current_rating['rating'] != 'U':
                    print(f"Fencer {fencer_name} already has rating: {current_rating['rating']}")
                    continue
                
                # Convert history URL to profile URL
                profile_url = get_profile_url_from_history_url(history_url)
                if not profile_url:
                    print(f"Invalid URL for {fencer_name}: {history_url}")
                    total_errors += 1
                    continue
                
                print(f"Processing {fencer_name} (ID: {fencer['id']}) - URL: {profile_url}")
                
                # Extract rating from profile page
                rating = extract_rating_from_profile(profile_url)
                
                if rating:
                    # Update database
                    if update_fencer_rating(fencer['id'], rating):
                        total_rated += 1
                        print(f"✅ Successfully updated {fencer_name} with rating: {rating}")
                    else:
                        total_errors += 1
                else:
                    print(f"❌ No rating found for {fencer_name}")
                    total_errors += 1
                
                # Add delay to be respectful to the server
                time.sleep(random.uniform(1, 3))
                
                # Progress update every 10 fencers
                if total_processed % 10 == 0:
                    print(f"Progress: {total_processed} processed, {total_rated} rated, {total_errors} errors")
    
    except Exception as e:
        print(f"Error processing CSV file: {e}")
        return
    
    print(f"\n=== FINAL RESULTS ===")
    print(f"Total fencers processed: {total_processed}")
    print(f"Successfully rated: {total_rated}")
    print(f"Errors: {total_errors}")
    print(f"Success rate: {(total_rated/total_processed*100):.1f}%")

def main():
    """Main function to run the rating extraction."""
    print("Starting rating extraction from FencingTracker profiles...")
    print("This will read from the CSV file and extract ratings from FencingTracker profile pages.")
    print()
    
    # Check if CSV file exists
    csv_file = "WF_fencer_rankings_1980_plus_women_only_with_ratings.csv"
    try:
        with open(csv_file, 'r') as f:
            pass
    except FileNotFoundError:
        print(f"Error: CSV file '{csv_file}' not found!")
        return
    
    # Process the CSV file
    process_csv_ratings()

if __name__ == "__main__":
    main() 