import pandas as pd
import ast
import requests
from bs4 import BeautifulSoup
from collectData import collect_fencer_history

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9"
}

def get_birth_year(url):
    if not url:
        return None
    try:
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            birth_year = soup.find('h3', class_='text-dark-emphasis float-md-end my-auto ms-auto fst-italic fw-normal')
            if birth_year:
                return birth_year.text.strip()
    except:
        pass
    return None

def is_valid_birth_year(year_str):
    """Check if birth year is valid and >= 1980"""
    if not year_str or pd.isna(year_str):
        return False
    try:
        year = float(year_str)
        return year >= 1980
    except (ValueError, TypeError):
        return False

def has_mens_tournament(history):
    if not history:
        return False
    for bout in history:
        event_type = bout.get('event_type', '').lower()
        if ("men's" in event_type or "men " in event_type) and not ("women" in event_type or "women's" in event_type):
            return True
    return False

def has_womens_tournament(history):
    if not history:
        return False
    for bout in history:
        event_type = bout.get('event_type', '').lower()
        if "women" in event_type or "women's" in event_type:
            return True
    return False

def keep_fencer(history):
    if not history:
        return False
    if has_mens_tournament(history):
        return False
    # If attended mixed/open, must also attend at least one women's event
    attended_mixed_or_open = any(
        ("mixed" in bout.get('event_type', '').lower() or "open" in bout.get('event_type', '').lower())
        for bout in history
    )
    if attended_mixed_or_open:
        return has_womens_tournament(history)
    # Otherwise, keep if not men's
    return True

# Load the initial women-only CSV file (1980+ dataset)
csv_path = "WF_fencer_rankings_1980_plus_women_only_initial.csv"
df = pd.read_csv(csv_path)

print("Column names:", df.columns.tolist())
print(f"Initial women-only fencers (1980+): {len(df)}")
print(f"Birth year range: {df['year'].min()} - {df['year'].max()}")

# Convert string representation of history to actual list of dictionaries
df['history'] = df['history'].apply(ast.literal_eval)

existing_urls = set(df['url'].values)
print(f"Initial existing URLs: {len(existing_urls)}")

# Track ALL opponents that have been checked (across all iterations)
all_checked_opponents = set()

# Recursive search for new fencers
iteration = 1
total_new_fencers_found = 0
new_fencers_1980_plus = 0
new_fencers_women_only = 0

while True:
    print(f"\n{'='*60}")
    print(f"ITERATION {iteration}")
    print(f"{'='*60}")
    
    # Track new opponents found in this iteration
    new_opponents_this_iteration = set()
    total_opponents_checked = 0
    
    # Check all fencers (including newly added ones from previous iterations)
    for index, row in df.iterrows():
        fencer_name = row['name']
        fencer_url = row['url']
        fencer_birth_year = row['year']
        history = row['history']
        
        if history:  # Check if history is not empty
            # Check ALL opponents in the history
            for bout in history:
                total_opponents_checked += 1
                opponent_url = bout.get('opponent_url')
                opponent_name = bout.get('opponent')
                
                # Skip if we've already checked this opponent
                if opponent_url in all_checked_opponents:
                    continue
                
                all_checked_opponents.add(opponent_url)
                
                if opponent_url and opponent_url not in existing_urls and opponent_url not in new_opponents_this_iteration:
                    new_opponents_this_iteration.add(opponent_url)
                opponent_birth_year = get_birth_year(opponent_url)
                # Check if opponent is born in or after 1980
                if is_valid_birth_year(opponent_birth_year):
                    new_fencers_1980_plus += 1
                    # Collect history for the new fencer
                    opponent_history = collect_fencer_history(opponent_url, 'WF')
                    # Apply the new keep_fencer logic
                    if not keep_fencer(opponent_history):
                        print(f"Skipping new fencer (men's or mixed-only): {opponent_name} (b. {opponent_birth_year})")
                        continue
                    new_fencers_women_only += 1
                    print(f"\nFencer: {fencer_name} (b. {fencer_birth_year})")
                    print(f"New opponent found (1980+, women only): {opponent_name} (b. {opponent_birth_year})")
                    print(f"URL: {opponent_url}")
                    print(f"Event: {bout['event_name']} - {bout['event_date']}")
                    print(f"Category: {bout['event_type']} ({bout['event_categories']})")
                    print(f"Bout: {bout['bout']}")
                    print(f"Score: {bout['score']}")
                    print("-" * 50)
                    # Create new row data
                    new_row = {
                        'name': opponent_name,
                        'url': opponent_url,
                        'year': opponent_birth_year,
                        'history': opponent_history
                    }
                    # Append to DataFrame
                    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
                    # Update existing_urls set
                    existing_urls.add(opponent_url)
                    print(f"Added new fencer (1980+, women only): {opponent_name} (b. {opponent_birth_year})")
                    print(f"URL: {opponent_url}")
                    print("-" * 30)
                else:
                    print(f"Skipping opponent born before 1980: {opponent_name} (b. {opponent_birth_year})")
    
    print(f"\nIteration {iteration} Summary:")
    print(f"  Total opponents checked: {total_opponents_checked}")
    print(f"  New opponents found: {len(new_opponents_this_iteration)}")
    print(f"  New fencers added (1980+): {new_fencers_1980_plus}")
    print(f"  New fencers added (women only): {new_fencers_women_only}")
    print(f"  Total fencers in dataset: {len(df)}")
    print(f"  Total opponents checked (all iterations): {len(all_checked_opponents)}")
    
    total_new_fencers_found += len(new_opponents_this_iteration)
    
    # If no new opponents found in this iteration, we're done
    if len(new_opponents_this_iteration) == 0:
        print(f"\n{'='*60}")
        print("NO MORE NEW FENCERS FOUND - SEARCH COMPLETE")
        print(f"{'='*60}")
        break
    
    iteration += 1

# Sort the final dataset by birth year and last name (maintaining the sorted order)
print("\nSorting final dataset by birth year and last name...")
def extract_last_name(full_name):
    """Extract last name from full name"""
    name = full_name.strip()
    if ',' in name:
        return name.split(',')[0].strip()
    parts = name.split()
    if len(parts) > 1:
        return parts[-1]
    return name

df['last_name'] = df['name'].apply(extract_last_name)
df_sorted = df.sort_values(['year', 'last_name'], ascending=[True, True])
df_sorted = df_sorted.drop('last_name', axis=1)

# Save the final updated dataset
output_file = "WF_fencer_rankings_1980_plus_women_only_final.csv"
df_sorted.to_csv(output_file, index=False)

print(f"\nFinal dataset saved: {output_file}")
print(f"Total fencers in final dataset: {len(df_sorted)}")
print(f"Total new fencers discovered: {total_new_fencers_found}")
print(f"New fencers added (1980+): {new_fencers_1980_plus}")
print(f"New fencers added (women only): {new_fencers_women_only}")
print(f"Total iterations performed: {iteration}")

# Handle potential non-numeric values in year column
try:
    year_min = df_sorted['year'].min()
    year_max = df_sorted['year'].max()
    print(f"Final birth year range: {year_min} - {year_max}")
except (TypeError, ValueError):
    # Convert to numeric, ignoring errors
    numeric_years = pd.to_numeric(df_sorted['year'], errors='coerce')
    year_min = numeric_years.min()
    year_max = numeric_years.max()
    print(f"Final birth year range: {year_min} - {year_max}")
    print(f"Note: Some fencers have invalid birth year data")

print(f"\nFinal dataset statistics:")
try:
    print(f"- Fencers born in 1980s: {len(df_sorted[df_sorted['year'] < 1990])}")
    print(f"- Fencers born in 1990s: {len(df_sorted[(df_sorted['year'] >= 1990) & (df_sorted['year'] < 2000)])}")
    print(f"- Fencers born in 2000s: {len(df_sorted[(df_sorted['year'] >= 2000) & (df_sorted['year'] < 2010)])}")
    print(f"- Fencers born in 2010s: {len(df_sorted[df_sorted['year'] >= 2010])}")
except (TypeError, ValueError):
    # Use numeric conversion for statistics
    numeric_years = pd.to_numeric(df_sorted['year'], errors='coerce')
    print(f"- Fencers born in 1980s: {len(df_sorted[numeric_years < 1990])}")
    print(f"- Fencers born in 1990s: {len(df_sorted[(numeric_years >= 1990) & (numeric_years < 2000)])}")
    print(f"- Fencers born in 2000s: {len(df_sorted[(numeric_years >= 2000) & (numeric_years < 2010)])}")
    print(f"- Fencers born in 2010s: {len(df_sorted[numeric_years >= 2010])}")
    print(f"- Fencers with invalid birth year: {len(df_sorted[pd.isna(numeric_years)])}")
