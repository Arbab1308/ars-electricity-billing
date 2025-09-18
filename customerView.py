import sys
import time
import datetime
from os import path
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
    mycursor = connection.cursor()
except c.Error as err:
    print(f"FATAL ERROR: Could not connect to the database.")
    print(f"MySQL Error: {err}")
    exit()
# =================================================================
# END OF FIX
# =================================================================


def consumerDetails():
    '''This function is the view page for the customer's bill.'''

    clear()

    # Get a list of all valid consumer numbers from the database
    mycursor.execute('SELECT consumerno from customer')
    # Convert the list of tuples to a simple list of numbers for easier checking
    all_consumer_nos = [item[0] for item in mycursor.fetchall()]
    
    mydate = datetime.datetime.now()
    current_month = mydate.strftime("%B")

    while True:
        try:
            consumerno = int(input('Please enter your consumer no.\n'))
            # Check if the entered number is in our list of valid numbers
            if consumerno not in all_consumer_nos:
                print()
                print('The consumer no does not exist! Please enter a valid consumer no.')
            else:
                break # Exit the loop if the number is valid
        except ValueError:
            print()
            print("Invalid input. Please enter a valid consumer number (digits only).")


    # Fetch the details for the specific consumer for the current month
    mycursor.execute(f'SELECT * from customer where consumerno={consumerno} AND month="{current_month}"')
    
    # fetchone() is safer here as we expect only one result
    custdetails = mycursor.fetchone() 

    if not custdetails:
        print(f"\nNo bill has been generated for you for the month of {current_month} yet.")
        print("Please check back later.")
    # custdetails[-1] is the 'amountgen' column. Check if it's greater than 0.
    elif custdetails[-1] <= 0:
        print(f"\nYour bill for {current_month} has not been processed yet.")
        print("Please check back later.")
    else:
        # Bill exists and is processed, so display it
        try:
            my_file1 = path.join(path.dirname(path.abspath(__file__)), 'files', 'messages', 'custdetails.txt')
            with open(my_file1, 'r') as c1:
                fileread = c1.read()
                clear()
                # Use the correct 'config' dictionary for the company name
                print(fileread.format(config['company_name'], custdetails[3], custdetails[1], custdetails[2], custdetails[4], custdetails[5], custdetails[-1], custdetails[8], custdetails[9]))
        except FileNotFoundError:
            print("\nError: The bill display template is missing.")
            print("Please contact support.")
        except IndexError:
            print("\nError: There was a problem retrieving some of your bill details.")
            print("Please contact support.")

    print()
    input('Press Enter to exit...')
    clear()
    print(f"Thank you for using the {config['company_name']} electricity customer services.")
    time.sleep(2)
    sys.exit()

