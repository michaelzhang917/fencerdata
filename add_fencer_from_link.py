import sys
import pandas as pd
import subprocess
from add_data import get_birth_year
from collectData import collect_fencer_history

# Usage: python add_fencer_from_link.py "<fencer_tracker_url>" "<csv_path>"

if len(sys.argv) < 3:
    print("Usage: python add_fencer_from_link.py <fencer_tracker_url> <csv_path>")
    sys.exit(1)

fencer_url = sys.argv[1]
csv_path = sys.argv[2]

# Try to extract name from URL (fallback to None)
try:
    # e.g. .../Iris-Yang/history -> 'Yang, Iris'
    slug = fencer_url.split('/')[-2]
    parts = slug.split('-')
    if len(parts) >= 2:
        fencer_name = f"{parts[-1].capitalize()}, {' '.join([p.capitalize() for p in parts[:-1]])}"
    else:
        fencer_name = slug.replace('-', ' ').title()
except Exception:
    fencer_name = None

birth_year = get_birth_year(fencer_url)
if not birth_year:
    print("Could not fetch birth year for fencer.")
    sys.exit(1)

history = collect_fencer_history(fencer_url, 'foil')
if not history:
    print("Could not fetch bout history for fencer.")
    sys.exit(1)

# Load CSV and check for existing fencer
try:
    df = pd.read_csv(csv_path)
except Exception as e:
    print(f"Could not read CSV: {e}")
    sys.exit(1)

if fencer_name and ((df['name'] == fencer_name) & (df['year'] == birth_year)).any():
    print(f"{fencer_name} (b. {birth_year}) already in dataset.")
else:
    # Append fencer and bouts (minimal: just add to CSV, assuming collect_fencer_history handles details)
    # You may want to expand this to add all bouts, but for now, just add the fencer row
    new_row = {
        'name': fencer_name,
        'year': birth_year,
        # Add other columns as needed, or fill with blanks/defaults
    }
    df = df.append(new_row, ignore_index=True)
    df.to_csv(csv_path, index=False)
    print(f"Added {fencer_name} (b. {birth_year}) to {csv_path}.")

# Now update the database
print("Updating database...")
subprocess.run([sys.executable, "create_database.py"])
print("Database updated.") 