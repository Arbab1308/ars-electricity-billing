import sys
import time
from datetime import datetime
from clearscreen import clear
# =================================================================
# DATABASE CONNECTION FIX:
# This block now correctly reads from your config.json file.
# =================================================================
import json
import mysql.connector as c

# Load database configuration from the JSON file
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
except FileNotFoundError:
    print("FATAL ERROR: config.json not found!")
    exit()

# Establish the database connection using details from the config file
try:
    connection = c.connect(
        host=config['host'],
        database=config['database'],
        user=config['user'],
        password=config['password']
    )
    # Note: The cursor is now named 'mycursor'
    mycursor = connection.cursor()
except c.Error as err:
    print(f"FATAL ERROR: Could not connect to the database.")
    print(f"MySQL Error: {err}")
    exit()
# =================================================================
# END OF FIX
# =================================================================


# Logout function
def logout(userid):
    # **FIX**: The query now updates the record where session_out IS NULL,
    # which correctly identifies the active session.
    query = "UPDATE login SET session_out = %s WHERE userid = %s AND session_out IS NULL"
    values = (datetime.now(), userid)
    mycursor.execute(query, values)
    connection.commit()

    clear()

    print(f'You have been logged out!!! {userid}')
    print('The window is closing in 2 sec')
    time.sleep(2)

    clear()
    sys.exit()
