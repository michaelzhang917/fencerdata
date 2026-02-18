import pandas as pd
import ast

# Load a small sample to check
df = pd.read_csv("WF_fencer_rankings_1980_plus.csv")
print(f"Loaded {len(df)} fencers")

# Check first 100 fencers for men's tournaments
mens_events = set()
mens_fencers = []

def is_mens_tournament(event_type):
    """Check if this is a men's tournament (not women's)"""
    event_lower = event_type.lower()
    
    # Check for men's tournaments (but not women's)
    if any(keyword in event_lower for keyword in ['men\'s', 'men ']):
        # Make sure it's not a women's tournament
        if not any(keyword in event_lower for keyword in ['women', 'women\'s']):
            return True
    return False

for i in range(min(100, len(df))):
    row = df.iloc[i]
    history = ast.literal_eval(row['history'])
    
    for bout in history:
        event_type = bout.get('event_type', '')
        if is_mens_tournament(event_type):
            mens_events.add(event_type)
            mens_fencers.append(row['name'])
            print(f"Men's tournament: {row['name']} - {event_type}")

print(f"\nMen's event types found: {len(mens_events)}")
for event in sorted(mens_events):
    print(f"  - {event}")

print(f"\nFencers with men's tournaments: {len(set(mens_fencers))}")
for fencer in list(set(mens_fencers))[:10]:
    print(f"  - {fencer}")

# Also check for any event types that might be mixed or unclear
print(f"\n{'='*60}")
print("CHECKING FOR MIXED/UNCLEAR EVENT TYPES")
print(f"{'='*60}")

all_event_types = set()
for i in range(min(100, len(df))):
    row = df.iloc[i]
    history = ast.literal_eval(row['history'])
    
    for bout in history:
        event_type = bout.get('event_type', '')
        all_event_types.add(event_type)

# Look for events that don't specify gender
gender_neutral = []
for event_type in all_event_types:
    if not any(keyword in event_type.lower() for keyword in ['women', 'men', 'women\'s', 'men\'s']):
        gender_neutral.append(event_type)

print(f"Gender-neutral event types: {len(gender_neutral)}")
for event in sorted(gender_neutral):
    print(f"  - {event}") 