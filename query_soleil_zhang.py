import sqlite3
import pandas as pd

def query_soleil_zhang_placement():
    """Query the database for Soleil Zhang's event placement in March NAC Cadet event"""
    
    # Connect to the database
    conn = sqlite3.connect('fencer_data.db')
    
    print("Querying database for Soleil Zhang's events...")
    print("=" * 80)
    
    try:
        # First, let's find all events for Soleil Zhang
        all_events_query = """
        SELECT DISTINCT 
            f.name as fencer_name,
            b.event_name,
            b.event_date,
            b.event_type,
            b.place,
            b.rank,
            b.seed,
            b.rating,
            b.club
        FROM fencers f
        JOIN bouts b ON f.id = b.fencer_id
        WHERE f.name LIKE '%Zhang%' 
        AND f.name LIKE '%Soleil%'
        ORDER BY b.event_date DESC
        """
        
        df_all_events = pd.read_sql_query(all_events_query, conn)
        
        if df_all_events.empty:
            print("No fencer found with name containing 'Soleil' and 'Zhang'.")
            return
        
        print(f"Found {len(df_all_events)} unique events for Soleil Zhang:")
        print(df_all_events.to_string(index=False))
        
        # Now search specifically for March events
        print("\n" + "=" * 80)
        print("SEARCHING FOR MARCH EVENTS:")
        print("=" * 80)
        
        march_query = """
        SELECT DISTINCT 
            f.name as fencer_name,
            b.event_name,
            b.event_date,
            b.event_type,
            b.place,
            b.rank,
            b.seed,
            b.rating,
            b.club
        FROM fencers f
        JOIN bouts b ON f.id = b.fencer_id
        WHERE f.name LIKE '%Zhang%' 
        AND f.name LIKE '%Soleil%'
        AND (b.event_date LIKE '%March%' 
             OR b.event_date LIKE '%Mar%'
             OR b.event_date LIKE '%3/%'
             OR b.event_date LIKE '%03/%')
        ORDER BY b.event_date DESC
        """
        
        df_march = pd.read_sql_query(march_query, conn)
        
        if df_march.empty:
            print("No March events found for Soleil Zhang.")
            
            # Let's also check for NAC events specifically
            print("\n" + "=" * 80)
            print("SEARCHING FOR NAC EVENTS:")
            print("=" * 80)
            
            nac_query = """
            SELECT DISTINCT 
                f.name as fencer_name,
                b.event_name,
                b.event_date,
                b.event_type,
                b.place,
                b.rank,
                b.seed,
                b.rating,
                b.club
            FROM fencers f
            JOIN bouts b ON f.id = b.fencer_id
            WHERE f.name LIKE '%Zhang%' 
            AND f.name LIKE '%Soleil%'
            AND b.event_name LIKE '%NAC%'
            ORDER BY b.event_date DESC
            """
            
            df_nac = pd.read_sql_query(nac_query, conn)
            
            if df_nac.empty:
                print("No NAC events found for Soleil Zhang.")
            else:
                print(f"Found {len(df_nac)} NAC events for Soleil Zhang:")
                print(df_nac.to_string(index=False))
        else:
            print(f"Found {len(df_march)} March events for Soleil Zhang:")
            print(df_march.to_string(index=False))
            
            # Show placement information specifically
            print("\n" + "=" * 80)
            print("MARCH EVENT PLACEMENT SUMMARY:")
            print("=" * 80)
            
            for _, row in df_march.iterrows():
                print(f"Event: {row['event_name']}")
                print(f"Date: {row['event_date']}")
                print(f"Place: {row['place']}")
                print(f"Rank: {row['rank']}")
                print(f"Seed: {row['seed']}")
                print(f"Rating: {row['rating']}")
                print(f"Club: {row['club']}")
                print("-" * 40)
        
        # Let's also check what date formats are used in the database
        print("\n" + "=" * 80)
        print("CHECKING DATE FORMATS IN DATABASE:")
        print("=" * 80)
        
        date_format_query = """
        SELECT DISTINCT event_date, COUNT(*) as count
        FROM bouts b
        JOIN fencers f ON b.fencer_id = f.id
        WHERE f.name LIKE '%Zhang%' 
        AND f.name LIKE '%Soleil%'
        GROUP BY event_date
        ORDER BY event_date DESC
        LIMIT 10
        """
        
        df_dates = pd.read_sql_query(date_format_query, conn)
        print("Date formats found for Soleil Zhang:")
        print(df_dates.to_string(index=False))
    
    except Exception as e:
        print(f"Error querying database: {e}")
    
    finally:
        conn.close()

if __name__ == "__main__":
    query_soleil_zhang_placement() 