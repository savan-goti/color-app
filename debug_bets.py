import sqlite3
import os

DB_PATH = 'users.db'

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Check the exact period from the screenshot
period_id = "202511282629"

print(f"=== Checking bets for period {period_id} ===\n")

# Check all bets for this period
cursor.execute('SELECT username, bet_choice, bet_amount, timestamp FROM user_bets WHERE period_id = ?', (period_id,))
rows = cursor.fetchall()

if rows:
    print("Bets found:")
    for r in rows:
        print(f"  User: {r[0]}, Color: {r[1]}, Amount: {r[2]}, Time: {r[3]}")
else:
    print("No bets found for this period!")

# Check what periods exist
print("\n=== All periods with bets ===")
cursor.execute('SELECT DISTINCT period_id FROM user_bets ORDER BY period_id DESC LIMIT 10')
rows = cursor.fetchall()
for r in rows:
    print(f"  Period: {r[0]}")

# Check bets for user specifically
print("\n=== All bets for 'user' ===")
cursor.execute('SELECT period_id, bet_choice, bet_amount, timestamp FROM user_bets WHERE username = "user" ORDER BY id DESC LIMIT 10')
rows = cursor.fetchall()
for r in rows:
    print(f"  Period: {r[0]}, Color: {r[1]}, Amount: {r[2]}, Time: {r[3]}")

# Check the aggregated query that the API uses
print(f"\n=== API Query Result for period {period_id} ===")
cursor.execute('''
    SELECT bet_choice, SUM(bet_amount) as total_amount
    FROM user_bets 
    WHERE username = ? AND period_id = ?
    GROUP BY bet_choice
''', ('user', period_id))
rows = cursor.fetchall()

if rows:
    for r in rows:
        print(f"  Color: {r[0]}, Total: {r[1]}")
else:
    print("  No results from API query!")

conn.close()
