#!/usr/bin/env python3
import json
import mysql.connector as c

def test_database_connection():
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print("Testing database connection...")
        print(f"Host: {config['host']}")
        print(f"Database: {config['database']}")
        print(f"User: {config['user']}")
        
        connection = c.connect(
            host=config['host'],
            database=config['database'],
            user=config['user'],
            password=config['password'],
            auth_plugin='mysql_native_password'
        )
        
        cursor = connection.cursor()
        cursor.execute("SELECT VERSION()")
        version = cursor.fetchone()
        
        print(f'✅ Database connection successful!')
        print(f'MySQL Version: {version[0]}')
        
        # Test if our main tables exist
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        
        required_tables = ['customer', 'user', 'dept', 'meter_readings', 'alerts']
        existing_tables = [table[0] for table in tables]
        
        print(f'\nExisting tables: {existing_tables}')
        
        missing_tables = [table for table in required_tables if table not in existing_tables]
        if missing_tables:
            print(f'⚠️ Missing tables: {missing_tables}')
            print('Need to run database setup script!')
        else:
            print('✅ All required tables exist!')
            
            # Test sample data
            cursor.execute("SELECT COUNT(*) FROM customer")
            customer_count = cursor.fetchone()[0]
            print(f'Customer records: {customer_count}')
            
        cursor.close()
        connection.close()
        return True
        
    except Exception as e:
        print(f'❌ Database connection failed: {e}')
        return False

if __name__ == "__main__":
    test_database_connection()