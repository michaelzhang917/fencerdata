import csv
import sqlite3
import requests
import time
import re
from urllib.parse import urlparse
import json

def extract_rating_from_fencingtracker(url):
    """Extract current rating from FencingTracker profile page"""
    if not url or 'fencingtracker.com' not in url:
        return None
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Look for rating patterns in the HTML
        content = response.text
        
        # Pattern 1: Look for "Rating" followed by a letter and numbers
        rating_patterns = [
            r'Rating\s+([A-Z]\d+)',  # Rating A25, Rating B12, etc.
            r'Current Rating:\s*([A-Z]\d+)',  # Current Rating: A25
            r'Rating:\s*([A-Z]\d+)',  # Rating: A25
            r'([A-Z]\d+)\s*Rating',  # A25 Rating
        ]
        
        for pattern in rating_patterns:
            match = re.search(pattern, content)
            if match:
                return match.group(1)
        
        # Pattern 2: Look for rating in JSON data if present
        json_pattern = r'window\.__INITIAL_STATE__\s*=\s*({.*?});'
        json_match = re.search(json_pattern, content, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(1))
                # Navigate through the JSON structure to find rating
                if 'profile' in data and 'rating' in data['profile']:
                    return data['profile']['rating']
            except json.JSONDecodeError:
                pass
        
        return None
        
    except Exception as e:
        print(f"Error fetching rating from {url}: {e}")
        return None

def update_csv_with_ratings():
    """Update the CSV file with ratings scraped from FencingTracker"""
    input_file = 'WF_fencer_rankings_1980_plus_women_only_with_ratings.csv'
    output_file = 'WF_fencer_rankings_1980_plus_women_only_with_ratings_updated.csv'
    
    updated_rows = []
    total_rows = 0
    updated_count = 0
    
    with open(input_file, 'r', encoding='utf-8') as infile:
        reader = csv.DictReader(infile)
        
        for row in reader:
            total_rows += 1
            print(f"Processing {total_rows}: {row['name']}")
            
            # If rating is already present and not empty, keep it
            if row.get('rating') and row['rating'].strip():
                updated_rows.append(row)
                continue
            
            # Extract rating from FencingTracker URL
            rating = extract_rating_from_fencingtracker(row.get('url', ''))
            if rating:
                row['rating'] = rating
                updated_count += 1
                print(f"  Found rating: {rating}")
            else:
                # Assign "U" rating when no rating is found
                row['rating'] = 'U'
                print(f"  No rating found, assigned: U")
            
            updated_rows.append(row)
            
            # Add delay to be respectful to the server
            time.sleep(1)
    
    # Write updated CSV
    with open(output_file, 'w', encoding='utf-8', newline='') as outfile:
        if updated_rows:
            fieldnames = updated_rows[0].keys()
            writer = csv.DictWriter(outfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(updated_rows)
    
    print(f"\nUpdated {updated_count} out of {total_rows} fencers with ratings")
    print(f"All fencers now have ratings (U for unrated)")
    print(f"Results saved to {output_file}")
    return output_file

def update_database_with_ratings(csv_file):
    """Update the database with ratings from the updated CSV file"""
    db_file = 'fencer_data_improved_fixed.db'
    
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Ensure rating column exists
    try:
        cursor.execute("ALTER TABLE fencers ADD COLUMN rating TEXT")
        print("Added rating column to fencers table")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Rating column already exists")
        else:
            raise e
    
    # Read CSV and update database
    updated_count = 0
    with open(csv_file, 'r', encoding='utf-8') as infile:
        reader = csv.DictReader(infile)
        
        for row in reader:
            if row.get('rating') and row['rating'].strip():
                # Update fencer by name (since CSV doesn't have IDs)
                cursor.execute("""
                    UPDATE fencers 
                    SET rating = ? 
                    WHERE name = ?
                """, (row['rating'], row['name']))
                
                if cursor.rowcount > 0:
                    updated_count += 1
                    print(f"Updated {row['name']} with rating {row['rating']}")
    
    conn.commit()
    conn.close()
    
    print(f"\nUpdated {updated_count} fencers in database with ratings")
    print("All fencers now have ratings (U for unrated)")

def verify_ratings():
    """Verify that ratings were updated in the database"""
    db_file = 'fencer_data_improved_fixed.db'
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Count fencers with ratings
    cursor.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NOT NULL AND rating != ''")
    count_with_ratings = cursor.fetchone()[0]
    
    # Count fencers with "U" ratings
    cursor.execute("SELECT COUNT(*) FROM fencers WHERE rating = 'U'")
    count_unrated = cursor.fetchone()[0]
    
    # Count fencers with actual ratings (not "U")
    cursor.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NOT NULL AND rating != '' AND rating != 'U'")
    count_rated = cursor.fetchone()[0]
    
    # Total fencer count
    cursor.execute("SELECT COUNT(*) FROM fencers")
    total_count = cursor.fetchone()[0]
    
    # Show some examples of rated fencers
    cursor.execute("""
        SELECT name, birth_year, rating 
        FROM fencers 
        WHERE rating IS NOT NULL AND rating != '' AND rating != 'U'
        LIMIT 10
    """)
    
    rated_examples = cursor.fetchall()
    
    # Show some examples of unrated fencers
    cursor.execute("""
        SELECT name, birth_year, rating 
        FROM fencers 
        WHERE rating = 'U'
        LIMIT 5
    """)
    
    unrated_examples = cursor.fetchall()
    
    conn.close()
    
    print(f"\nVerification Results:")
    print(f"Total fencers: {total_count}")
    print(f"Fencers with ratings: {count_with_ratings}")
    print(f"  - Actually rated: {count_rated}")
    print(f"  - Unrated (U): {count_unrated}")
    print(f"Percentage with actual ratings: {(count_rated/total_count)*100:.1f}%")
    
    print(f"\nSample rated fencers:")
    for name, birth_year, rating in rated_examples:
        print(f"  {name} (b. {birth_year}): {rating}")
    
    print(f"\nSample unrated fencers:")
    for name, birth_year, rating in unrated_examples:
        print(f"  {name} (b. {birth_year}): {rating}")

if __name__ == "__main__":
    print("Starting rating extraction from FencingTracker...")
    
    # Step 1: Update CSV with ratings
    print("\nStep 1: Updating CSV with ratings...")
    updated_csv = update_csv_with_ratings()
    
    # Step 2: Update database
    print("\nStep 2: Updating database with ratings...")
    update_database_with_ratings(updated_csv)
    
    # Step 3: Verify results
    print("\nStep 3: Verifying results...")
    verify_ratings()
    
    print("\nDone! You can now update the backend and frontend to display ratings.") 