# This script scrapes fencer ranking data from https://fencingtracker.com/
# and stores it in a pandas DataFrame.

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re

BASE_URL = "https://fencingtracker.com/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9"
}

WEAPON_PATHS = ['strength/WF/D/', 'strength/MF/D/', 
                'strength/WE/D/', 'strength/ME/D/',
                'strength/WS/D/', 'strength/MS/D/'
]

YEAR_PATHS = [
    "2012", "2011", "2010", "2009","2008", "2007", "2006", "2005", "2004"
]


def collect_fencer_history(url, weapon):
    if 'WF' in weapon or 'MF' in weapon:
        weapon = 'Foil'
    elif 'WS' in weapon or 'MS' in weapon:
        weapon = 'Sabre'
    else:
        weapon = 'Epee'
        
    history = []
    print(f"Fetching {url}")
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        print(f"Failed to fetch {url}")
        return
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find all event sections
    event_sections = soup.find_all('div', class_='table-responsive mb-5')
    
    for section in event_sections:
        # Get event details from the preceding headers
        event_name = section.find_previous('h4').text.strip()
        event_category = section.find_previous('h5').text.strip()
        event_placement = section.find_previous('h6').text.strip()
        
        # Extract date from event category
        date_match = re.search(r',\s*([A-Za-z]+\s+\d+,\s+\d{4})', event_category)
        event_date = date_match.group(1) if date_match else ''
        
        # Extract event type and category
        event_type = event_category.split('(')[0].strip()
        event_categories = re.search(r'\((.*?)\)', event_category)
        event_categories = event_categories.group(1) if event_categories else ''
        
        rows = section.select('table tbody tr')
        if weapon in event_category and 'Mixed' not in event_category:
            for row in rows:
                cols = row.find_all('td')
                if len(cols) < 10:
                    continue
                    
                bout = cols[0].text.strip()
                difficulty = cols[1].find('span')['data-tt'] if cols[1].find('span') else ''
                score = cols[2].text.strip()
                opponent = cols[3].text.strip()
                opponent_url = BASE_URL + cols[3].find('a')['href'] if cols[3].find('a') else None
                country = cols[4].find('span')['title'] if cols[4].find('span') else ''
                seed = cols[5].text.strip()
                rank = cols[6].text.strip()
                rating = cols[7].text.strip()
                place = cols[8].text.strip()
                club = cols[9].text.strip()
                opponent_strength = cols[10].text.strip()
                strength = cols[11].text.strip()
                change = cols[12].text.strip()
                victory_chance = cols[13].text.strip()

                history.append({
                    'event_name': event_name,
                    'event_type': event_type,
                    'event_categories': event_categories,
                    'event_date': event_date,
                    'event_placement': event_placement,
                    'bout': bout,
                    'difficulty': difficulty,
                    'score': score,
                    'opponent': opponent,
                    'opponent_url': opponent_url,
                    'country': country,
                    'seed': seed,
                    'rank': rank,
                    'rating': rating,
                    'place': place,
                    'club': club,
                    'opponent_strength': opponent_strength,
                    'strength': strength,
                    'change': change,
                    'victory_chance': victory_chance
                })

    return history

def scrape_ranking_page(weapon, year):
    fencer_data = []
    url = BASE_URL + weapon + year
    print(f"Fetching {url}")
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        print(f"Failed to fetch {url}")
        return

    soup = BeautifulSoup(response.text, 'html.parser')
    rows = soup.select('table tbody tr')
    for row in rows:
        cols = row.find_all('td')
        if len(cols) < 5:
            continue
        name = cols[1].text.strip()
        link_tag = cols[1].find('a')
        profile_url = BASE_URL + link_tag['href'] if link_tag else None 
        profile_url += "/history" 


        fencer_data.append({
            'name': name,
            'year': year,
            'url': profile_url,
            'history': collect_fencer_history(profile_url, weapon)
        })
    return fencer_data

if __name__ == "__main__":

    for weapon_path in WEAPON_PATHS:
        fencer_data = []
        for year_path in YEAR_PATHS:
            fencer_data += scrape_ranking_page(weapon_path, year_path)
        # Convert to DataFrame
        df = pd.DataFrame(fencer_data)
        print(df.head())
        df.to_csv(weapon_path[9:11] + "_fencer_rankings.csv", index=False)
        print("Data saved to" +  weapon_path[9:11] + "fencer_rankings.csv")
        time.sleep(1)



