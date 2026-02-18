import csv
import sqlite3
import os

def update_database_with_ratings():
    """Update database schema to include ratings and add Soleil Zhang's rating"""
    db_file = 'fencer_data_improved_fixed.db'
    
    # Connect to database
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Add rating column to fencers table
    try:
        cursor.execute("ALTER TABLE fencers ADD COLUMN rating TEXT")
        print("Added rating column to fencers table")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Rating column already exists")
        else:
            raise e
    
    # Add Soleil Zhang's rating (A25 as of March 12, 2025)
    cursor.execute("""
        UPDATE fencers 
        SET rating = 'A25' 
        WHERE id = 3485 AND name = 'Zhang,  Soleil'
    """)
    
    if cursor.rowcount > 0:
        print("Updated Soleil Zhang's rating to A25")
    else:
        print("Soleil Zhang not found or already has rating")
    
    # Commit changes
    conn.commit()
    conn.close()

def verify_rating_update():
    """Verify that Soleil Zhang's rating was updated"""
    db_file = 'fencer_data_improved_fixed.db'
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, name, birth_year, rating 
        FROM fencers 
        WHERE id = 3485
    """)
    
    result = cursor.fetchone()
    if result:
        print(f"Verified: {result[1]} (ID: {result[0]}, Birth Year: {result[2]}, Rating: {result[3]})")
    else:
        print("Soleil Zhang not found in database")
    
    conn.close()

if __name__ == "__main__":
    print("Updating database with ratings...")
    update_database_with_ratings()
    
    print("\nVerifying update...")
    verify_rating_update()
    
    print("\nDone! You can now update the backend to use the new rating field.") 