import pandas as pd
import re
import ast
from difflib import SequenceMatcher

def normalize_name(name):
    """Normalize name by removing brackets, dots, extra spaces, and converting to lowercase"""
    name = re.sub(r'\(.*?\)', '', name)
    name = name.replace('.', '')
    name = name.strip().lower()
    name = re.sub(r'\s+', ' ', name)
    return name

def calculate_similarity(name1, name2):
    """Calculate similarity between two names using SequenceMatcher"""
    return SequenceMatcher(None, name1.lower(), name2.lower()).ratio()

def find_fencer(df, last_name, first_name, threshold=0.6):
    """Find fencer by last name and first name with flexible matching and fuzzy search"""
    last_name = last_name.strip().lower()
    first_name = first_name.strip().lower()
    exact_matches = []
    fuzzy_matches = []
    
    for idx, row in df.iterrows():
        name = str(row['name'])
        norm_name = normalize_name(name)
        
        # Try to split by comma (Last, First format)
        if ',' in norm_name:
            parts = [p.strip() for p in norm_name.split(',', 1)]
            if len(parts) == 2:
                ln, fn = parts
                # Check for exact matches
                if ln == last_name:
                    if (first_name in fn or fn in first_name or 
                        fn.startswith(first_name) or first_name.startswith(fn)):
                        exact_matches.append(row)
                        continue
                
                # Check for fuzzy matches
                ln_similarity = calculate_similarity(ln, last_name)
                fn_similarity = calculate_similarity(fn, first_name)
                avg_similarity = (ln_similarity + fn_similarity) / 2
                
                if avg_similarity >= threshold:
                    fuzzy_matches.append((row, avg_similarity))
        else:
            # If no comma, check if both names are present
            if last_name in norm_name and first_name in norm_name:
                exact_matches.append(row)
                continue
            
            # Check for fuzzy matches in full name
            full_similarity = calculate_similarity(norm_name, f"{first_name} {last_name}")
            if full_similarity >= threshold:
                fuzzy_matches.append((row, full_similarity))
    
    # Sort fuzzy matches by similarity score (highest first)
    fuzzy_matches.sort(key=lambda x: x[1], reverse=True)
    
    return exact_matches, [match[0] for match in fuzzy_matches]

def display_match_history(fencer_info):
    """Display match history for a fencer"""
    print(f"\n=== Match History for {fencer_info['name']} ===")
    
    history = fencer_info['history']
    if isinstance(history, str):
        try:
            history = ast.literal_eval(history)
        except Exception:
            print("  (Could not parse history)")
            history = []
    
    if not history:
        print("  No match history available.")
        return
    
    for i, bout in enumerate(history, 1):
        print(f"\n  Bout {i}:")
        
        # Display event information
        if 'event_name' in bout:
            print(f"    Event: {bout['event_name']}")
        
        # Display date and extract year
        if 'event_date' in bout:
            print(f"    Date: {bout['event_date']}")
            # Extract year from event_date (format: "April 13, 2025")
            try:
                year = bout['event_date'].split(', ')[-1]
                print(f"    Year: {year}")
            except:
                pass
        
        # Display opponent
        if 'opponent' in bout:
            print(f"    Opponent: {bout['opponent']}")
        
        # Display score
        if 'score' in bout:
            print(f"    Score: {bout['score']}")
        
        # Display result (win/loss based on score)
        if 'score' in bout:
            try:
                fencer_score, opponent_score = map(int, bout['score'].split(':'))
                result = "Win" if fencer_score > opponent_score else "Loss"
                print(f"    Result: {result}")
            except:
                pass

def main():
    # Load the CSV file
    csv_path = "WF_fencer_rankings_1980_plus_women_only_final.csv"
    df = pd.read_csv(csv_path)
    
    # Query parameters
    last_name = 'Zhang'
    first_name = 'Selene'
    
    print(f"Searching for fencer: {first_name} {last_name}")
    
    # Find the fencer
    exact_matches, fuzzy_matches = find_fencer(df, last_name, first_name)
    
    if exact_matches:
        print(f"\nFound {len(exact_matches)} exact match(es):")
        for i, fencer in enumerate(exact_matches, 1):
            print(f"{i}. {fencer['name']}")
        
        # Display history for exact matches
        for i, fencer in enumerate(exact_matches, 1):
            print(f"\n{'='*50}")
            display_match_history(fencer)
    
    # if fuzzy_matches:
    #     print(f"\nFound {len(fuzzy_matches)} close match(es):")
    #     for i, fencer in enumerate(fuzzy_matches, 1):
    #         print(f"{i}. {fencer['name']}")
        
    #     # Display history for fuzzy matches
    #     for i, fencer in enumerate(fuzzy_matches, 1):
    #         print(f"\n{'='*50}")
    #         display_match_history(fencer)


if __name__ == "__main__":
    main()

