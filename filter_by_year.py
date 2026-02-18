import pandas as pd

def filter_fencers_by_year(input_file='WF_fencer_rankings_sorted.csv', min_year=1980):
    """Filter fencers to only include those born in or after the specified year"""
    
    print(f"Loading CSV file: {input_file}")
    df = pd.read_csv(input_file)
    
    print(f"Original dataset: {len(df)} fencers")
    print(f"Birth year range: {df['year'].min()} - {df['year'].max()}")
    
    # Show distribution before filtering
    print("\nFencers by decade before filtering:")
    df['decade'] = (df['year'] // 10) * 10
    decade_counts = df['decade'].value_counts().sort_index()
    for decade, count in decade_counts.items():
        if pd.notna(decade):
            print(f"  {int(decade)}s: {count} fencers")
    
    # Filter fencers born in or after 1980
    print(f"\nFiltering to keep only fencers born in or after {min_year}...")
    df_filtered = df[df['year'] >= min_year].copy()
    
    print(f"After filtering: {len(df_filtered)} fencers")
    print(f"Removed {len(df) - len(df_filtered)} fencers born before {min_year}")
    
    if len(df_filtered) > 0:
        print(f"New birth year range: {df_filtered['year'].min()} - {df_filtered['year'].max()}")
        
        # Show distribution after filtering
        print("\nFencers by decade after filtering:")
        df_filtered['decade'] = (df_filtered['year'] // 10) * 10
        decade_counts_filtered = df_filtered['decade'].value_counts().sort_index()
        for decade, count in decade_counts_filtered.items():
            if pd.notna(decade):
                print(f"  {int(decade)}s: {count} fencers")
        
        # Show sample of oldest and youngest fencers
        print(f"\nSample of oldest fencers (born {min_year}-{min_year+9}):")
        print("=" * 60)
        oldest_fencers = df_filtered[df_filtered['year'] < min_year + 10].head(10)
        for idx, row in oldest_fencers.iterrows():
            print(f"{row['year']:>4} | {row['name']}")
        
        print(f"\nSample of youngest fencers:")
        print("=" * 60)
        youngest_fencers = df_filtered.tail(10)
        for idx, row in youngest_fencers.iterrows():
            print(f"{row['year']:>4} | {row['name']}")
        
        # Save the filtered file
        output_file = f'WF_fencer_rankings_{min_year}_plus.csv'
        print(f"\nSaving filtered dataset to: {output_file}")
        df_filtered = df_filtered.drop('decade', axis=1)  # Remove temporary column
        df_filtered.to_csv(output_file, index=False)
        
        print(f"Filtered dataset saved successfully!")
        
        return df_filtered
    else:
        print("No fencers remain after filtering!")
        return None

if __name__ == "__main__":
    filtered_df = filter_fencers_by_year(min_year=1980) 