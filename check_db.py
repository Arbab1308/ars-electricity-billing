import sqlite3

conn = sqlite3.connect('electricity_billing.db')
cursor = conn.cursor()

# Check tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print('Available tables:', [t[0] for t in tables])

if tables:
    for table in tables:
        table_name = table[0]
        print(f'\nTable: {table_name}')
        cursor.execute(f'PRAGMA table_info({table_name})')
        columns = cursor.fetchall()
        for col in columns:
            print(f'  {col[1]} ({col[2]})')
        
        cursor.execute(f'SELECT COUNT(*) FROM {table_name}')
        count = cursor.fetchone()[0]
        print(f'  Records: {count}')
        
        if count > 0:
            cursor.execute(f'SELECT * FROM {table_name} LIMIT 3')
            sample_data = cursor.fetchall()
            print('  Sample data:')
            for row in sample_data:
                print(f'    {row}')
else:
    print('No tables found')

conn.close()