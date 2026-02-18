import pandas as pd
import re

def extract_last_name(full_name):
    """Extract last name from full name"""
    # Remove extra spaces and normalize
    name = full_name.strip()
    
    # Handle "Last, First" format
    if ',' in name:
        return name.split(',')[0].strip()
    
    # Handle "First Last" format - take the last word
    parts = name.split()
    if len(parts) > 1:
        return parts[-1]
    
    return name

def normalize_name(name):
    """Normalize name for comparison"""
    # Remove extra spaces, convert to lowercase
    name = re.sub(r'\s+', ' ', name.strip()).lower()
    # Remove common punctuation
    name = re.sub(r'[^\w\s]', '', name)
    return name

def sort_and_deduplicate_csv():
    """Sort CSV by birth year and last name, remove duplicates"""
    
    print("Loading CSV file...")
    df = pd.read_csv('WF_fencer_rankings_full.csv')
    
    print(f"Original dataset: {len(df)} fencers")
    
    # Extract last names
    print("Extracting last names...")
    df['last_name'] = df['name'].apply(extract_last_name)
    
    # Create normalized name for duplicate detection
    print("Normalizing names for duplicate detection...")
    df['normalized_name'] = df['name'].apply(normalize_name)
    
    # Check for duplicates before removal
    print("Checking for duplicates...")
    duplicate_mask = df.duplicated(subset=['normalized_name', 'year'], keep='first')
    duplicates = df[duplicate_mask]
    
    print(f"Found {len(duplicates)} duplicate entries:")
    if len(duplicates) > 0:
        print("\nSample duplicates:")
        for idx, row in duplicates.head(10).iterrows():
            print(f"  {row['name']} (b. {row['year']})")
    
    # Remove duplicates
    print("\nRemoving duplicates...")
    df_clean = df.drop_duplicates(subset=['normalized_name', 'year'], keep='first')
    
    print(f"After removing duplicates: {len(df_clean)} fencers")
    
    # Sort by birth year first, then last name
    print("Sorting by birth year and last name...")
    df_sorted = df_clean.sort_values(['year', 'last_name'], ascending=[True, True])
    
    # Clean up temporary columns
    df_sorted = df_sorted.drop(['last_name', 'normalized_name'], axis=1)
    
    # Save the sorted and deduplicated file
    output_file = 'WF_fencer_rankings_sorted.csv'
    print(f"Saving to {output_file}...")
    df_sorted.to_csv(output_file, index=False)
    
    print(f"\nFinal dataset: {len(df_sorted)} fencers")
    print(f"Removed {len(df) - len(df_sorted)} duplicate entries")
    
    # Show sample of sorted data
    print("\nSample of sorted data (first 20 entries):")
    print("=" * 80)
    for idx, row in df_sorted.head(20).iterrows():
        last_name = extract_last_name(row['name'])
        print(f"{row['year']:>4} | {last_name:<20} | {row['name']}")
    
    print("\nSample of sorted data (last 20 entries):")
    print("=" * 80)
    for idx, row in df_sorted.tail(20).iterrows():
        last_name = extract_last_name(row['name'])
        print(f"{row['year']:>4} | {last_name:<20} | {row['name']}")
    
    # Statistics
    print(f"\nStatistics:")
    print(f"- Birth year range: {df_sorted['year'].min()} - {df_sorted['year'].max()}")
    print(f"- Most common birth years:")
    year_counts = df_sorted['year'].value_counts().head(10)
    for year, count in year_counts.items():
        print(f"  {year}: {count} fencers")
    
    return df_sorted

if __name__ == "__main__":
    sorted_df = sort_and_deduplicate_csv() 