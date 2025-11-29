from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3
import os
import threading
import time
import datetime
import random

app = Flask(__name__)
app.secret_key = 'supersecretkey' 

# Path to the database in the parent directory
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'users.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_history_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS game_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id TEXT,
            outcome TEXT,
            color TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS user_bets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            period_id TEXT,
            bet_choice TEXT,
            bet_amount INTEGER,
            win_amount INTEGER,
            is_win BOOLEAN,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS game_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            round_duration INTEGER DEFAULT 30,
            red_probability REAL DEFAULT 45.0,
            green_probability REAL DEFAULT 45.0,
            violet_probability REAL DEFAULT 10.0,
            red_multiplier REAL DEFAULT 2.0,
            green_multiplier REAL DEFAULT 2.0,
            violet_multiplier REAL DEFAULT 4.5,
            min_bet INTEGER DEFAULT 10,
            max_bet INTEGER DEFAULT 10000,
            game_active BOOLEAN DEFAULT 1
        )
    ''')
    
    # Insert default settings if not exists
    conn.execute('''
        INSERT OR IGNORE INTO game_settings (id) VALUES (1)
    ''')
    
    conn.commit()
    conn.close()

# Initialize DB
init_history_db()

# Settings Helper Functions
def get_settings():
    """Get current game settings from database"""
    conn = get_db_connection()
    settings = conn.execute('SELECT * FROM game_settings WHERE id = 1').fetchone()
    conn.close()
    return settings

def update_settings(data):
    """Update game settings in database"""
    conn = get_db_connection()
    conn.execute('''
        UPDATE game_settings SET
            round_duration = ?,
            red_probability = ?,
            green_probability = ?,
            violet_probability = ?,
            red_multiplier = ?,
            green_multiplier = ?,
            violet_multiplier = ?,
            min_bet = ?,
            max_bet = ?,
            game_active = ?
        WHERE id = 1
    ''', (
        data['round_duration'],
        data['red_probability'],
        data['green_probability'],
        data['violet_probability'],
        data['red_multiplier'],
        data['green_multiplier'],
        data['violet_multiplier'],
        data['min_bet'],
        data['max_bet'],
        data['game_active']
    ))
    conn.commit()
    conn.close()


# Game Logic
class GameState:
    def __init__(self):
        settings = get_settings()
        self.round_duration = settings['round_duration'] if settings else 30
        self.start_time = time.time()
        self.period_id = self.generate_period_id()
        self.next_color = self.pre_generate_color()  # Pre-generate next color
        self.lock = threading.Lock()
    
    def reload_settings(self):
        """Reload settings from database"""
        settings = get_settings()
        if settings:
            self.round_duration = settings['round_duration']

    def generate_period_id(self):
        now = datetime.datetime.now()
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        seconds_since_midnight = (now - start_of_day).total_seconds()
        period_index = int(seconds_since_midnight // 30) + 1
        return f"{now.strftime('%Y%m%d')}{period_index:04d}"
    
    def pre_generate_color(self):
        """Pre-generate the next color outcome"""
        settings = get_settings()
        
        if settings:
            red_prob = settings['red_probability']
            green_prob = settings['green_probability']
            violet_prob = settings['violet_probability']
        else:
            # Fallback to defaults
            red_prob = 45.0
            green_prob = 45.0
            violet_prob = 10.0
        
        # Generate random number between 0 and 100
        roll = random.uniform(0, 100)
        
        # Determine outcome based on probabilities
        if roll < red_prob:
            return "RED"
        elif roll < (red_prob + green_prob):
            return "GREEN"
        else:
            return "VIOLET"

    def get_state(self):
        with self.lock:
            elapsed = time.time() - self.start_time
            time_left = max(0, self.round_duration - elapsed)
            return {
                "time_left": time_left,
                "period_id": self.period_id,
                "next_color": self.next_color
            }

    def check_round(self):
        with self.lock:
            if time.time() - self.start_time >= self.round_duration:
                # Round over, use the pre-generated color
                self.generate_result(self.next_color)
                # Start new round
                self.start_time = time.time()
                self.period_id = self.generate_period_id()
                # Pre-generate the next color for the new round
                self.next_color = self.pre_generate_color()

    def generate_result(self, color):
        # Use the pre-generated color
        if color == "RED":
            outcome = "Red"
        elif color == "GREEN":
            outcome = "Green"
        else:
            outcome = "Violet"
        
        # Save to DB
        try:
            conn = get_db_connection()
            conn.execute('INSERT INTO game_history (period_id, outcome, color) VALUES (?, ?, ?)',
                         (self.period_id, outcome, color))
            conn.commit()
            conn.close()
            print(f"Round {self.period_id} ended. Result: {outcome}")
        except Exception as e:
            print(f"Error saving history: {e}")

game_state = GameState()

def game_loop():
    while True:
        game_state.check_round()
        time.sleep(1)

# Start game loop in background (only in the reloader process)
if os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
    threading.Thread(target=game_loop, daemon=True).start()

@app.route('/')
def index():
    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users').fetchall()
    conn.close()
    return render_template('index.html', users=users)

@app.route('/trading')
@app.route('/trading/<username>')
def trading(username='demo_user'):
    return render_template('trading.html', username=username)

@app.route('/api/state')
def get_game_state():
    return jsonify(game_state.get_state())

@app.route('/api/history')
def get_history():
    conn = get_db_connection()
    # Get history for last 2 days
    query = '''
        SELECT period_id, outcome, color, timestamp 
        FROM game_history 
        WHERE timestamp >= datetime('now', '-2 days')
        ORDER BY id DESC
    '''
    rows = conn.execute(query).fetchall()
    conn.close()
    
    history = []
    for row in rows:
        history.append({
            "period_id": row['period_id'],
            "outcome": row['outcome'],
            "color": row['color'],
            "timestamp": row['timestamp']
        })
    return jsonify(history)

@app.route('/api/settings')
def get_game_settings():
    """API endpoint to get current game settings for the client"""
    settings = get_settings()
    if settings:
        return jsonify({
            'round_duration': settings['round_duration'],
            'red_probability': settings['red_probability'],
            'green_probability': settings['green_probability'],
            'violet_probability': settings['violet_probability'],
            'red_multiplier': settings['red_multiplier'],
            'green_multiplier': settings['green_multiplier'],
            'violet_multiplier': settings['violet_multiplier'],
            'min_bet': settings['min_bet'],
            'max_bet': settings['max_bet'],
            'game_active': bool(settings['game_active'])
        })
    else:
        # Return defaults if no settings found
        return jsonify({
            'round_duration': 30,
            'red_probability': 45.0,
            'green_probability': 45.0,
            'violet_probability': 10.0,
            'red_multiplier': 2.0,
            'green_multiplier': 2.0,
            'violet_multiplier': 4.5,
            'min_bet': 10,
            'max_bet': 10000,
            'game_active': True
        })


@app.route('/api/user_bets/<username>')
def get_user_bets(username):
    """Get user's current bets for the active period"""
    current_period = game_state.period_id
    conn = get_db_connection()
    
    # Get all bets for current period
    query = '''
        SELECT bet_choice, SUM(bet_amount) as total_amount
        FROM user_bets 
        WHERE username = ? AND period_id = ?
        GROUP BY bet_choice
    '''
    rows = conn.execute(query, (username, current_period)).fetchall()
    conn.close()
    
    # Initialize all colors to 0
    bets = {
        "RED": 0,
        "GREEN": 0,
        "VIOLET": 0
    }
    
    # Update with actual bets
    for row in rows:
        bets[row['bet_choice']] = row['total_amount']
    
    return jsonify(bets)

@app.route('/user_history/<username>')
def user_history(username):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    
    if user is None:
        conn.close()
        flash('User not found!')
        return redirect(url_for('index'))

    # Fetch user bets
    bets = conn.execute('''
        SELECT * FROM user_bets 
        WHERE username = ? 
        ORDER BY timestamp DESC
    ''', (username,)).fetchall()
    conn.close()
    
    return render_template('user_history.html', user=user, bets=bets)

@app.route('/add', methods=('GET', 'POST'))
def add_user():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        balance = request.form['balance']

        if not username or not password:
            flash('Username and password are required!')
        else:
            conn = get_db_connection()
            try:
                conn.execute('INSERT INTO users (username, password, balance) VALUES (?, ?, ?)',
                             (username, password, balance))
                conn.commit()
                conn.close()
                flash('User added successfully!')
                return redirect(url_for('index'))
            except sqlite3.IntegrityError:
                flash('Username already exists!')
                conn.close()

    return render_template('add_user.html')

@app.route('/edit/<username>', methods=('GET', 'POST'))
def edit_user(username):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()

    if user is None:
        conn.close()
        flash('User not found!')
        return redirect(url_for('index'))

    if request.method == 'POST':
        password = request.form['password']
        balance = request.form['balance']

        conn.execute('UPDATE users SET password = ?, balance = ? WHERE username = ?',
                     (password, balance, username))
        conn.commit()
        conn.close()
        flash('User updated successfully!')
        return redirect(url_for('index'))

    conn.close()
    return render_template('edit_user.html', user=user)

@app.route('/delete/<username>', methods=('POST',))
def delete_user(username):
    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE username = ?', (username,))
    conn.commit()
    conn.close()
    flash(f'User {username} deleted successfully.')
    return redirect(url_for('index'))

@app.route('/settings', methods=('GET', 'POST'))
def settings():
    if request.method == 'POST':
        try:
            # Get form data
            round_duration = int(request.form['round_duration'])
            red_probability = float(request.form['red_probability'])
            green_probability = float(request.form['green_probability'])
            violet_probability = float(request.form['violet_probability'])
            red_multiplier = float(request.form['red_multiplier'])
            green_multiplier = float(request.form['green_multiplier'])
            violet_multiplier = float(request.form['violet_multiplier'])
            min_bet = int(request.form['min_bet'])
            max_bet = int(request.form['max_bet'])
            game_active = 1 if 'game_active' in request.form else 0
            
            # Validate probabilities total 100%
            total_prob = red_probability + green_probability + violet_probability
            if abs(total_prob - 100.0) > 0.01:
                flash(f'Error: Probabilities must total 100% (currently {total_prob}%)')
                return redirect(url_for('settings'))
            
            # Validate betting limits
            if min_bet > max_bet:
                flash('Error: Minimum bet cannot be greater than maximum bet')
                return redirect(url_for('settings'))
            
            # Update settings
            settings_data = {
                'round_duration': round_duration,
                'red_probability': red_probability,
                'green_probability': green_probability,
                'violet_probability': violet_probability,
                'red_multiplier': red_multiplier,
                'green_multiplier': green_multiplier,
                'violet_multiplier': violet_multiplier,
                'min_bet': min_bet,
                'max_bet': max_bet,
                'game_active': game_active
            }
            
            update_settings(settings_data)
            
            # Reload game state settings
            game_state.reload_settings()
            
            flash('Settings updated successfully!')
            return redirect(url_for('settings'))
            
        except ValueError as e:
            flash(f'Error: Invalid input - {str(e)}')
            return redirect(url_for('settings'))
        except Exception as e:
            flash(f'Error updating settings: {str(e)}')
            return redirect(url_for('settings'))
    
    # GET request - display settings form
    current_settings = get_settings()
    return render_template('settings.html', settings=current_settings)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
