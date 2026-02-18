#!/usr/bin/env python3
"""
Test script to verify the rating system implementation
"""

import requests
import json
import sqlite3

def test_backend_api():
    """Test the backend API endpoints"""
    base_url = "http://localhost:5003"
    
    print("🔍 Testing Backend API...")
    
    # Test 1: Search for Soleil Zhang (should have A25 rating)
    print("\n1. Testing search for Soleil Zhang:")
    response = requests.get(f"{base_url}/api/search?q=soleil")
    if response.status_code == 200:
        data = response.json()
        if data:
            fencer = data[0]
            print(f"   ✅ Found: {fencer['name']} (Rating: {fencer.get('rating', 'None')})")
            if fencer.get('rating') == 'A25':
                print("   ✅ Rating A25 correctly displayed")
            else:
                print(f"   ❌ Expected A25, got {fencer.get('rating')}")
        else:
            print("   ❌ No results found")
    else:
        print(f"   ❌ API error: {response.status_code}")
    
    # Test 2: Search for unrated fencer
    print("\n2. Testing search for unrated fencer:")
    response = requests.get(f"{base_url}/api/search?q=kaing")
    if response.status_code == 200:
        data = response.json()
        if data:
            fencer = data[0]
            print(f"   ✅ Found: {fencer['name']} (Rating: {fencer.get('rating', 'None')})")
            if fencer.get('rating') == 'U':
                print("   ✅ Unrated fencer correctly marked as 'U'")
            else:
                print(f"   ❌ Expected U, got {fencer.get('rating')}")
        else:
            print("   ❌ No results found")
    else:
        print(f"   ❌ API error: {response.status_code}")
    
    # Test 3: Fencer history endpoint
    print("\n3. Testing fencer history endpoint:")
    response = requests.get(f"{base_url}/api/fencer-history/3485")  # Soleil Zhang
    if response.status_code == 200:
        data = response.json()
        fencer = data.get('fencer', {})
        print(f"   ✅ Fencer: {fencer.get('name')} (Rating: {fencer.get('rating', 'None')})")
        bouts = data.get('bouts', [])
        print(f"   ✅ Found {len(bouts)} bouts")
    else:
        print(f"   ❌ API error: {response.status_code}")

def test_database():
    """Test the database directly"""
    print("\n🔍 Testing Database...")
    
    conn = sqlite3.connect('fencer_data_improved_fixed.db')
    cursor = conn.cursor()
    
    # Test 1: Check rating distribution
    cursor.execute("SELECT rating, COUNT(*) FROM fencers GROUP BY rating ORDER BY rating")
    ratings = cursor.fetchall()
    
    print("\n1. Rating distribution:")
    for rating, count in ratings:
        print(f"   {rating}: {count} fencers")
    
    # Test 2: Check specific fencers
    print("\n2. Sample fencers with ratings:")
    cursor.execute("""
        SELECT name, birth_year, rating 
        FROM fencers 
        WHERE rating IS NOT NULL AND rating != 'U'
        LIMIT 5
    """)
    rated_fencers = cursor.fetchall()
    for name, year, rating in rated_fencers:
        print(f"   {name} (b. {year}): {rating}")
    
    # Test 3: Check unrated fencers
    print("\n3. Sample unrated fencers:")
    cursor.execute("""
        SELECT name, birth_year, rating 
        FROM fencers 
        WHERE rating = 'U'
        LIMIT 3
    """)
    unrated_fencers = cursor.fetchall()
    for name, year, rating in unrated_fencers:
        print(f"   {name} (b. {year}): {rating}")
    
    conn.close()

def main():
    print("🧪 Testing Rating System Implementation")
    print("=" * 50)
    
    try:
        test_backend_api()
        test_database()
        print("\n✅ All tests completed!")
        print("\n🌐 To test the frontend:")
        print("   1. Open http://localhost:5003 in your browser")
        print("   2. Search for 'soleil' to see A25 rating")
        print("   3. Search for 'kaing' to see unrated fencer")
        print("   4. Check that 'U' ratings don't appear in graphs")
        
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")

if __name__ == "__main__":
    main() 