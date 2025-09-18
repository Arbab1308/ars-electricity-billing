#!/usr/bin/env python3
import mysql.connector
import json

def reset_payment_status():
    """Reset all paid bills to pending status for testing"""
    try:
        # Load config
        with open('config.json', 'r') as f:
            config = json.load(f)

        # Connect to database
        conn = mysql.connector.connect(
            host=config['host'],
            database=config['database'],
            user=config['user'],
            password=config['password'],
            auth_plugin='mysql_native_password'
        )

        cursor = conn.cursor()

        # Reset paid bills to unpaid for testing
        cursor.execute('UPDATE customer SET payment_status = %s WHERE payment_status = %s', ('Pending', 'Paid'))
        affected_rows = cursor.rowcount

        conn.commit()

        print(f'✅ Successfully reset {affected_rows} bills from Paid to Pending status')
        print('📋 Bills are now ready for payment testing with Razorpay')

        # Show current payment status
        cursor.execute('SELECT payment_status, COUNT(*) as count FROM customer GROUP BY payment_status')
        status_counts = cursor.fetchall()

        print('\n📊 Current Payment Status:')
        for status, count in status_counts:
            print(f'  {status}: {count} bills')

        cursor.close()
        conn.close()
        
        return True

    except Exception as e:
        print(f'❌ Error resetting payment status: {e}')
        return False

if __name__ == "__main__":
    reset_payment_status()