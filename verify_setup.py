#!/usr/bin/env python3
"""
Database Setup Verification Script
This script verifies that the database is properly set up
"""

import json
import mysql.connector
from mysql.connector import Error

def load_config():
    """Load configuration from config.json"""
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("❌ config.json not found!")
        return None
    except json.JSONDecodeError:
        print("❌ Invalid JSON in config.json!")
        return None

def test_database_connection(config):
    """Test database connection"""
    try:
        conn = mysql.connector.connect(
            host=config['host'],
            user=config['user'],
            password=config['password'],
            database=config['database']
        )
        print("✅ Database connection successful")
        return conn
    except Error as e:
        print(f"❌ Database connection failed: {e}")
        return None

def verify_tables(conn):
    """Verify that all required tables exist"""
    required_tables = [
        'customer', 'user', 'dept', 'meter_readings', 'alerts'
    ]
    
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    existing_tables = [table[0] for table in cursor.fetchall()]
    
    print("\n📋 Table Verification:")
    for table in required_tables:
        if table in existing_tables:
            print(f"✅ {table}")
        else:
            print(f"❌ {table} - MISSING")
    
    cursor.close()
    return all(table in existing_tables for table in required_tables)

def verify_test_data(conn):
    """Verify that test data exists"""
    cursor = conn.cursor(dictionary=True)
    
    print("\n📊 Test Data Verification:")
    
    # Check for test customer
    cursor.execute("SELECT COUNT(*) as count FROM customer WHERE consumerno = '800100200'")
    customer_count = cursor.fetchone()['count']
    if customer_count > 0:
        print("✅ Test customer (800100200) exists")
    else:
        print("❌ Test customer (800100200) missing")
    
    # Check for admin user
    cursor.execute("SELECT COUNT(*) as count FROM user WHERE useradmin_id = '1234'")
    admin_count = cursor.fetchone()['count']
    if admin_count > 0:
        print("✅ Admin user exists")
    else:
        print("❌ Admin user missing")
    
    # Check departments
    cursor.execute("SELECT COUNT(*) as count FROM dept")
    dept_count = cursor.fetchone()['count']
    if dept_count > 0:
        print(f"✅ {dept_count} departments configured")
    else:
        print("❌ No departments configured")
    
    cursor.close()

def verify_columns(conn):
    """Verify that required columns exist"""
    cursor = conn.cursor()
    
    print("\n🔍 Column Verification:")
    
    # Check customer table columns
    cursor.execute("DESCRIBE customer")
    customer_columns = [col[0] for col in cursor.fetchall()]
    
    required_customer_columns = ['tariff_category', 'current_reading', 'previous_reading']
    for col in required_customer_columns:
        if col in customer_columns:
            print(f"✅ customer.{col}")
        else:
            print(f"❌ customer.{col} - MISSING")
    
    # Check meter_readings table columns
    cursor.execute("DESCRIBE meter_readings")
    meter_columns = [col[0] for col in cursor.fetchall()]
    
    required_meter_columns = ['ocr_confidence', 'extraction_method', 'image_filename']
    for col in required_meter_columns:
        if col in meter_columns:
            print(f"✅ meter_readings.{col}")
        else:
            print(f"❌ meter_readings.{col} - MISSING")
    
    cursor.close()

def main():
    print("🔍 ARS Electricity Billing System - Database Verification")
    print("=" * 60)
    
    # Load configuration
    config = load_config()
    if not config:
        return
    
    # Test database connection
    conn = test_database_connection(config)
    if not conn:
        return
    
    try:
        # Verify tables
        tables_ok = verify_tables(conn)
        
        # Verify columns
        verify_columns(conn)
        
        # Verify test data
        verify_test_data(conn)
        
        print("\n" + "=" * 60)
        if tables_ok:
            print("✅ Database verification completed successfully!")
            print("You can now run the application with: python run.py")
        else:
            print("❌ Database setup incomplete!")
            print("Please run the single database setup script:")
            print("mysql -u root -p < FINAL_DATABASE_SETUP.sql")
        
    finally:
        conn.close()

if __name__ == '__main__':
    main()