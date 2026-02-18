import requests
import sys
import json

BASE_URL = "http://127.0.0.1:5001"

def search_fencer_id(name):
    """Search for a fencer by name and return their ID."""
    try:
        response = requests.get(f"{BASE_URL}/api/search", params={'q': name})
        response.raise_for_status()
        fencers = response.json()
        if not fencers:
            print(f"Error: Fencer '{name}' not found.")
            return None, None
        # Return the first match
        return fencers[0]['id'], fencers[0]['name']
    except requests.exceptions.RequestException as e:
        print(f"Error searching for fencer '{name}': {e}")
        return None, None

def get_bout_history(id1, id2):
    """Get the bout history between two fencer IDs."""
    try:
        response = requests.get(f"{BASE_URL}/api/bout-history/{id1}/{id2}")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching bout history: {e}")
        return None

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python test_bout_history.py \"<Fencer 1 Name>\" \"<Fencer 2 Name>\"")
        print("Example: python test_bout_history.py \"DERIGLAZOVA, Inna\" \"VOLPI, Alice\"")
        sys.exit(1)

    name1 = sys.argv[1]
    name2 = sys.argv[2]

    fencer1_id, fencer1_name = search_fencer_id(name1)
    if fencer1_id is None:
        sys.exit(1)

    fencer2_id, fencer2_name = search_fencer_id(name2)
    if fencer2_id is None:
        sys.exit(1)

    print(f"Found fencers: '{fencer1_name}' (ID: {fencer1_id}) and '{fencer2_name}' (ID: {fencer2_id})\n")
    print("-" * 30)
    
    history = get_bout_history(fencer1_id, fencer2_id)

    if history:
        print(f"Bout history between {fencer1_name} and {fencer2_name}:\n")
        for i, bout in enumerate(history):
            print(f"  Match {i+1}:")
            print(f"    Event: {bout.get('event_name', 'N/A')}")
            print(f"    Date: {bout.get('event_date', 'N/A')}")
            print(f"    Score: {bout.get('score', 'N/A')}")
            print(f"    Place: {bout.get('place', 'N/A')}")
            print(f"    (From Fencer ID {bout.get('fencer_id')}'s perspective)\n")
    elif history == []:
        print("No bout history found between these two fencers.")
    else:
        print("Failed to retrieve bout history.") 