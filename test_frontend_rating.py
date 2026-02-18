#!/usr/bin/env python3
"""
Test script to verify frontend rating display
"""

import requests
from bs4 import BeautifulSoup

def test_frontend_rating_display():
    base_url = "http://localhost:5003"
    
    print("Testing Frontend Rating Display")
    print("=" * 40)
    
    # Test 1: Check if the main page loads with rating status
    print("\n1. Testing main page...")
    response = requests.get(f"{base_url}/")
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Check for rating status indicator
        rating_status = soup.find('div', {'id': 'rating-status'})
        if rating_status:
            print("   ✅ Rating status indicator found")
            print(f"   Text: {rating_status.get_text().strip()}")
        else:
            print("   ❌ Rating status indicator not found")
        
        # Check for rating-related JavaScript
        if "rating" in response.text.lower():
            print("   ✅ Rating-related code found in frontend")
        else:
            print("   ❌ No rating-related code found")
    else:
        print(f"   Error: {response.status_code}")
    
    # Test 2: Check if search results include ratings
    print("\n2. Testing search functionality...")
    response = requests.get(f"{base_url}/api/search?q=wu")
    if response.status_code == 200:
        fencers = response.json()
        if fencers:
            fencer = fencers[0]
            print(f"   Found fencer: {fencer['name']}")
            print(f"   Rating: {fencer.get('rating', 'None')}")
            
            # Check if the frontend would display this rating
            if fencer.get('rating') and fencer['rating'] != 'U':
                print("   ✅ Fencer has a valid rating that should be displayed")
            else:
                print("   ⚠️  Fencer doesn't have a rating to display")
        else:
            print("   No fencers found")
    else:
        print(f"   Error: {response.status_code}")
    
    print("\n" + "=" * 40)
    print("Frontend Test completed!")
    print("\nManual Testing Instructions:")
    print("1. Open http://localhost:5003 in your browser")
    print("2. Look for the green 'Rating System Active' indicator")
    print("3. Search for 'wu' or 'velyn'")
    print("4. Check if 'WU Velyn (E23)' appears in search results")
    print("5. Click on WU Velyn to see their history")
    print("6. Check if their rating 'E23' appears under their name in the graph")
    print("7. Check if opponent ratings appear in bout history")

if __name__ == "__main__":
    test_frontend_rating_display() 