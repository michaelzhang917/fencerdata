import requests
import sys
import json

BASE_URL = "http://127.0.0.1:5001"

def search_fencer_id(name):
    """Search for a fencer by name and return their ID and full name."""
    try:
        response = requests.get(f"{BASE_URL}/api/search", params={'q': name})
        response.raise_for_status()
        fencers = response.json()
        if not fencers:
            print(f"Error: Fencer '{name}' not found.")
            return None, None
        return fencers[0]['id'], fencers[0]['name']
    except requests.exceptions.RequestException as e:
        print(f"Error searching for fencer '{name}': {e}")
        return None, None

def get_fencer_history(fencer_id):
    """Get the full history for a single fencer."""
    try:
        response = requests.get(f"{BASE_URL}/api/fencer-history/{fencer_id}")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching fencer history: {e}")
        return None

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python test_fencer_history.py \"<Fencer Name>\"")
        print("Example: python test_fencer_history.py \"KIEFER, Lee\"")
        sys.exit(1)

    name = sys.argv[1]

    fencer_id, fencer_name = search_fencer_id(name)
    if fencer_id is None:
        sys.exit(1)

    print(f"Found fencer: '{fencer_name}' (ID: {fencer_id})\n")
    print("-" * 30)
    
    data = get_fencer_history(fencer_id)

    if data:
        fencer_details = data.get('fencer', {})
        bouts = data.get('bouts', [])
        
        print(f"Details for {fencer_details.get('name', 'N/A')}:")
        print(f"  Year of Birth: {fencer_details.get('year', 'N/A')}\n")
        
        print(f"Found {len(bouts)} bouts in their history:\n")
        
        for i, bout in enumerate(bouts):
            print(f"  Bout {i+1}:")
            print(f"    Opponent: {bout.get('opponent_name', 'N/A')} (Year: {bout.get('opponent_year', 'N/A')})")
            print(f"    Event:    {bout.get('event_name', 'N/A')}")
            print(f"    Date:     {bout.get('event_date', 'N/A')}")
            print(f"    Score:    {bout.get('score', 'N/A')}")
            print(f"    Place:    {bout.get('place', 'N/A')}\n")
            
    elif data == {}:
        print("No history found for this fencer.")
    else:
        print("Failed to retrieve fencer history.") 