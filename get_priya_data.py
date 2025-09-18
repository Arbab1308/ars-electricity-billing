from app import get_db_connection
import mysql.connector

try:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Find Priya Sharma's data
    cursor.execute("SELECT * FROM customer WHERE consumername LIKE '%Priya%'")
    priya_data = cursor.fetchall()
    
    if priya_data:
        print('Priya Sharma Customer Data:')
        cursor.execute('DESCRIBE customer')
        columns = [col[0] for col in cursor.fetchall()]
        
        for data in priya_data:
            print('\nCustomer Record:')
            for i, value in enumerate(data):
                print(f'  {columns[i]}: {value}')
        
        # Get her consumer number for further queries
        consumerno = priya_data[0][2]  # consumerno is at index 2
        
        print(f'\nConsumer Number: {consumerno}')
        
        # Get her meter reading history
        cursor.execute('SELECT * FROM meter_readings WHERE consumerno = %s ORDER BY reading_date DESC', (consumerno,))
        readings = cursor.fetchall()
        
        print(f'\nMeter Reading History ({len(readings)} records):')
        if readings:
            cursor.execute('DESCRIBE meter_readings')
            reading_columns = [col[0] for col in cursor.fetchall()]
            
            for reading in readings[:3]:  # Show last 3 readings
                print('  Reading:')
                for i, value in enumerate(reading):
                    print(f'    {reading_columns[i]}: {value}')
                print()
                
            # Get the latest reading for test image generation
            latest_reading = readings[0][4] if readings else 8500  # current_reading
            print(f'Latest Reading: {latest_reading}')
            print(f'Suggested test readings: {int(latest_reading) + 50}, {int(latest_reading) + 100}, {int(latest_reading) + 150}')
        else:
            print('  No meter readings found')
            print('  Using default starting reading: 8500')
            print('  Suggested test readings: 8550, 8600, 8650')
    
    else:
        print('Priya Sharma not found in customer table')
        
    conn.close()
    
except Exception as e:
    print(f'Error: {e}')