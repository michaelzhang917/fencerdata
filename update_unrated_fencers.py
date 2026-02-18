import sqlite3

def update_unrated_fencers():
    """Update all fencers without ratings to have 'U' rating"""
    db_file = 'fencer_data_improved_fixed.db'
    
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Count fencers without ratings
    cursor.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NULL OR rating = ''")
    count_without_ratings = cursor.fetchone()[0]
    
    print(f"Found {count_without_ratings} fencers without ratings")
    
    if count_without_ratings > 0:
        # Update all fencers without ratings to have "U" rating
        cursor.execute("""
            UPDATE fencers 
            SET rating = 'U' 
            WHERE rating IS NULL OR rating = ''
        """)
        
        updated_count = cursor.rowcount
        conn.commit()
        print(f"Updated {updated_count} fencers with 'U' rating")
    else:
        print("All fencers already have ratings")
    
    # Verify the update
    cursor.execute("SELECT COUNT(*) FROM fencers WHERE rating IS NULL OR rating = ''")
    remaining_without_ratings = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM fencers WHERE rating = 'U'")
    count_unrated = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM fencers")
    total_count = cursor.fetchone()[0]
    
    print(f"\nVerification:")
    print(f"Total fencers: {total_count}")
    print(f"Fencers without ratings: {remaining_without_ratings}")
    print(f"Fencers with 'U' rating: {count_unrated}")
    
    # Show some examples
    cursor.execute("""
        SELECT name, birth_year, rating 
        FROM fencers 
        WHERE rating = 'U'
        LIMIT 5
    """)
    
    examples = cursor.fetchall()
    print(f"\nSample fencers with 'U' rating:")
    for name, birth_year, rating in examples:
        print(f"  {name} (b. {birth_year}): {rating}")
    
    conn.close()

if __name__ == "__main__":
    update_unrated_fencers() 