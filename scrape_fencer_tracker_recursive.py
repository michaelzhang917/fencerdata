import requests
from bs4 import BeautifulSoup
import json
import re
import os
import time

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Safari/537.36"
}

def get_profile_data(profile_url):
    r = requests.get(profile_url, headers=HEADERS)
    soup = BeautifulSoup(r.text, 'html.parser')
    # Name
    name_tag = soup.find('h1', class_='fw-bold')
    name = name_tag.text.strip() if name_tag else None
    # Birth year
    birth_tag = soup.find('h3', class_='text-dark-emphasis')
    birth_year = birth_tag.text.strip() if birth_tag else None
    # Nationality
    flag_span = soup.find('span', class_='flag-icon')
    nationality = flag_span['title'] if flag_span and flag_span.has_attr('title') else None
    # Club
    club_link = soup.find('a', href=re.compile(r'/club/'))
    club = club_link.text.strip() if club_link else None
    # Parse rating history
    rating_history = []
    rating_h3 = soup.find('h3', string=re.compile(r'Rating History', re.I))
    rating_table = None
    if rating_h3:
        next_sibling = rating_h3.find_next_sibling()
        while next_sibling and next_sibling.name != 'table':
            next_sibling = next_sibling.find_next_sibling()
        rating_table = next_sibling if next_sibling and next_sibling.name == 'table' else None
    if rating_table:
        for row in rating_table.find_all('tr')[1:]:
            cells = row.find_all('td')
            if len(cells) >= 3:
                rating_history.append({
                    'weapon': cells[0].text.strip(),
                    'rating': cells[1].text.strip(),
                    'date': cells[2].text.strip()
                })
    else:
        rating_history = ['U']
    return {
        'name': name,
        'birth_year': birth_year,
        'nationality': nationality,
        'club': club,
        'rating_history': rating_history,
        'profile_url': profile_url
    }

def get_history_data(history_url):
    r = requests.get(history_url, headers=HEADERS)
    soup = BeautifulSoup(r.text, 'html.parser')
    events = []
    comp_h3 = soup.find('h3', string=re.compile(r'Competition History', re.I))
    if not comp_h3:
        return events
    current = comp_h3
    while True:
        event_h4 = current.find_next('h4')
        if not event_h4:
            break
        event_name = event_h4.text.strip()
        event_h5 = event_h4.find_next_sibling('h5')
        event_type, event_class, event_date = None, None, None
        if event_h5:
            h5_text = event_h5.get_text(separator=' ').strip()
            match = re.match(r"(.+?)\s*\((.+?)\),\s*(.+)", h5_text)
            if match:
                event_type = match.group(1).strip()
                event_class = match.group(2).strip()
                event_date = match.group(3).strip()
            else:
                event_type = h5_text
        event_h6 = event_h5.find_next_sibling('h6') if event_h5 else None
        placement, seed, rank, rating = None, None, None, None
        if event_h6:
            h6_text = event_h6.get_text(separator=' ').strip()
            placement_match = re.search(r"Place\s+([\d]+\s+of\s+\d+)", h6_text)
            seed_match = re.search(r"Seed\s+(\d+)", h6_text)
            rank_match = re.search(r"Rank\s+(\d+)", h6_text)
            rating_match = re.search(r"Rating\s+([A-Z0-9]+)", h6_text)
            placement = placement_match.group(1) if placement_match else None
            seed = seed_match.group(1) if seed_match else None
            rank = rank_match.group(1) if rank_match else None
            rating = rating_match.group(1) if rating_match else None
        bouts_table = event_h6.find_next('table') if event_h6 else None
        bouts = []
        if bouts_table:
            for row in bouts_table.find_all('tr')[1:]:
                cells = row.find_all('td')
                if len(cells) >= 14:
                    opponent_link_tag = cells[3].find('a')
                    opponent_link = (
                        'https://fencingtracker.com' + opponent_link_tag['href']
                        if opponent_link_tag and opponent_link_tag.has_attr('href')
                        else None
                    )
                    bout = {
                        'bout_type': cells[0].text.strip(),
                        'score': cells[2].text.strip(),
                        'opponent_name': cells[3].text.strip(),
                        'opponent_link': opponent_link,
                        'opponent_seed': cells[5].text.strip(),
                        'opponent_rank': cells[6].text.strip(),
                        'opponent_rating': cells[7].text.strip(),
                        'opponent_place': cells[8].text.strip(),
                        'opponent_club': cells[9].text.strip(),
                        'opponent_strength': cells[10].text.strip(),
                        'fencer_strength': cells[11].text.strip(),
                        'change': cells[12].text.strip(),
                        'victory_chance': cells[13].text.strip(),
                    }
                    bouts.append(bout)
        events.append({
            'event_name': event_name,
            'event_type': event_type,
            'event_class': event_class,
            'event_date': event_date,
            'placement': placement,
            'seed': seed,
            'rank': rank,
            'rating': rating,
            'bouts': bouts,
        })
        current = bouts_table if bouts_table else event_h4
    return events

def has_mens_tournament(events):
    mens_count = 0
    womens_count = 0
    
    for event in events:
        etype = (event.get('event_type') or '').lower()
        # More precise check for men's events
        if (("men's" in etype or " men " in etype or etype.startswith("men ")) and 
            not ("women" in etype or "women's" in etype or "wormen" in etype)):
            mens_count += 1
            print(f"Men's event found: {etype}")
        
        # Count women's events
        if "women" in etype or "women's" in etype:
            womens_count += 1
    
    # If there are men's events, but significantly more women's events, 
    # it's likely a data entry error - still include the fencer
    if mens_count > 0:
        if womens_count > mens_count :  # At least more women's events
            print(f"Data error detected: {mens_count} men's events vs {womens_count} women's events - including fencer anyway")
            return False
        else:
            return True
    
    return False

def has_foil_events(events):
    """Check if fencer has participated in any foil events"""
    for event in events:
        etype = (event.get('event_type') or '').lower()
        if 'foil' in etype:
            return True
    return False

def only_mixed_events(events):
    """Check if fencer only participates in mixed events"""
    if not events:
        return False
    for event in events:
        etype = (event.get('event_type') or '').lower()
        if 'mixed' in etype:
            continue
        else:
            return False  # Found a non-mixed event
    return True  # All events are mixed

def is_strictly_womens_foil(etype):
    etype = etype.lower()
    if 'women' in etype and 'foil' in etype:
        return True
    return False

def scrape_fencer_recursive(start_url):
    queue = [start_url]
    visited = set()
    out_dir = os.path.join('fencer_data', 'WF')
    os.makedirs(out_dir, exist_ok=True)
    while queue:
        print(f"Queue length: {len(queue)}")
        url = queue.pop(0)
        if url in visited:
            continue
        print(f"Scraping: {url}")
        try:
            # Get basic profile info first (just name and birth year for file path)
            profile = get_profile_data(url)
            birth_year = profile.get('birth_year', 'XXXX')
            name = (profile.get('name') or 'fencer').replace(' ', '').replace(',', '')
            year_dir = os.path.join(out_dir, str(birth_year))
            os.makedirs(year_dir, exist_ok=True)
            fname = f'DOB{birth_year}_{name}.json'
            out_path = os.path.join(year_dir, fname)
            
            if os.path.exists(out_path):
                print(f"File exists, reading existing data: {profile.get('name')}")
                # Read existing file to get opponent URLs
                with open(out_path, 'r') as f:
                    existing_data = json.load(f)
                
                # Check if the existing fencer is a valid women's foil fencer before adding opponents
                events = existing_data.get('history', [])
                
                # Debug: print all event types for this fencer
                print(f"All event types for {profile.get('name')}: {[ (event.get('event_type') or '').lower() for event in events ]}")
                print(f"First 3 event dicts for {profile.get('name')}: {events[:3]}")
                # Print why each event fails the filter
                for event in events:
                    etype = (event.get('event_type') or '').lower()
                    
                # Check if there is at least one strictly women's foil event
                valid_womens_foil_events = [event for event in events if is_strictly_womens_foil(event.get('event_type') or '')]
                print(f"Count of valid_womens_foil_events: {len(valid_womens_foil_events)}")
                print(f"First 3 valid_womens_foil_events: {valid_womens_foil_events[:3]}")
                if valid_womens_foil_events:
                    print(f"Adding opponents from {len(valid_womens_foil_events)} strictly women's foil events for {profile.get('name')}")
                    for event in valid_womens_foil_events:
                        for bout in event.get('bouts', []):
                            opp_url = bout.get('opponent_link')
                            if opp_url:
                                opp_url = re.sub(r'/history/?$', '', opp_url)
                                if opp_url not in visited and opp_url not in queue:
                                    queue.append(opp_url)
                else:
                    print(f"Existing fencer {profile.get('name')} is not a valid women's foil fencer - not adding opponents to queue")
                
                visited.add(url)
                continue
            
            # If file doesn't exist, proceed with scraping
            history_url = url.rstrip('/') + '/history'
            events = get_history_data(history_url)
            profile['history'] = events
            
            print(f"Found {len(events)} events for {profile.get('name')}")
            if events:
                print(f"First few event types: {[e.get('event_type', 'N/A') for e in events[:3]]}")
            
            # Check if fencer participates in foil events
            if not has_foil_events(events):
                print(f"Skipping (no foil events): {profile.get('name')}")
                visited.add(url)
                continue
            
            # Check if fencer only participates in mixed events
            if only_mixed_events(events):
                print(f"Skipping (only mixed events): {profile.get('name')}")
                visited.add(url)
                continue
            
            # Check for men's events - if found, skip and don't add opponents to queue
            if has_mens_tournament(events):
                print(f"Skipping (men's event found): {profile.get('name')}")
                visited.add(url)
                continue
            
            # Save JSON
            with open(out_path, 'w') as f:
                json.dump(profile, f, indent=2)
            print(f"Saved data to {out_path}")
            
            # Add new opponent links to queue (only for valid women's foil bouts, not mixed)
            for event in events:
                etype = (event.get('event_type') or '').lower()
                # Only process strictly women's foil events (not mixed)
                if (
                    'women' in etype and
                    'foil' in etype 
                ):
                    for bout in event.get('bouts', []):
                        opp_url = bout.get('opponent_link')
                        if opp_url:
                            opp_url = re.sub(r'/history/?$', '', opp_url)
                            if opp_url not in visited and opp_url not in queue:
                                queue.append(opp_url)
            visited.add(url)
            # time.sleep(1)  # Be polite to the server
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            visited.add(url)

if __name__ == '__main__':
    start_url = input('Enter starting FencingTracker fencer profile URL: ').strip()
    scrape_fencer_recursive(start_url) 