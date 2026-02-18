from flask import Flask, jsonify, request, send_from_directory
import sqlite3
import re
import json

app = Flask(__name__)

def to_int_safe(val):
    """Safely convert a value to an integer, returning None if conversion fails."""
    if val is None:
        return None
    try:
        return int(val)
    except (ValueError, TypeError):
        return None

def get_db_connection():
    """Create a database connection"""
    conn = sqlite3.connect("fencer_data_comprehensive_new.db")
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def root():
    return send_from_directory(".", "fencer_explorer_improved.html")

@app.route("/api/search", methods=["GET"])
def search_fencers():
    """Endpoint to search for fencers by name"""
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify([])
    
    conn = get_db_connection()
    
    # Search for fencers whose name contains the query (case-insensitive)
    cursor = conn.execute("""
        SELECT id, name, birth_year, tracker_id, rating_history, club, nationality
        FROM fencers 
        WHERE LOWER(name) LIKE LOWER(?) 
        ORDER BY name
        LIMIT 50
    """, (f"%{query}%",))
    
    fencers = []
    for row in cursor.fetchall():
        # Extract current rating from rating history
        rating = "U"
        try:
            rating_history = json.loads(row['rating_history']) if row['rating_history'] else []
            if rating_history:
                # Get the most recent rating
                latest_rating = rating_history[-1]
                if isinstance(latest_rating, dict) and 'rating' in latest_rating:
                    rating = latest_rating['rating']
                elif isinstance(latest_rating, str):
                    rating = latest_rating
        except:
            pass
        
        fencers.append({
            "id": row['id'],
            "name": row['name'],
            "birth_year": row['birth_year'],
            "rating": rating,
            "club": row['club'],
            "nationality": row['nationality']
        })
    
    conn.close()
    return jsonify(fencers)

@app.route("/api/fencer-history/<int:fencer_id>")
def get_fencer_history(fencer_id):
    """Get detailed bout history for a fencer"""
    conn = get_db_connection()
    
    # Get fencer info
    fencer_cursor = conn.execute("""
        SELECT name, birth_year, tracker_id, rating_history, club, nationality
        FROM fencers WHERE id = ?
    """, (fencer_id,))
    fencer_row = fencer_cursor.fetchone()
    
    if not fencer_row:
        conn.close()
        return jsonify({"error": "Fencer not found"}), 404
    
    # Extract current rating
    rating = "U"
    try:
        rating_history = json.loads(fencer_row['rating_history']) if fencer_row['rating_history'] else []
        if rating_history:
            latest_rating = rating_history[-1]
            if isinstance(latest_rating, dict) and 'rating' in latest_rating:
                rating = latest_rating['rating']
            elif isinstance(latest_rating, str):
                rating = latest_rating
    except:
        pass
    
    fencer_info = {
        "id": fencer_id,
        "name": fencer_row['name'],
        "birth_year": fencer_row['birth_year'],
        "rating": rating,
        "club": fencer_row['club'],
        "nationality": fencer_row['nationality']
    }
    
    # Get bouts with opponent information
    bouts_cursor = conn.execute("""
        SELECT 
            b.opponent_id,
            b.opponent_name,
            b.opponent_seed,
            b.opponent_rank,
            b.opponent_place,
            b.opponent_strength,
            e.event_name,
            e.event_date,
            e.event_type,
            b.score,
            ep.placement,
            b.bout_type,
            f2.name as opponent_db_name,
            f2.birth_year as opponent_birth_year,
            f2.rating_history as opponent_rating_history
        FROM bouts b
        JOIN events e ON b.event_id = e.id
        LEFT JOIN fencer_event_placements ep ON b.fencer_id = ep.fencer_id AND b.event_id = ep.event_id
        LEFT JOIN fencers f2 ON b.opponent_id = f2.id
        WHERE b.fencer_id = ?
        ORDER BY 
            CAST(SUBSTR(e.event_date, INSTR(e.event_date, ',') + 2) AS INTEGER) DESC,
            CASE 
                WHEN e.event_date LIKE 'January%' THEN 1
                WHEN e.event_date LIKE 'February%' THEN 2
                WHEN e.event_date LIKE 'March%' THEN 3
                WHEN e.event_date LIKE 'April%' THEN 4
                WHEN e.event_date LIKE 'May%' THEN 5
                WHEN e.event_date LIKE 'June%' THEN 6
                WHEN e.event_date LIKE 'July%' THEN 7
                WHEN e.event_date LIKE 'August%' THEN 8
                WHEN e.event_date LIKE 'September%' THEN 9
                WHEN e.event_date LIKE 'October%' THEN 10
                WHEN e.event_date LIKE 'November%' THEN 11
                WHEN e.event_date LIKE 'December%' THEN 12
                ELSE 13
            END DESC,
            e.event_date DESC
        LIMIT 1000
    """, (fencer_id,))
    
    bouts = []
    for row in bouts_cursor.fetchall():
        # Use opponent name from bout data if available, otherwise from linked fencer
        opponent_name = row['opponent_name'] or row['opponent_db_name'] or "Unknown Opponent"
        
        # Extract opponent rating
        opponent_rating = "U"
        try:
            if row['opponent_rating_history']:
                rating_history = json.loads(row['opponent_rating_history'])
                if rating_history:
                    latest_rating = rating_history[-1]
                    if isinstance(latest_rating, dict) and 'rating' in latest_rating:
                        opponent_rating = latest_rating['rating']
                    elif isinstance(latest_rating, str):
                        opponent_rating = latest_rating
        except:
            pass
        
        bout_info = {
            "event_name": row['event_name'],
            "event_date": row['event_date'],
            "event_type": row['event_type'],
            "opponent_name": opponent_name,
            "opponent_id": row['opponent_id'],
            "opponent_birth_year": row['opponent_birth_year'],
            "opponent_rating": opponent_rating,
            "score": row['score'],
            "bout_type": row['bout_type'],
            "placement": row['placement'],
            "seed": row['opponent_seed'],
            "place": row['opponent_place'],
            "rank": row['opponent_rank']
        }
        bouts.append(bout_info)
    
    conn.close()
    
    return jsonify({
        "fencer": fencer_info,
        "bouts": bouts
    })

@app.route("/api/fencer-tournaments/<int:fencer_id>")
def get_fencer_tournaments(fencer_id):
    """Get tournaments for a fencer"""
    conn = get_db_connection()
    
    cursor = conn.execute("""
        SELECT DISTINCT
            e.event_name,
            e.event_date,
            e.event_type,
            ep.placement,
            ep.seed,
            ep.rating
        FROM events e
        JOIN bouts b ON e.id = b.event_id
        LEFT JOIN fencer_event_placements ep ON b.fencer_id = ep.fencer_id AND b.event_id = ep.event_id
        WHERE b.fencer_id = ?
        ORDER BY 
            CAST(SUBSTR(e.event_date, INSTR(e.event_date, ',') + 2) AS INTEGER) DESC,
            CASE 
                WHEN e.event_date LIKE 'January%' THEN 1
                WHEN e.event_date LIKE 'February%' THEN 2
                WHEN e.event_date LIKE 'March%' THEN 3
                WHEN e.event_date LIKE 'April%' THEN 4
                WHEN e.event_date LIKE 'May%' THEN 5
                WHEN e.event_date LIKE 'June%' THEN 6
                WHEN e.event_date LIKE 'July%' THEN 7
                WHEN e.event_date LIKE 'August%' THEN 8
                WHEN e.event_date LIKE 'September%' THEN 9
                WHEN e.event_date LIKE 'October%' THEN 10
                WHEN e.event_date LIKE 'November%' THEN 11
                WHEN e.event_date LIKE 'December%' THEN 12
                ELSE 13
            END DESC,
            e.event_date DESC
    """, (fencer_id,))
    
    tournaments = []
    for row in cursor.fetchall():
        # Parse placement
        placement_num = None
        if row['placement']:
            match = re.search(r'(\d+)', row['placement'])
            if match:
                placement_num = int(match.group(1))
        
        tournament_info = {
            "event_name": row['event_name'],
            "event_date": row['event_date'],
            "event_type": row['event_type'],
            "placement": row['placement'],
            "placement_num": placement_num,
            "seed": row['seed'],
            "rating": row['rating']
        }
        tournaments.append(tournament_info)
    
    conn.close()
    return jsonify(tournaments)

@app.route("/api/fencer-tournament-results/<int:fencer_id>/<tournament_name>")
def get_fencer_tournament_results(fencer_id, tournament_name):
    """Get detailed results for a specific tournament"""
    conn = get_db_connection()
    
    # URL decode the tournament name
    import urllib.parse
    tournament_name = urllib.parse.unquote(tournament_name)
    
    cursor = conn.execute("""
        SELECT 
            b.opponent_id,
            b.opponent_name,
            b.opponent_seed,
            b.opponent_rank,
            b.opponent_place,
            b.opponent_strength,
            b.score,
            b.bout_type,
            ep.placement,
            f2.name as opponent_db_name,
            f2.birth_year as opponent_birth_year,
            f2.rating_history as opponent_rating_history
        FROM bouts b
        JOIN events e ON b.event_id = e.id
        LEFT JOIN fencer_event_placements ep ON b.fencer_id = ep.fencer_id AND b.event_id = ep.event_id
        LEFT JOIN fencers f2 ON b.opponent_id = f2.id
        WHERE b.fencer_id = ? AND e.event_name = ?
        ORDER BY 
            CASE b.bout_type
                WHEN 'Pool' THEN 1
                WHEN 'T256' THEN 2
                WHEN 'T128' THEN 3
                WHEN 'T64' THEN 4
                WHEN 'T32' THEN 5
                WHEN 'T16' THEN 6
                WHEN 'T8' THEN 7
                WHEN 'T4' THEN 8
                WHEN 'T2' THEN 9
                ELSE 10
            END,
            CAST(b.opponent_seed AS INTEGER)
    """, (fencer_id, tournament_name))
    
    bouts = []
    for row in cursor.fetchall():
        # Use opponent name from bout data if available, otherwise from linked fencer
        opponent_name = row['opponent_name'] or row['opponent_db_name'] or "Unknown Opponent"
        
        # Extract opponent rating
        opponent_rating = "U"
        try:
            if row['opponent_rating_history']:
                rating_history = json.loads(row['opponent_rating_history'])
                if rating_history:
                    latest_rating = rating_history[-1]
                    if isinstance(latest_rating, dict) and 'rating' in latest_rating:
                        opponent_rating = latest_rating['rating']
                    elif isinstance(latest_rating, str):
                        opponent_rating = latest_rating
        except:
            pass
        
        bout_info = {
            "opponent_name": opponent_name,
            "opponent_id": row['opponent_id'],
            "opponent_birth_year": row['opponent_birth_year'],
            "opponent_rating": opponent_rating,
            "score": row['score'],
            "bout_type": row['bout_type'],
            "seed": row['opponent_seed'],
            "place": row['opponent_place'],
            "rank": row['opponent_rank'],
            "placement": row['placement']
        }
        bouts.append(bout_info)
    
    conn.close()
    return jsonify(bouts)

if __name__ == "__main__":
    print("🚀 Starting backend server with new database...")
    print("📁 Using database: fencer_data_comprehensive_new.db")
    app.run(host="0.0.0.0", port=5000, debug=True) 