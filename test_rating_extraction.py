#!/usr/bin/env python3
"""
Test script to verify rating extraction works correctly.
"""

import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import quote_plus

def test_rating_extraction():
    """Test rating extraction with known fencers."""
    
    test_fencers = [
        "Zhang,  Soleil",  # Should have A25
        "WU Velyn",        # Should have E23
        "PIERRYNOWSKI Kathryn S.",  # Should have C24
        "LIPPMAN Soyeon",  # Should have E23
        "SETHRE Traci",    # Should have C23
    ]
    
    print("Testing rating extraction...")
    print("=" * 40)
    
    for name in test_fencers:
        print(f"\nTesting: {name}")
        
        try:
            # Clean name for search
            search_name = name.replace(',', '').strip()
            
            # Search URL
            search_url = f"https://fencingtracker.com/search?q={quote_plus(search_name)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            print(f"  Searching: {search_url}")
            
            response = requests.get(search_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find fencer links
            fencer_links = soup.find_all('a', href=re.compile(r'/fencer/'))
            
            if fencer_links:
                # Get first result
                profile_url = 'https://fencingtracker.com' + fencer_links[0]['href']
                profile_name = fencer_links[0].get_text().strip()
                
                print(f"  Found profile: {profile_name}")
                print(f"  Profile URL: {profile_url}")
                
                # Get rating from profile
                profile_response = requests.get(profile_url, headers=headers, timeout=10)
                profile_response.raise_for_status()
                
                profile_soup = BeautifulSoup(profile_response.text, 'html.parser')
                page_text = profile_soup.get_text()
                
                # Look for rating patterns
                rating_match = re.search(r'([A-Z]\d+)', page_text)
                if rating_match:
                    rating = rating_match.group(1)
                    print(f"  ✅ Extracted rating: {rating}")
                else:
                    print(f"  ❌ No rating found")
            else:
                print(f"  ❌ No profile found")
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
        
        # Delay between tests
        import time
        time.sleep(2)
    
    print("\n" + "=" * 40)
    print("Test completed!")

if __name__ == "__main__":
    test_rating_extraction() 