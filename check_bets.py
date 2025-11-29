import sqlite3
import os

DB_PATH = 'users.db'

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Get current period from game state
from datetime import datetime
now = datetime.now()
start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
seconds_since_midnight = (now - start_of_day).total_seconds()
period_index = int(seconds_since_midnight // 30) + 1
current_period = f"{now.strftime('%Y%m%d')}{period_index:04d}"

print(f"Current Period: {current_period}\n")

# Check all recent bets
cursor.execute('SELECT username, period_id, bet_choice, bet_amount, timestamp FROM user_bets ORDER BY id DESC LIMIT 10')
rows = cursor.fetchall()

print("=== Recent Bets (All Users) ===")
for r in rows:
    print(f"User: {r[0]}, Period: {r[1]}, Color: {r[2]}, Amount: {r[3]}, Time: {r[4]}")

# Check bets for current period
print(f"\n=== Bets for Current Period ({current_period}) ===")
cursor.execute('SELECT username, bet_choice, SUM(bet_amount) as total FROM user_bets WHERE period_id = ? GROUP BY username, bet_choice', (current_period,))
rows = cursor.fetchall()

for r in rows:
    print(f"User: {r[0]}, Color: {r[1]}, Total Amount: {r[2]}")

# Check all users
print("\n=== All Users ===")
cursor.execute('SELECT username, balance FROM users')
rows = cursor.fetchall()
for r in rows:
    print(f"Username: {r[0]}, Balance: {r[1]}")

conn.close()
