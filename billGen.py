import json
import time
from datetime import datetime
from math import ceil
from os import getcwd, path, makedirs

from clearscreen import clear
from logout import logout

# =================================================================
# DATABASE CONNECTION FIX:
# This block now correctly reads from your config.json file.
# =================================================================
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


def bilGenHome(userid, logintime):
    '''This is the bill generation department homepage function'''

    mydate = datetime.now()
    clear()

    # The bill generation welcome message
    try:
        billGenAdmin_message = open('files/messages/billGennotAdmin_message.txt', 'r').read()
        # Use the correctly loaded 'config' dictionary
        print(billGenAdmin_message.format(config['company_name'], userid, logintime, datetime.now(), mydate.strftime("%B")))
    except FileNotFoundError:
        print("Bill Generation Department")
        print("-" * 20)
        print(f"Welcome {userid}")
        print("-" * 20)

    funcAdminTuple = ('01#02', '00#01')
    userinput = input()

    if userinput not in funcAdminTuple:
        clear()
        bilGenHome(userid, logintime)
    else:
        if userinput == '01#02':
            generateBill(userid, logintime)
        elif userinput == '00#01':
            logout(userid)


def generateBill(userid, logintime):
    '''Fetches customer data and generates a bill for each one.'''
    mydate = datetime.now()
    month = mydate.strftime("%B")

    # Check for customers this month whose bills haven't been generated yet (amountgen is 0)
    mycursor.execute(f'SELECT unit_consumed, consumerno FROM customer WHERE month="{month}" AND amountgen=0')
    customers_to_bill = mycursor.fetchall()

    if not customers_to_bill:
        print()
        print('No new data for this month were provided by the Meter Department!')
        print('OR')
        print('The bills were already generated for this month!')
        print('Please contact your Meter Department.')
        time.sleep(3)
        bilGenHome(userid, logintime)
        return

    counter = 0
    # Loop through each customer that needs a bill
    for unit_consumed, consumer_no in customers_to_bill:
        try:
            # Get all details for the current customer
            mycursor.execute(f'SELECT * FROM customer WHERE consumerno={consumer_no} AND month="{month}"')
            custdetails = mycursor.fetchall()[0]

            # Calculate the bill amount
            amountgen, rebate, aduj = Bill_Calc1(unit_consumed)
            
            # Update the database with the new bill amount
            mycursor.execute(f'UPDATE customer SET amountgen={amountgen} WHERE consumerno={consumer_no} AND month="{month}"')
            connection.commit()
            
            print(f'THE BILL FOR CONSUMER NO {consumer_no} IS GENERATED: Rs. {amountgen}')
            print()

            # Create the text file for the bill
            bill_template_path = path.join(getcwd(), 'files', 'messages', 'createdBill.txt')
            customer_bill_folder = path.join(getcwd(), 'files', 'customerBillFolder')
            
            # Ensure the directory exists
            makedirs(customer_bill_folder, exist_ok=True)

            with open(bill_template_path, 'r') as fileCreated:
                fileReadCreated = fileCreated.read()

                bill_file_path = path.join(customer_bill_folder, f'{unit_consumed}{consumer_no}.txt')
                with open(bill_file_path, 'w+') as fileBillCreated:
                    # Use the correct config dictionary for company name
                    fileBillCreated.write(fileReadCreated.format(config['company_name'], custdetails[3], custdetails[1], custdetails[2], custdetails[4], custdetails[5], rebate, aduj, amountgen, custdetails[8], custdetails[9]))
            
            counter += 1
        except Exception as e:
            print(f"An error occurred while processing consumer no {consumer_no}: {e}")

    print(f"{counter} bills generated.")
    input('Press any key to continue...')
    bilGenHome(userid, logintime)


def Bill_Calc1(unit):
    '''Calculates the electricity bill based on tiered rates.'''
    meter = 10          # Meter Rent
    MVCA = 60           # Metre Load charge
    fixedChrge = 100    # This is the fixed charge
    
    # This logic seems unusual, but keeping it as per original design.
    # It takes the last digit of the unit for an adjustment.
    untstr = str(unit)[-1] 
    adjustment = int(untstr)

    if 1 <= unit <= 50:  # between 1 - 50 units
        amount = (unit * 4.89)
        rebate = 1.0
    elif 50 < unit <= 150:  # between 50 - 150 units
        amount = (50 * 4.89) + (unit - 50) * 5.4
        rebate = 1.4
    elif 150 < unit <= 250:  # between 150 - 250 units
        amount = (50 * 4.89) + (100 * 5.4) + (unit - 150) * 6.41
        rebate = 1.5
    elif unit > 250:      # above 250 units
        amount = (50 * 4.89) + (100 * 5.4) + (100 * 6.41) + (unit - 250) * 7.16
        rebate = 1.6
    else:
        return 0, 0, 0 # No bill for 0 units

    total_bill = ceil(amount + meter + MVCA + fixedChrge + adjustment - rebate)
    return total_bill, rebate, adjustment
