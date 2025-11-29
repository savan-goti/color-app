import sqlite3
import os

# Path to the database
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'users.db')

def add_test_data():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if demo_user exists
    user = cursor.execute('SELECT * FROM users WHERE username = ?', ('demo_user',)).fetchone()
    
    if not user:
        # Create demo_user
        cursor.execute('INSERT INTO users (username, password, balance) VALUES (?, ?, ?)',
                      ('demo_user', 'demo123', 10000))
        print("Created demo_user")
    
    # Get current period from game_state (we'll use a sample period)
    # In real scenario, this would come from the game state
    from datetime import datetime
    now = datetime.now()
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    seconds_since_midnight = (now - start_of_day).total_seconds()
    period_index = int(seconds_since_midnight // 30) + 1
    current_period = f"{now.strftime('%Y%m%d')}{period_index:04d}"
    
    # Add some sample bets for the current period
    sample_bets = [
        ('demo_user', current_period, 'RED', 500, 0, False),
        ('demo_user', current_period, 'GREEN', 1200, 0, False),
        ('demo_user', current_period, 'VIOLET', 300, 0, False),
    ]
    
    # Clear existing bets for this period
    cursor.execute('DELETE FROM user_bets WHERE username = ? AND period_id = ?', 
                  ('demo_user', current_period))
    
    # Insert sample bets
    for bet in sample_bets:
        cursor.execute('''
            INSERT INTO user_bets (username, period_id, bet_choice, bet_amount, win_amount, is_win)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', bet)
    
    conn.commit()
    conn.close()
    print(f"Added test betting data for period: {current_period}")
    print("Bets: RED=₹500, GREEN=₹1200, VIOLET=₹300")

if __name__ == '__main__':
    add_test_data()
