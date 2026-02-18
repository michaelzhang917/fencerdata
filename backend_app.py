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
    conn = sqlite3.connect('fencer_data.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def root():
    # Point to our new HTML file
    return send_from_directory('.', 'fencer_explorer.html')

@app.route('/api/fencer-history/<int:fencer_id>', methods=['GET'])
def get_fencer_history(fencer_id):
    """
    Returns all bouts for a specific fencer, plus the fencer's own data
    and opponent's year of birth for age-difference calculations.
    """
    conn = get_db_connection()

    fencer_cursor = conn.execute('SELECT id, name, year FROM fencers WHERE id = ?', (fencer_id,))
    fencer_data = fencer_cursor.fetchone()
    if not fencer_data:
        conn.close()
        return jsonify({"error": "Fencer not found"}), 404
    
    fencer_data = dict(fencer_data)

    bouts_cursor = conn.execute('''
        SELECT 
            b.opponent_name,
            b.opponent_id,
            f.year as opponent_year,
            b.event_name,
            b.event_date,
            b.score,
            b.place
        FROM bouts b
        LEFT JOIN fencers f ON b.opponent_id = f.id
        WHERE b.fencer_id = ?
    ''', (fencer_id,))
    
    bouts = []
    for row in bouts_cursor.fetchall():
        bouts.append({
            'opponent_name': row['opponent_name'],
            'opponent_id': to_int_safe(row['opponent_id']),
            'opponent_year': to_int_safe(row['opponent_year']),
            'event_name': row['event_name'],
            'event_date': row['event_date'],
            'score': row['score'],
            'place': to_int_safe(row['place'])
        })
    conn.close()
    
    return jsonify({
        "fencer": fencer_data,
        "bouts": bouts
    })

@app.route('/api/bout-history/<int:fencer1_id>/<int:fencer2_id>', methods=['GET'])
def get_bout_history(fencer1_id, fencer2_id):
    """
    Endpoint to get the detailed bout history between two specific fencers.
    """
    conn = get_db_connection()
    bouts_cursor = conn.execute('''
        SELECT fencer_id, event_name, event_date, score, place
        FROM bouts
        WHERE (fencer_id = ? AND opponent_id = ?)
           OR (fencer_id = ? AND opponent_id = ?)
        ORDER BY 
            CAST(SUBSTR(event_date, -4) AS INTEGER) DESC,
            CASE SUBSTR(event_date, 1, INSTR(event_date, ' ') - 1)
                WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
                WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
                WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
                WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
            END DESC,
            CAST(REPLACE(SUBSTR(event_date, INSTR(event_date, ' ') + 1), ',', '') AS INTEGER) DESC
    ''', (fencer1_id, fencer2_id, fencer2_id, fencer1_id))
    
    bouts = []
    for row in bouts_cursor.fetchall():
        bouts.append({
            'fencer_id': row['fencer_id'],
            'event_name': row['event_name'],
            'event_date': row['event_date'],
            'score': row['score'],
            'place': to_int_safe(row['place'])
        })
    conn.close()
    
    return jsonify(bouts)

@app.route('/api/search', methods=['GET'])
def search_fencers():
    """Endpoint to search for fencers by name."""
    query = request.args.get('q', '').strip()
    
    if len(query) < 2:
        return jsonify([])

    # Normalize and split the query into keywords, searching for each one.
    # This is more robust than a simple LIKE clause.
    keywords = re.split(r'[\\s,]+', query)
    keywords = [k.lower() for k in keywords if k]

    if not keywords:
        return jsonify([])

    conn = get_db_connection()

    where_clauses = ' AND '.join(['LOWER(name) LIKE ?'] * len(keywords))
    params = ['%' + k + '%' for k in keywords]
    
    sql = f'SELECT id, name, year, history_count FROM fencers WHERE {where_clauses} LIMIT 20'
    
    fencers_cursor = conn.execute(sql, params)
    fencers = [dict(row) for row in fencers_cursor.fetchall()]
    conn.close()
    
    return jsonify(fencers)

@app.route('/api/fencer-tournaments/<int:fencer_id>', methods=['GET'])
def get_fencer_tournaments(fencer_id):
    """Returns the latest tournaments a fencer participated in."""
    conn = get_db_connection()
    
    tournaments_cursor = conn.execute('''
        SELECT DISTINCT event_name, event_type, event_date
        FROM bouts 
        WHERE fencer_id = ? 
        ORDER BY 
            CAST(SUBSTR(event_date, -4) AS INTEGER) DESC,
            CASE SUBSTR(event_date, 1, INSTR(event_date, ' ') - 1)
                WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
                WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
                WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
                WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
            END DESC,
            CAST(REPLACE(SUBSTR(event_date, INSTR(event_date, ' ') + 1), ',', '') AS INTEGER) DESC
        LIMIT 5
    ''', (fencer_id,))
    
    tournaments = []
    for row in tournaments_cursor.fetchall():
        tournaments.append({
            'event_name': row['event_name'],
            'event_type': row['event_type'],
            'event_date': row['event_date']
        })
    
    conn.close()
    return jsonify(tournaments)

@app.route('/api/fencer-tournament-results/<int:fencer_id>/<tournament_name>', methods=['GET'])
def get_fencer_tournament_results(fencer_id, tournament_name):
    event_type = request.args.get('event_type')
    event_date = request.args.get('event_date')
    import urllib.parse
    tournament_name = urllib.parse.unquote(tournament_name)
    conn = get_db_connection()
    sql = '''
        SELECT 
            b.opponent_name,
            b.opponent_id,
            f.year as opponent_year,
            b.event_name,
            b.event_date,
            b.event_type,
            b.score,
            b.place,
            b.bout_type
        FROM bouts b
        LEFT JOIN fencers f ON b.opponent_id = f.id
        WHERE b.fencer_id = ? AND b.event_name = ?
    '''
    params = [fencer_id, tournament_name]
    if event_type:
        sql += ' AND b.event_type = ?'
        params.append(event_type)
    if event_date:
        sql += ' AND b.event_date = ?'
        params.append(event_date)
    sql += '''
        ORDER BY 
            CAST(SUBSTR(b.event_date, -4) AS INTEGER) DESC,
            CASE SUBSTR(b.event_date, 1, INSTR(b.event_date, ' ') - 1)
                WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
                WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
                WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
                WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
            END DESC,
            CAST(REPLACE(SUBSTR(b.event_date, INSTR(b.event_date, ' ') + 1), ',', '') AS INTEGER) DESC
    '''
    bouts_cursor = conn.execute(sql, params)
    bouts = []
    final_place = None
    
    # Sort bouts to find the most significant one for final placement
    bout_rows = bouts_cursor.fetchall()
    
    # Define order of DE rounds for sorting
    de_round_order = {
        "T2": 1, "Final": 1, "Finals": 1,
        "T4": 2, "Semifinal": 2,
        "T8": 3, "Quarterfinal": 3,
        "T16": 4, "T32": 5, "T64": 6, "T128": 7, "T256": 8,
        "DE": 9,
        "Pool": 10
    }

    def get_bout_rank(bout):
        bout_type = bout['bout_type'] or ''
        for key, value in de_round_order.items():
            if key in bout_type:
                return value
        return 99 # unknown last

    sorted_bouts = sorted(bout_rows, key=get_bout_rank)
    
    if sorted_bouts:
        final_place = to_int_safe(sorted_bouts[0]['place'])
        # If the final bout is a loss, the fencer gets the higher placement number (e.g. 2nd)
        score = sorted_bouts[0]['score'] or ''
        if 'D' in score or (':' in score and int(score.split(':')[0]) < int(score.split(':')[1])):
             if final_place and final_place == 1:
                 final_place = 2

    for row in bout_rows:
        bouts.append({
            'opponent_name': row['opponent_name'],
            'opponent_id': to_int_safe(row['opponent_id']),
            'opponent_year': to_int_safe(row['opponent_year']),
            'event_name': row['event_name'],
            'event_date': row['event_date'],
            'event_type': row['event_type'],
            'score': row['score'],
            'place': to_int_safe(row['place']),
            'bout_type': row['bout_type']
        })
        
    conn.close()
    return jsonify({
        "bouts": bouts,
        "final_place": final_place
    })

@app.route('/<path:path>')
def send_static(path):
    return send_from_directory('.', path)

if __name__ == '__main__':
    # Use '0.0.0.0' to make it accessible on your local network
    app.run(host='0.0.0.0', port=5001, debug=True) 