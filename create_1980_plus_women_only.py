import pandas as pd
import ast

def has_mens_tournament(history):
    """Check if fencer has attended any men's tournaments"""
    if not history:
        return False
    for bout in history:
        event_type = bout.get('event_type', '').lower()
        if ("men's" in event_type or "men " in event_type) and not ("women" in event_type or "women's" in event_type):
            return True
    return False

def has_womens_tournament(history):
    """Check if fencer has attended any women's tournaments"""
    if not history:
        return False
    for bout in history:
        event_type = bout.get('event_type', '').lower()
        if "women" in event_type or "women's" in event_type:
            return True
    return False

def keep_fencer(history):
    """Determine if fencer should be kept based on tournament history"""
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

def create_1980_plus_women_only():
    """Create a clean 1980+ women-only dataset"""
    
    print("Loading sorted dataset...")
    df = pd.read_csv("WF_fencer_rankings_sorted.csv")
    print(f"Original dataset: {len(df)} fencers")
    print(f"Birth year range: {df['year'].min()} - {df['year'].max()}")
    
    # Filter by birth year (1980+)
    print("\nFiltering by birth year (1980+)...")
    df_1980_plus = df[df['year'] >= 1980].copy()
    print(f"After 1980+ filter: {len(df_1980_plus)} fencers")
    
    # Convert string representation of history to actual list of dictionaries
    print("Converting history data...")
    df_1980_plus['history'] = df_1980_plus['history'].apply(ast.literal_eval)
    
    # Analyze tournament types before filtering
    print("\nAnalyzing tournament types...")
    mens_fencers = 0
    mixed_only_fencers = 0
    women_only_fencers = 0
    
    for idx, row in df_1980_plus.iterrows():
        history = row['history']
        if has_mens_tournament(history):
            mens_fencers += 1
        elif any(("mixed" in bout.get('event_type', '').lower() or "open" in bout.get('event_type', '').lower()) for bout in history):
            if has_womens_tournament(history):
                women_only_fencers += 1
            else:
                mixed_only_fencers += 1
        else:
            women_only_fencers += 1
    
    print(f"Fencers with men's tournaments: {mens_fencers}")
    print(f"Fencers with mixed/open only (no women's): {mixed_only_fencers}")
    print(f"Fencers with women's tournaments (including mixed+women's): {women_only_fencers}")
    
    # Filter out fencers who don't meet the criteria
    print("\nFiltering out men's and mixed-only fencers...")
    df_women_only = df_1980_plus[df_1980_plus['history'].apply(keep_fencer)].copy()
    print(f"After women-only filter: {len(df_women_only)} fencers")
    
    # Show sample of removed fencers
    removed_fencers = df_1980_plus[~df_1980_plus['history'].apply(keep_fencer)]
    print(f"\nSample of removed fencers:")
    for idx, row in removed_fencers.head(10).iterrows():
        print(f"  - {row['name']} (b. {row['year']})")
    
    # Show statistics by decade
    print(f"\nWomen-only fencers by decade:")
    df_women_only['decade'] = (df_women_only['year'] // 10) * 10
    decade_counts = df_women_only['decade'].value_counts().sort_index()
    for decade, count in decade_counts.items():
        if pd.notna(decade):
            print(f"  {int(decade)}s: {count} fencers")
    
    # Show sample of oldest and youngest fencers
    print(f"\nSample of oldest women-only fencers:")
    print("=" * 60)
    oldest_fencers = df_women_only.head(10)
    for idx, row in oldest_fencers.iterrows():
        print(f"{row['year']:>4} | {row['name']}")
    
    print(f"\nSample of youngest women-only fencers:")
    print("=" * 60)
    youngest_fencers = df_women_only.tail(10)
    for idx, row in youngest_fencers.iterrows():
        print(f"{row['year']:>4} | {row['name']}")
    
    # Save the filtered dataset
    output_file = "WF_fencer_rankings_1980_plus_women_only_initial.csv"
    print(f"\nSaving women-only dataset to: {output_file}")
    df_women_only = df_women_only.drop('decade', axis=1)  # Remove temporary column
    df_women_only.to_csv(output_file, index=False)
    
    print(f"Dataset saved successfully!")
    print(f"Final dataset: {len(df_women_only)} women-only fencers (1980+)")
    print(f"Removed {len(df_1980_plus) - len(df_women_only)} fencers (men's or mixed-only)")
    
    return df_women_only

if __name__ == "__main__":
    women_only_df = create_1980_plus_women_only() 