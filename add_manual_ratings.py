#!/usr/bin/env python3
"""
Script to manually add ratings for specific fencers.
Use this when we know a fencer's rating but it's not in the database.
"""

import sqlite3
import csv

def get_db_connection():
    """Create a database connection"""
    conn = sqlite3.connect("fencer_data_improved_fixed.db")
    conn.row_factory = sqlite3.Row
    return conn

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
    """Find a fencer by name (partial match)."""
    conn = get_db_connection()
    try:
        cursor = conn.execute("""
            SELECT id, name, rating 
            FROM fencers 
            WHERE name LIKE ? 
            ORDER BY name
        """, (f'%{name}%',))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def show_statistics():
    """Show current statistics."""
    conn = get_db_connection()
    try:
        rated_count = conn.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NOT NULL AND rating != 'U'").fetchone()[0]
        total_count = conn.execute("SELECT COUNT(*) FROM fencers").fetchone()[0]
        unrated_count = conn.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NULL OR rating = 'U'").fetchone()[0]
        
        print(f"\nCurrent statistics:")
        print(f"Total fencers: {total_count}")
        print(f"Fencers with ratings: {rated_count}")
        print(f"Fencers without ratings: {unrated_count}")
        print(f"Rating coverage: {(rated_count/total_count)*100:.1f}%")
        
        return rated_count, total_count, unrated_count
    finally:
        conn.close()

def export_to_csv():
    """Export all fencer data with ratings to CSV."""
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
    """Main function for manual rating updates."""
    print("Manual Rating Update Tool")
    print("=" * 30)
    
    # Show current statistics
    show_statistics()
    
    # Example: Add known ratings
    known_ratings = [
        # Format: (fencer_id, rating) or (name_search, rating)
        # You can add more known ratings here
        (91, "A23"),  # DESAUTELS Julie - already updated
        # Add more as needed:
        # ("LASTNAME Firstname", "A24"),
        # ("ANOTHER Fencer", "B22"),
    ]
    
    print(f"\nUpdating {len(known_ratings)} known ratings...")
    
    for item in known_ratings:
        if isinstance(item[0], int):
            # Direct ID
            fencer_id = item[0]
            rating = item[1]
            update_fencer_rating(fencer_id, rating)
        else:
            # Name search
            name_search = item[0]
            rating = item[1]
            
            matches = find_fencer_by_name(name_search)
            if matches:
                print(f"\nFound {len(matches)} matches for '{name_search}':")
                for i, match in enumerate(matches):
                    print(f"  {i+1}. ID {match['id']}: {match['name']} (current: {match['rating']})")
                
                if len(matches) == 1:
                    # Only one match, update it
                    update_fencer_rating(matches[0]['id'], rating)
                else:
                    # Multiple matches, ask user
                    try:
                        choice = int(input(f"Select which fencer to update (1-{len(matches)}): ")) - 1
                        if 0 <= choice < len(matches):
                            update_fencer_rating(matches[choice]['id'], rating)
                        else:
                            print("Invalid choice, skipping.")
                    except ValueError:
                        print("Invalid input, skipping.")
            else:
                print(f"No matches found for '{name_search}'")
    
    # Show final statistics
    print("\nFinal statistics:")
    show_statistics()
    
    # Export to CSV
    print("\nExporting data to CSV...")
    export_to_csv()

if __name__ == "__main__":
    main() 