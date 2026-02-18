import pandas as pd
import ast

def show_final_stats():
    """Display comprehensive statistics of the final women-only dataset"""
    
    # Load the final dataset
    csv_path = "WF_fencer_rankings_1980_plus_women_only_final.csv"
    df = pd.read_csv(csv_path)
    
    print("=" * 80)
    print("FINAL WOMEN-ONLY FENCER DATASET STATISTICS")
    print("=" * 80)
    
    print(f"Total fencers: {len(df):,}")
    print(f"Dataset file: {csv_path}")
    
    # Basic info
    print(f"\nColumn names: {df.columns.tolist()}")
    
    # Birth year statistics
    print(f"\n{'='*50}")
    print("BIRTH YEAR STATISTICS")
    print(f"{'='*50}")
    
    # Handle potential non-numeric values
    try:
        year_min = df['year'].min()
        year_max = df['year'].max()
        print(f"Birth year range: {year_min} - {year_max}")
    except (TypeError, ValueError):
        numeric_years = pd.to_numeric(df['year'], errors='coerce')
        year_min = numeric_years.min()
        year_max = numeric_years.max()
        print(f"Birth year range: {year_min} - {year_max}")
        print(f"Note: Some fencers have invalid birth year data")
    
    # Number of fencers by year
    print(f"\nNumber of fencers by year:")
    print("-" * 40)
    try:
        year_counts = df['year'].value_counts().sort_index()
        for year, count in year_counts.items():
            if pd.notna(year):
                print(f"  {year}: {count:,} fencers")
    except (TypeError, ValueError):
        numeric_years = pd.to_numeric(df['year'], errors='coerce')
        year_counts = numeric_years.value_counts().sort_index()
        for year, count in year_counts.items():
            if pd.notna(year):
                print(f"  {year}: {count:,} fencers")
        print(f"  Invalid birth year: {len(df[pd.isna(numeric_years)]):,} fencers")
    
    # Statistics by decade
    print(f"\nFencers by decade:")
    try:
        df['decade'] = (df['year'] // 10) * 10
        decade_counts = df['decade'].value_counts().sort_index()
        for decade, count in decade_counts.items():
            if pd.notna(decade):
                print(f"  {int(decade)}s: {count:,} fencers")
    except (TypeError, ValueError):
        numeric_years = pd.to_numeric(df['year'], errors='coerce')
        df['decade'] = (numeric_years // 10) * 10
        decade_counts = df['decade'].value_counts().sort_index()
        for decade, count in decade_counts.items():
            if pd.notna(decade):
                print(f"  {int(decade)}s: {count:,} fencers")
        print(f"  Invalid birth year: {len(df[pd.isna(numeric_years)]):,} fencers")
    
    # Most common birth years
    print(f"\nMost common birth years:")
    try:
        year_counts = df['year'].value_counts().head(10)
        for year, count in year_counts.items():
            if pd.notna(year):
                print(f"  {year}: {count:,} fencers")
    except (TypeError, ValueError):
        numeric_years = pd.to_numeric(df['year'], errors='coerce')
        year_counts = numeric_years.value_counts().head(10)
        for year, count in year_counts.items():
            if pd.notna(year):
                print(f"  {year}: {count:,} fencers")
    
    # Tournament analysis
    print(f"\n{'='*50}")
    print("TOURNAMENT ANALYSIS")
    print(f"{'='*50}")
    
    # Convert history to analyze tournament types
    df['history'] = df['history'].apply(ast.literal_eval)
    
    # Collect all unique event types
    all_event_types = set()
    womens_events = set()
    mixed_events = set()
    
    for idx, row in df.iterrows():
        history = row['history']
        if history:
            for bout in history:
                event_type = bout.get('event_type', '')
                all_event_types.add(event_type)
                
                if 'women' in event_type.lower() or "women's" in event_type.lower():
                    womens_events.add(event_type)
                elif 'mixed' in event_type.lower() or 'open' in event_type.lower():
                    mixed_events.add(event_type)
    
    print(f"Total unique event types: {len(all_event_types)}")
    print(f"Women's event types: {len(womens_events)}")
    print(f"Mixed/Open event types: {len(mixed_events)}")
    
    print(f"\nWomen's event types:")
    for event in sorted(womens_events):
        print(f"  - {event}")
    
    print(f"\nMixed/Open event types:")
    for event in sorted(mixed_events):
        print(f"  - {event}")
    
    # Sample fencers
    print(f"\n{'='*50}")
    print("SAMPLE FENCERS")
    print(f"{'='*50}")
    
    print(f"Sample of oldest fencers:")
    try:
        oldest_fencers = df.head(10)
        for idx, row in oldest_fencers.iterrows():
            print(f"  {row['year']:>4} | {row['name']}")
    except (TypeError, ValueError):
        numeric_years = pd.to_numeric(df['year'], errors='coerce')
        oldest_indices = numeric_years.nsmallest(10).index
        for idx in oldest_indices:
            row = df.iloc[idx]
            print(f"  {row['year']:>4} | {row['name']}")
    
    print(f"\nSample of youngest fencers:")
    try:
        youngest_fencers = df.tail(10)
        for idx, row in youngest_fencers.iterrows():
            print(f"  {row['year']:>4} | {row['name']}")
    except (TypeError, ValueError):
        numeric_years = pd.to_numeric(df['year'], errors='coerce')
        youngest_indices = numeric_years.nlargest(10).index
        for idx in youngest_indices:
            row = df.iloc[idx]
            print(f"  {row['year']:>4} | {row['name']}")
    
    # Data quality check
    print(f"\n{'='*50}")
    print("DATA QUALITY CHECK")
    print(f"{'='*50}")
    
    # Check for missing data
    missing_name = df['name'].isna().sum()
    missing_url = df['url'].isna().sum()
    missing_year = df['year'].isna().sum()
    missing_history = df['history'].isna().sum()
    
    print(f"Missing names: {missing_name}")
    print(f"Missing URLs: {missing_url}")
    print(f"Missing birth years: {missing_year}")
    print(f"Missing history: {missing_history}")
    
    # Check for empty histories
    empty_histories = 0
    for idx, row in df.iterrows():
        if not row['history']:
            empty_histories += 1
    
    print(f"Empty histories: {empty_histories}")
    
    print(f"\n{'='*80}")
    print("STATISTICS COMPLETE")
    print(f"{'='*80}")

if __name__ == "__main__":
    show_final_stats() 