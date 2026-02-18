import pandas as pd
from add_data import get_birth_year
from collectData import collect_fencer_history

# Iris Yang's FencingTracker URL and info
fencer_url = "https://fencingtracker.com/p/100242972/Iris-Yang/history"
fencer_name = "Yang, Iris"
fencer_birth_year = 2010  # As shown on FencingTracker

# Load the existing women-only dataset
csv_path = "WF_fencer_rankings_1980_plus_women_only_final.csv"
df = pd.read_csv(csv_path)

# Check if already present
if (df['name'] == fencer_name).any() and (df['year'] == fencer_birth_year).any():
    print(f"{fencer_name} (b. {fencer_birth_year}) already in dataset.")
    exit(0)

# Fetch Iris Yang's history
print(f"Fetching history for {fencer_name}...")
history = collect_fencer_history(fencer_url, 'WF')

# Build new row
data = {
    'name': fencer_name,
    'url': fencer_url,
    'year': fencer_birth_year,
    'history': str(history)
}

# Append and save
print(f"Adding {fencer_name} to dataset...")
df = pd.concat([df, pd.DataFrame([data])], ignore_index=True)
df.to_csv(csv_path, index=False)
print(f"Done. {fencer_name} added.") 