import sqlite3

# Connect to database
conn = sqlite3.connect('electricity_billing.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print('Database Tables:')
for table in tables:
    print(f'  - {table[0]}')

print()

# Check users table
cursor.execute('SELECT * FROM users WHERE name = ?', ('Priya Sharma',))
user = cursor.fetchone()
print('User Info:')
if user:
    cursor.execute('PRAGMA table_info(users)')
    columns = [column[1] for column in cursor.fetchall()]
    user_dict = dict(zip(columns, user))
    for key, value in user_dict.items():
        print(f'  {key}: {value}')
    user_id = user[0]
else:
    print('  User not found')
    conn.close()
    exit()

print()

# Get bill history
cursor.execute('''
    SELECT reading_date, previous_reading, current_reading, units_consumed, amount 
    FROM bills 
    WHERE user_id = ? 
    ORDER BY reading_date DESC
    LIMIT 5
''', (user_id,))

bills = cursor.fetchall()
print('Recent Bill History:')
if bills:
    print('  Date          | Prev Reading | Curr Reading | Units | Amount')
    print('  --------------|--------------|--------------|-------|--------')
    for bill in bills:
        date, prev, curr, units, amount = bill
        print(f'  {date:<12} | {prev:>12} | {curr:>12} | {units:>5} | ₹{amount:>6.2f}')
    
    # Get the latest reading
    latest_reading = bills[0][2]  # current_reading from most recent bill
    print(f'\nLatest Reading: {latest_reading}')
    print(f'Suggested next readings: {latest_reading + 50}, {latest_reading + 100}, {latest_reading + 150}')
else:
    print('  No bills found - will use default starting readings')
    latest_reading = 8500  # Default starting point

conn.close()