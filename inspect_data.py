import pandas as pd
import ast

# Load the CSV file
df = pd.read_csv("WF_fencer_rankings_full.csv")

# Find the Liu, Enjia sherry fencer
fencer = df[df['name'] == 'Liu,  Enjia sherry'].iloc[0]

print("Fencer name:", fencer['name'])
print("\nHistory data type:", type(fencer['history']))

# Parse the history
history = ast.literal_eval(fencer['history'])

print(f"\nNumber of bouts: {len(history)}")
print("\nFirst bout structure:")
if history:
    first_bout = history[0]
    print("Available fields:")
    for key, value in first_bout.items():
        print(f"  {key}: {value}")

print("\nSample of first 3 bouts:")
for i, bout in enumerate(history[:3]):
    print(f"\nBout {i+1}:")
    for key, value in bout.items():
        print(f"  {key}: {value}") 