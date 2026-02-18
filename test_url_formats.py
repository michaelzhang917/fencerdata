#!/usr/bin/env python3
"""
Test different URL formats for FencingTracker to find the correct one.
"""

import requests
from bs4 import BeautifulSoup
import re

def test_url_format(url):
    """Test if a URL returns a valid page."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for rating patterns
            page_text = soup.get_text()
            rating_patterns = [
                r'Rating:\s*([A-Z]\d+)',
                r'([A-Z]\d+)\s*Rating',
                r'Current Rating:\s*([A-Z]\d+)',
                r'([A-Z]\d+)',
            ]
            
            for pattern in rating_patterns:
                matches = re.findall(pattern, page_text, re.IGNORECASE)
                if matches:
                    for match in matches:
                        if re.match(r'^[A-Z]\d+$', match.upper()):
                            return True, match.upper()
            
            return True, "Page found but no rating"
        else:
            return False, f"HTTP {response.status_code}"
    except Exception as e:
        return False, str(e)

def test_different_formats(fencer_name):
    """Test different URL formats for a fencer."""
    print(f"Testing URL formats for: {fencer_name}")
    print("=" * 50)
    
    # Different URL formats to test
    formats = [
        # Format 1: Lastname-Firstname
        f"https://fencingtracker.com/fencer/DESAUTELS-Julie",
        
        # Format 2: Firstname-Lastname
        f"https://fencingtracker.com/fencer/Julie-DESAUTELS",
        
        # Format 3: Firstname-Lastname (lowercase)
        f"https://fencingtracker.com/fencer/julie-desautels",
        
        # Format 4: Lastname-Firstname (lowercase)
        f"https://fencingtracker.com/fencer/desautels-julie",
        
        # Format 5: Just lastname
        f"https://fencingtracker.com/fencer/DESAUTELS",
        
        # Format 6: Just firstname
        f"https://fencingtracker.com/fencer/Julie",
        
        # Format 7: With history suffix
        f"https://fencingtracker.com/fencer/DESAUTELS-Julie/history",
        
        # Format 8: Different capitalization
        f"https://fencingtracker.com/fencer/Desautels-Julie",
        
        # Format 9: With middle initial
        f"https://fencingtracker.com/fencer/Julie-Desautels",
        
        # Format 10: Try different separators
        f"https://fencingtracker.com/fencer/DESAUTELS_Julie",
        f"https://fencingtracker.com/fencer/DESAUTELS.Julie",
    ]
    
    for i, url in enumerate(formats, 1):
        print(f"Test {i}: {url}")
        success, result = test_url_format(url)
        if success:
            print(f"  ✅ SUCCESS: {result}")
            if "A23" in str(result):
                print(f"  🎯 FOUND RATING A23!")
                return url, result
        else:
            print(f"  ❌ FAILED: {result}")
        print()
    
    return None, None

if __name__ == "__main__":
    # Test with DESAUTELS Julie
    working_url, rating = test_different_formats("DESAUTELS Julie")
    
    if working_url:
        print(f"\n🎉 Found working URL format: {working_url}")
        print(f"Rating found: {rating}")
    else:
        print("\n❌ No working URL format found") 