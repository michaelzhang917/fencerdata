#!/usr/bin/env python3
"""
Debug script to test rating extraction from FencingTracker profiles.
"""

import requests
import re
from bs4 import BeautifulSoup

def test_rating_extraction(url):
    """Test rating extraction from a specific URL."""
    print(f"Testing URL: {url}")
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for the fencer's name and rating in the page
            print(f"\nLooking for fencer information...")
            
            # Look for any text that contains "Rating" followed by a letter and number
            page_text = soup.get_text()
            
            # Look for patterns that might indicate a fencer's rating
            rating_patterns = [
                r'Rating[:\s]*([A-Z]\d{2})',  # Rating: A23, Rating A23
                r'([A-Z]\d{2})\s*Rating',     # A23 Rating
                r'Current[:\s]*([A-Z]\d{2})', # Current: A23
                r'([A-Z]\d{2})\s*Current',    # A23 Current
                r'FIE[:\s]*([A-Z]\d{2})',     # FIE: A23
                r'([A-Z]\d{2})\s*FIE',        # A23 FIE
            ]
            
            print(f"Looking for fencer rating patterns...")
            for i, pattern in enumerate(rating_patterns):
                matches = re.findall(pattern, page_text, re.IGNORECASE)
                if matches:
                    print(f"Pattern {i+1} ({pattern}) found: {matches}")
                else:
                    print(f"Pattern {i+1} ({pattern}) - no matches")
            
            # Look for any two-digit ratings (A23, B24, C25, etc.)
            print(f"\nLooking for two-digit ratings (A23, B24, etc.)...")
            two_digit_ratings = re.findall(r'([A-Z]\d{2})', page_text)
            if two_digit_ratings:
                print(f"Found two-digit ratings: {list(set(two_digit_ratings))}")
            else:
                print("No two-digit ratings found")
            
            # Look for any one-digit ratings (A2, B3, C4, etc.)
            print(f"\nLooking for one-digit ratings (A2, B3, etc.)...")
            one_digit_ratings = re.findall(r'([A-Z]\d{1}(?!\d))', page_text)
            if one_digit_ratings:
                print(f"Found one-digit ratings: {list(set(one_digit_ratings))}")
            else:
                print("No one-digit ratings found")
            
            # Look for specific HTML elements that might contain the fencer's rating
            print(f"\nLooking for HTML elements with potential fencer ratings...")
            
            # Look for elements that contain both the fencer's name and rating
            fencer_elements = soup.find_all(['div', 'span', 'p', 'h1', 'h2', 'h3'], 
                                          string=re.compile(r'[A-Z]\d{1,2}'))
            
            print(f"Found {len(fencer_elements)} elements with potential ratings:")
            for i, element in enumerate(fencer_elements[:15]):  # Show first 15
                text = element.get_text().strip()
                if len(text) < 200:  # Only show reasonable length text
                    print(f"  {i+1}: {text}")
            
            # Also look for any table cells or structured data
            print(f"\nLooking for table data...")
            tables = soup.find_all('table')
            print(f"Found {len(tables)} tables")
            
            for i, table in enumerate(tables[:3]):  # Check first 3 tables
                print(f"\nTable {i+1}:")
                rows = table.find_all('tr')
                for j, row in enumerate(rows[:5]):  # Show first 5 rows
                    cells = row.find_all(['td', 'th'])
                    row_text = [cell.get_text().strip() for cell in cells]
                    if any('rating' in cell.lower() for cell in row_text):
                        print(f"  Row {j+1}: {row_text}")
            
        else:
            print(f"Failed to get page: {response.status_code}")
            
    except Exception as e:
        print(f"Error: {e}")

def main():
    """Test with a few URLs from the CSV."""
    test_urls = [
        "https://fencingtracker.com//p/100005439/Sabina-Orsi",
        "https://fencingtracker.com//p/100225308/Sochivly-Ou",
        "https://fencingtracker.com//p/100128397/Selina-Kaing"
    ]
    
    for url in test_urls:
        print(f"\n{'='*60}")
        test_rating_extraction(url)
        print(f"{'='*60}")

if __name__ == "__main__":
    main() 