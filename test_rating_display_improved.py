#!/usr/bin/env python3
"""
Test script to verify rating display is working correctly
"""

import requests
import json

def test_rating_display():
    base_url = "http://localhost:5003"
    
    print("Testing Rating Display System")
    print("=" * 40)
    
    # Test 1: Search for Soleil Zhang
    print("\n1. Testing search endpoint...")
    response = requests.get(f"{base_url}/api/search?q=soleil")
    if response.status_code == 200:
        fencers = response.json()
        if fencers:
            fencer = fencers[0]
            print(f"   Found fencer: {fencer['name']}")
            print(f"   Rating: {fencer.get('rating', 'None')}")
            print(f"   Birth year: {fencer.get('birth_year', 'N/A')}")
        else:
            print("   No fencers found")
    else:
        print(f"   Error: {response.status_code}")
    
    # Test 2: Get fencer history
    print("\n2. Testing fencer history endpoint...")
    response = requests.get(f"{base_url}/api/fencer-history/3485")
    if response.status_code == 200:
        data = response.json()
        fencer = data.get('fencer', {})
        print(f"   Fencer: {fencer.get('name', 'N/A')}")
        print(f"   Rating: {fencer.get('rating', 'None')}")
        print(f"   Birth year: {fencer.get('birth_year', 'N/A')}")
        
        bouts = data.get('bouts', [])
        print(f"   Number of bouts: {len(bouts)}")
        
        # Check for opponent ratings in first few bouts
        rated_opponents = 0
        for bout in bouts[:5]:
            if bout.get('opponent_rating') and bout['opponent_rating'] != 'U':
                rated_opponents += 1
        print(f"   Opponents with ratings (first 5 bouts): {rated_opponents}")
    else:
        print(f"   Error: {response.status_code}")
    
    # Test 3: Check if frontend is accessible
    print("\n3. Testing frontend accessibility...")
    response = requests.get(f"{base_url}/")
    if response.status_code == 200:
        print("   Frontend is accessible")
        if "Rating System Active" in response.text:
            print("   ✅ Rating status indicator found")
        else:
            print("   ❌ Rating status indicator not found")
    else:
        print(f"   Error: {response.status_code}")
    
    print("\n" + "=" * 40)
    print("Test completed!")
    print("\nTo test the rating display:")
    print("1. Open http://localhost:5003 in your browser")
    print("2. Search for 'soleil' or 'zhang'")
    print("3. Click on 'Zhang, Soleil' to see their history")
    print("4. Check if the rating 'A25' appears under their name in the graph")
    print("5. Check if the rating appears in the search results")

if __name__ == "__main__":
    test_rating_display() 