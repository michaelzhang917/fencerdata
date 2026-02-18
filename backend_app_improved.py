from flask import Flask, jsonify, request, send_from_directory
import sqlite3
import re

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
    conn = sqlite3.connect("fencer_data_comprehensive.db")
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def root():
    return send_from_directory(".", "fencer_explorer_improved.html")

@app.route("/api/search", methods=["GET"])
def search_fencers():
    """Endpoint to search for fencers by name."""
    query = request.args.get("q", "").strip()
    
    if len(query) < 2:
        return jsonify([])

    keywords = re.split(r"[\\s,]+", query)
    keywords = [k.lower() for k in keywords if k]

    if not keywords:
        return jsonify([])

    conn = get_db_connection()
    where_clauses = " AND ".join(["LOWER(name) LIKE ?"] * len(keywords))
    params = ["%" + k + "%" for k in keywords]
    
    sql = f"SELECT id, name, birth_year, rating_history FROM fencers WHERE {where_clauses} LIMIT 20"
    
    fencers_cursor = conn.execute(sql, params)
    fencers = []
    for row in fencers_cursor.fetchall():
        # Extract current rating from rating_history if available
        rating = None
        if row["rating_history"]:
            try:
                import json
                rating_data = json.loads(row["rating_history"])
                if rating_data and len(rating_data) > 0:
                    rating = rating_data[-1].get("rating")  # Get most recent rating
            except:
                pass
        
        fencers.append({
            "id": row["id"],
            "name": row["name"],
            "birth_year": row["birth_year"],
            "rating": rating
        })
    
    conn.close()
    return jsonify(fencers)

@app.route("/api/fencer-event-placements/<int:fencer_id>", methods=["GET"])
def get_fencer_event_placements(fencer_id):
    """Returns all event placements for a specific fencer."""
    conn = get_db_connection()
    
    placements_cursor = conn.execute("""
        SELECT 
            e.event_name,
            e.event_date,
            e.event_type,
            ep.placement,
            ep.rank,
            ep.seed
        FROM fencer_event_placements ep
        JOIN events e ON ep.event_id = e.id
        WHERE ep.fencer_id = ?
        ORDER BY 
            CAST(SUBSTR(e.event_date, -4) AS INTEGER) DESC,
            CASE SUBSTR(e.event_date, 1, INSTR(e.event_date, " ") - 1)
                WHEN "January" THEN 1 WHEN "February" THEN 2 WHEN "March" THEN 3
                WHEN "April" THEN 4 WHEN "May" THEN 5 WHEN "June" THEN 6
                WHEN "July" THEN 7 WHEN "August" THEN 8 WHEN "September" THEN 9
                WHEN "October" THEN 10 WHEN "November" THEN 11 WHEN "December" THEN 12
            END DESC,
            CAST(REPLACE(SUBSTR(e.event_date, INSTR(e.event_date, " ") + 1), ",", "") AS INTEGER) DESC
        LIMIT 50
    """, (fencer_id,))
    
    placements = []
    for row in placements_cursor.fetchall():
        # Extract placement number from "X of Y" format
        placement_num = None
        if row["placement"]:
            try:
                placement_num = int(row["placement"].split(" of ")[0])
            except:
                pass
        
        placements.append({
            "event_name": row["event_name"],
            "event_date": row["event_date"],
            "event_type": row["event_type"],
            "final_placement": placement_num,
            "rank": to_int_safe(row["rank"]),
            "seed": to_int_safe(row["seed"]),
            "rating": None,  # Rating not stored in placements table
            "club": None     # Club not stored in placements table
        })
    
    conn.close()
    return jsonify(placements)

@app.route("/api/fencer-tournaments/<int:fencer_id>", methods=["GET"])
def get_fencer_tournaments(fencer_id):
    """Returns the latest tournaments a fencer participated in."""
    conn = get_db_connection()
    
    tournaments_cursor = conn.execute("""
        SELECT DISTINCT e.event_name, e.event_type, e.event_date, ep.placement
        FROM bouts b
        JOIN events e ON b.event_id = e.id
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
                ELSE 0
            END DESC,
            CAST(SUBSTR(e.event_date, INSTR(e.event_date, ' ') + 1, INSTR(e.event_date, ',') - INSTR(e.event_date, ' ') - 1) AS INTEGER) DESC
        LIMIT 5
    """, (fencer_id,))
    
    tournaments = []
    for row in tournaments_cursor.fetchall():
        # Extract placement number from "X of Y" format
        placement_num = None
        if row["placement"]:
            try:
                placement_num = int(row["placement"].split(" of ")[0])
            except:
                pass
        
        tournaments.append({
            "event_name": row["event_name"],
            "event_type": row["event_type"],
            "event_date": row["event_date"],
            "final_placement": placement_num
        })
    
    conn.close()
    return jsonify(tournaments)

@app.route("/api/fencer-history/<int:fencer_id>", methods=["GET"])
def get_fencer_history(fencer_id):
    """Returns all bouts for a specific fencer."""
    conn = get_db_connection()

    fencer_cursor = conn.execute("""
        SELECT f.id, f.name, f.birth_year, f.rating_history
        FROM fencers f WHERE f.id = ?
    """, (fencer_id,))
    fencer_data = fencer_cursor.fetchone()
    if not fencer_data:
        conn.close()
        return jsonify({"error": "Fencer not found"}), 404
    
    # Extract current rating from rating_history
    current_rating = None
    if fencer_data["rating_history"]:
        try:
            import json
            rating_data = json.loads(fencer_data["rating_history"])
            if rating_data and len(rating_data) > 0:
                current_rating = rating_data[-1].get("rating")
        except:
            pass
    
    fencer_data = {
        "id": fencer_data["id"],
        "name": fencer_data["name"],
        "birth_year": fencer_data["birth_year"],
        "rating": current_rating
    }

    bouts_cursor = conn.execute("""
        SELECT 
            b.opponent_id,
            b.opponent_seed,
            b.opponent_rank,
            b.opponent_place,
            b.opponent_strength,
            e.event_name,
            e.event_date,
            e.event_type,
            b.score,
            ep.placement,
            b.bout_type
        FROM bouts b
        JOIN events e ON b.event_id = e.id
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
                ELSE 0
            END DESC,
            CAST(SUBSTR(e.event_date, INSTR(e.event_date, ' ') + 1, INSTR(e.event_date, ',') - INSTR(e.event_date, ' ') - 1) AS INTEGER) DESC
    """, (fencer_id,))
    
    bouts = []
    for row in bouts_cursor.fetchall():
        # Extract placement number from "X of Y" format
        placement_num = None
        if row["placement"]:
            try:
                placement_num = int(row["placement"].split(" of ")[0])
            except:
                pass
        
        # Create opponent display name from available information
        opponent_display = "Unknown Opponent"
        if row["opponent_seed"]:
            opponent_display = f"Seed {row['opponent_seed']}"
        if row["opponent_place"]:
            opponent_display = f"Place {row['opponent_place']}"
        if row["opponent_seed"] and row["opponent_place"]:
            opponent_display = f"Seed {row['opponent_seed']}, Place {row['opponent_place']}"
        
        bouts.append({
            "opponent_name": opponent_display,
            "opponent_id": row["opponent_id"],
            "opponent_year": None,  # Not available in bouts table
            "opponent_rating": None,  # Not available in bouts table
            "event_name": row["event_name"],
            "event_date": row["event_date"],
            "event_type": row["event_type"],
            "score": row["score"],
            "final_placement": placement_num,
            "bout_type": row["bout_type"],
            "place": to_int_safe(row["opponent_place"]),
            "seed": to_int_safe(row["opponent_seed"]),
            "rank": to_int_safe(row["opponent_rank"])
        })
    
    conn.close()
    return jsonify({
        "fencer": fencer_data,
        "bouts": bouts
    })

@app.route("/api/bout-history/<int:fencer1_id>/<int:fencer2_id>", methods=["GET"])
def get_bout_history(fencer1_id, fencer2_id):
    """Returns the bout history between two fencers."""
    conn = get_db_connection()
    
    # Get fencer names
    fencer1_cursor = conn.execute("SELECT name FROM fencers WHERE id = ?", (fencer1_id,))
    fencer1_name = fencer1_cursor.fetchone()
    if not fencer1_name:
        conn.close()
        return jsonify({"error": "Fencer 1 not found"}), 404
    
    fencer2_cursor = conn.execute("SELECT name FROM fencers WHERE id = ?", (fencer2_id,))
    fencer2_name = fencer2_cursor.fetchone()
    if not fencer2_name:
        conn.close()
        return jsonify({"error": "Fencer 2 not found"}), 404
    
    # Get bouts where fencer1 faced fencer2
    bouts_cursor = conn.execute("""
        SELECT 
            e.event_name,
            e.event_date,
            e.event_type,
            b.score,
            b.bout_type,
            ep.placement as fencer1_placement
        FROM bouts b
        JOIN events e ON b.event_id = e.id
        LEFT JOIN fencer_event_placements ep ON b.fencer_id = ep.fencer_id AND b.event_id = ep.event_id
        WHERE b.fencer_id = ? AND b.opponent_id = ?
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
                ELSE 0
            END DESC,
            CAST(SUBSTR(e.event_date, INSTR(e.event_date, ' ') + 1, INSTR(e.event_date, ',') - INSTR(e.event_date, ' ') - 1) AS INTEGER) DESC
    """, (fencer1_id, fencer2_id))
    
    bouts = []
    for row in bouts_cursor.fetchall():
        # Extract placement number from "X of Y" format
        placement_num = None
        if row["fencer1_placement"]:
            try:
                placement_num = int(row["fencer1_placement"].split(" of ")[0])
            except:
                pass
        
        bouts.append({
            "event_name": row["event_name"],
            "event_date": row["event_date"],
            "event_type": row["event_type"],
            "score": row["score"],
            "bout_type": row["bout_type"],
            "fencer1_placement": placement_num
        })
    
    conn.close()
    return jsonify({
        "fencer1_name": fencer1_name["name"],
        "fencer2_name": fencer2_name["name"],
        "bouts": bouts
    })

@app.route("/api/fencer-tournament-results/<int:fencer_id>/<tournament_name>", methods=["GET"])
def get_fencer_tournament_results(fencer_id, tournament_name):
    """Returns detailed results for a specific fencer in a specific tournament."""
    conn = get_db_connection()
    
    # Get tournament events
    events_cursor = conn.execute("""
        SELECT id, event_name, event_type, event_date
        FROM events 
        WHERE event_name LIKE ?
        ORDER BY event_date DESC
    """, (f"%{tournament_name}%",))
    
    events = []
    for row in events_cursor.fetchall():
        events.append({
            "id": row["id"],
            "event_name": row["event_name"],
            "event_type": row["event_type"],
            "event_date": row["event_date"]
        })
    
    # Get fencer's results in these events
    results = []
    for event in events:
        # Get placement
        placement_cursor = conn.execute("""
            SELECT placement, seed, rank
            FROM fencer_event_placements
            WHERE fencer_id = ? AND event_id = ?
        """, (fencer_id, event["id"]))
        placement_row = placement_cursor.fetchone()
        
        # Get all bouts
        bouts_cursor = conn.execute("""
            SELECT 
                b.bout_type,
                b.score,
                f.name as opponent_name,
                b.opponent_seed,
                b.opponent_rank,
                b.opponent_place
            FROM bouts b
            LEFT JOIN fencers f ON b.opponent_id = f.id
            WHERE b.fencer_id = ? AND b.event_id = ?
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
                END
        """, (fencer_id, event["id"]))
        
        bouts = []
        for bout_row in bouts_cursor.fetchall():
            bouts.append({
                "bout_type": bout_row["bout_type"],
                "score": bout_row["score"],
                "opponent_name": bout_row["opponent_name"],
                "opponent_seed": to_int_safe(bout_row["opponent_seed"]),
                "opponent_rank": to_int_safe(bout_row["opponent_rank"]),
                "opponent_place": to_int_safe(bout_row["opponent_place"])
            })
        
        # Extract placement number from "X of Y" format
        placement_num = None
        if placement_row and placement_row["placement"]:
            try:
                placement_num = int(placement_row["placement"].split(" of ")[0])
            except:
                pass
        
        results.append({
            "event": event,
            "placement": placement_num,
            "seed": to_int_safe(placement_row["seed"] if placement_row else None),
            "rank": to_int_safe(placement_row["rank"] if placement_row else None),
            "bouts": bouts
        })
    
    conn.close()
    return jsonify(results)

@app.route("/<path:path>")
def send_static(path):
    return send_from_directory(".", path)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
 