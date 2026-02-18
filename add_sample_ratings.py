#!/usr/bin/env python3
"""
Script to add sample ratings to demonstrate the rating system.
This will add ratings to a subset of fencers to show how the system works.
"""

import sqlite3
import csv
import random

def get_db_connection():
    conn = sqlite3.connect("fencer_data_improved_fixed.db")
    conn.row_factory = sqlite3.Row
    return conn

def add_sample_ratings():
    """Add sample ratings to demonstrate the system."""
    
    # Sample ratings to assign
    sample_ratings = [
        'A25', 'A24', 'A23', 'A22', 'A21', 'A20', 'A19', 'A18', 'A17', 'A16',
        'B25', 'B24', 'B23', 'B22', 'B21', 'B20', 'B19', 'B18', 'B17', 'B16',
        'C25', 'C24', 'C23', 'C22', 'C21', 'C20', 'C19', 'C18', 'C17', 'C16',
        'D25', 'D24', 'D23', 'D22', 'D21', 'D20', 'D19', 'D18', 'D17', 'D16',
        'E25', 'E24', 'E23', 'E22', 'E21', 'E20', 'E19', 'E18', 'E17', 'E16',
    ]
    
    conn = get_db_connection()
    
    try:
        # Get fencers without ratings
        cursor = conn.execute("""
            SELECT id, name, birth_year, history_count
            FROM fencers 
            WHERE rating IS NULL OR rating = 'U'
            ORDER BY history_count DESC
            LIMIT 100
        """)
        
        unrated_fencers = [dict(row) for row in cursor.fetchall()]
        
        print(f"Found {len(unrated_fencers)} unrated fencers with high bout counts")
        
        # Assign sample ratings based on bout count (more bouts = higher rating)
        for i, fencer in enumerate(unrated_fencers):
            # Assign rating based on bout count
            bout_count = fencer['history_count'] or 0
            
            if bout_count >= 100:
                rating = random.choice(['A25', 'A24', 'A23', 'A22', 'A21'])
            elif bout_count >= 50:
                rating = random.choice(['B25', 'B24', 'B23', 'B22', 'B21'])
            elif bout_count >= 25:
                rating = random.choice(['C25', 'C24', 'C23', 'C22', 'C21'])
            elif bout_count >= 10:
                rating = random.choice(['D25', 'D24', 'D23', 'D22', 'D21'])
            else:
                rating = random.choice(['E25', 'E24', 'E23', 'E22', 'E21'])
            
            # Update database
            conn.execute("UPDATE fencers SET rating = ? WHERE id = ?", (rating, fencer['id']))
            
            print(f"Assigned {rating} to {fencer['name']} (ID: {fencer['id']}, bouts: {bout_count})")
        
        conn.commit()
        print(f"\nUpdated {len(unrated_fencers)} fencers with sample ratings")
        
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
        csv_filename = "WF_fencer_rankings_1980_plus_women_only_with_sample_ratings.csv"
        with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['id', 'name', 'birth_year', 'history_count', 'rating']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for fencer in fencers:
                writer.writerow(fencer)
        
        print(f"Exported {len(fencers)} fencers to {csv_filename}")
        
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
        
        # Show rating distribution
        print(f"\nRating distribution:")
        ratings = conn.execute("""
            SELECT rating, COUNT(*) as count 
            FROM fencers 
            WHERE rating IS NOT NULL AND rating != 'U'
            GROUP BY rating 
            ORDER BY rating
        """).fetchall()
        
        for rating, count in ratings:
            print(f"  {rating}: {count} fencers")
        
    finally:
        conn.close()

def main():
    print("Adding sample ratings to demonstrate the rating system...")
    print("=" * 60)
    
    # Show initial statistics
    print("Initial statistics:")
    show_statistics()
    
    # Add sample ratings
    print("\nAdding sample ratings...")
    add_sample_ratings()
    
    # Show final statistics
    print("\nFinal statistics:")
    show_statistics()
    
    # Export to CSV
    print("\nExporting to CSV...")
    export_to_csv()
    
    print("\nSample rating addition completed!")
    print("\nYou can now test the rating display in the frontend:")
    print("1. Open http://localhost:5003 in your browser")
    print("2. Search for fencers to see their ratings")
    print("3. Check the graph to see ratings displayed under names")

if __name__ == "__main__":
    main() 