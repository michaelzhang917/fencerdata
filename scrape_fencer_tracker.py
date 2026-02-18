import requests
from bs4 import BeautifulSoup
import json
import re
import os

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
        # Find the next table after the h3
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
        'rating_history': rating_history
    }

def get_history_data(history_url):
    r = requests.get(history_url, headers=HEADERS)
    soup = BeautifulSoup(r.text, 'html.parser')
    events = []

    # Find the Competition History section
    comp_h3 = soup.find('h3', string=re.compile(r'Competition History', re.I))
    if not comp_h3:
        return events

    current = comp_h3
    while True:
        # Find the next event (h4)
        event_h4 = current.find_next('h4')
        if not event_h4:
            break
        event_name = event_h4.text.strip()

        # Event type, class, date (h5)
        event_h5 = event_h4.find_next_sibling('h5')
        event_type, event_class, event_date = None, None, None
        if event_h5:
            h5_text = event_h5.get_text(separator=' ').strip()
            # Example: "Y-14 Women's Foil (A4, Y14), March 8, 2025"
            match = re.match(r"(.+?)\s*\((.+?)\),\s*(.+)", h5_text)
            if match:
                event_type = match.group(1).strip()
                event_class = match.group(2).strip()
                event_date = match.group(3).strip()
            else:
                event_type = h5_text

        # Placement, seed, rank, rating (h6)
        event_h6 = event_h5.find_next_sibling('h6') if event_h5 else None
        placement, seed, rank, rating = None, None, None, None
        if event_h6:
            h6_text = event_h6.get_text(separator=' ').strip()
            # Example: "Place 2 of 234, Seed 8, Rank 9, Rating A24"
            placement_match = re.search(r"Place\s+([\d]+\s+of\s+\d+)", h6_text)
            seed_match = re.search(r"Seed\s+(\d+)", h6_text)
            rank_match = re.search(r"Rank\s+(\d+)", h6_text)
            rating_match = re.search(r"Rating\s+([A-Z0-9]+)", h6_text)
            placement = placement_match.group(1) if placement_match else None
            seed = seed_match.group(1) if seed_match else None
            rank = rank_match.group(1) if rank_match else None
            rating = rating_match.group(1) if rating_match else None

        # Find the next table (bouts)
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

def get_bouts_data(event_url):
    r = requests.get(event_url, headers=HEADERS)
    soup = BeautifulSoup(r.text, 'html.parser')
    bouts = []
    # Find the bouts table (adjust selector as needed)
    bouts_table = None
    for table in soup.find_all('table'):
        if 'Bout' in table.text or 'Score' in table.text:
            bouts_table = table
            break
    if not bouts_table:
        return bouts
    for row in bouts_table.find_all('tr')[1:]:
        cells = row.find_all('td')
        if len(cells) >= 10:
            bout = {
                'bout_type': cells[0].text.strip(),
                'score': cells[1].text.strip(),
                'opponent_name': cells[2].text.strip(),
                'opponent_link': cells[2].find('a')['href'] if cells[2].find('a') else None,
                'opponent_seed': cells[3].text.strip(),
                'opponent_rank': cells[4].text.strip(),
                'opponent_place': cells[5].text.strip(),
                'opponent_strength': cells[6].text.strip(),
                'fencer_strength': cells[7].text.strip(),
                'change': cells[8].text.strip(),
                'victory_chance': cells[9].text.strip()
            }
            bouts.append(bout)
    return bouts

def scrape_fencer(fencer_url):
    profile = get_profile_data(fencer_url)
    history_url = fencer_url.rstrip('/') + '/history'
    events = get_history_data(history_url)
    profile['history'] = events
    return profile

if __name__ == '__main__':
    url = input('Enter FencingTracker fencer profile URL: ').strip()
    data = scrape_fencer(url)
    # Prepare directory and filename
    birth_year = data.get('birth_year', 'XXXX')
    name = (data.get('name') or 'fencer').replace(' ', '').replace(',', '')
    out_dir = os.path.join('fencer_data', 'WF')
    os.makedirs(out_dir, exist_ok=True)
    fname = f'BOA{birth_year}_{name}.json'
    out_path = os.path.join(out_dir, fname)
    with open(out_path, 'w') as f:
        json.dump(data, f, indent=2)
    print(f'Saved data to {out_path}') 