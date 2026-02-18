import pandas as pd
import ast

def check_mens_tournaments():
    """Check for men's tournaments in the dataset"""
    
    # Load the filtered dataset
    df = pd.read_csv("WF_fencer_rankings_1980_plus.csv")
    print(f"Loaded {len(df)} fencers from 1980+ dataset")
    
    # Convert string representation of history to actual list of dictionaries
    df['history'] = df['history'].apply(ast.literal_eval)
    
    # Collect all unique event types
    all_event_types = set()
    mens_event_types = set()
    fencers_with_mens_tournaments = set()
    
    for index, row in df.iterrows():
        fencer_name = row['name']
        history = row['history']
        
        if history:
            for bout in history:
                event_type = bout.get('event_type', '')
                all_event_types.add(event_type)
                
                # Check if this is a men's tournament
                if any(keyword in event_type.lower() for keyword in ['men', 'men\'s', 'male']):
                    mens_event_types.add(event_type)
                    fencers_with_mens_tournaments.add(fencer_name)
                    print(f"Men's tournament found: {fencer_name} - {event_type}")
    
    print(f"\n{'='*60}")
    print("ANALYSIS RESULTS")
    print(f"{'='*60}")
    print(f"Total unique event types: {len(all_event_types)}")
    print(f"Men's event types found: {len(mens_event_types)}")
    print(f"Fencers with men's tournaments: {len(fencers_with_mens_tournaments)}")
    
    print(f"\nAll event types containing 'men':")
    for event_type in sorted(mens_event_types):
        print(f"  - {event_type}")
    
    print(f"\nSample of fencers with men's tournaments:")
    for fencer in list(fencers_with_mens_tournaments)[:10]:
        print(f"  - {fencer}")
    
    # Check for other patterns that might indicate men's tournaments
    print(f"\n{'='*60}")
    print("CHECKING FOR OTHER PATTERNS")
    print(f"{'='*60}")
    
    # Look for event types that don't specify gender
    gender_neutral_events = set()
    for event_type in all_event_types:
        if not any(keyword in event_type.lower() for keyword in ['women', 'men', 'female', 'male']):
            gender_neutral_events.add(event_type)
    
    print(f"Gender-neutral event types: {len(gender_neutral_events)}")
    print("Sample gender-neutral events:")
    for event_type in list(gender_neutral_events)[:10]:
        print(f"  - {event_type}")
    
    return mens_event_types, fencers_with_mens_tournaments

if __name__ == "__main__":
    mens_events, mens_fencers = check_mens_tournaments() 