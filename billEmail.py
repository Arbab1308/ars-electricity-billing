import json
import os
import smtplib
import time
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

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


def bilEmailHome(userid, logintime):
    '''This is the bill delivery department homepage function'''

    mydate = datetime.now()
    clear()  # Clear the screen

    try:
        billEmail_message = open('files/messages/billEmailnotAdmin_message.txt', 'r').read()
        # Use the correctly loaded 'config' dictionary
        print(billEmail_message.format(config['company_name'], userid, logintime, datetime.now(), mydate.strftime("%B")))
    except FileNotFoundError:
        print("Bill Delivery Department")
        print("-" * 20)
        print(f"Welcome {userid}")
        print("-" * 20)


    funcAdminTuple = ('01#02', '00#01')
    userinput = input()

    if userinput not in funcAdminTuple:
        clear()  # Clear the screen
        bilEmailHome(userid, logintime)
    else:
        if userinput == '01#02':
            sendmailtocustomers(userid, logintime)
        elif userinput == '00#01':
            logout(userid)


def sendmailtocustomers(userid, logintime):
    '''Sends the generated bill to each customer via email.'''
    port, smtp_server = 465, 'smtp.gmail.com'  # Port 465 is for SSL
    
    # Get email credentials from the corrected config dictionary
    sender_email = config.get('email')
    password = config.get('password_email')

    if not sender_email or not password:
        print("Email or Password not found in config.json. Cannot send emails.")
        time.sleep(3)
        bilEmailHome(userid, logintime)
        return

    mydate = datetime.now()
    current_month = mydate.strftime("%B")

    # Get all customers for the current month
    mycursor.execute(f'SELECT email, consumername, consumerno, unit_consumed FROM customer WHERE month="{current_month}"')
    all_customers = mycursor.fetchall()

    if not all_customers:
        print(f"No customer bills found for the month of {current_month}.")
        time.sleep(3)
        bilEmailHome(userid, logintime)
        return

    error_count, success_count = 0, 0
    
    # Establish a single, secure connection to the email server
    try:
        with smtplib.SMTP_SSL(smtp_server, port) as server:
            server.login(sender_email, password)
            print("Successfully logged into email server...")
            
            # Loop through each customer to send them their bill
            for customer_email, consumer_name, consumer_no, units_consumed in all_customers:
                try:
                    # **LOGIC FIX**: Create a new message for each recipient
                    message = MIMEMultipart()
                    message["From"] = sender_email
                    message["To"] = customer_email
                    message["Subject"] = f"Your electricity bill for {current_month} ({consumer_name})"

                    # Find the correct bill file for the customer
                    bill_file_path = os.path.join(os.getcwd(), 'files', 'customerBillFolder', f'{units_consumed}{consumer_no}.txt')
                    
                    with open(bill_file_path, 'r') as bill_file:
                        body = bill_file.read()
                    
                    # Attach the bill text to the email
                    message.attach(MIMEText(body, "plain"))
                    
                    # Send the actual email
                    server.sendmail(sender_email, customer_email, message.as_string())
                    
                    print(f"Email (BILL) sent to {consumer_name} at {customer_email}")
                    success_count += 1

                except FileNotFoundError:
                    print(f"ERROR: Bill file not found for {consumer_name} (Consumer No: {consumer_no}). Skipping.")
                    error_count += 1
                except Exception as e:
                    print(f"ERROR: Could not send email to {consumer_name}. Reason: {e}")
                    error_count += 1
                
                time.sleep(1) # Pause briefly between emails to avoid being flagged as spam

    except smtplib.SMTPAuthenticationError:
        print("\nFATAL EMAIL ERROR: Login failed. Check your email and password (or App Password) in config.json.")
    except Exception as e:
        print(f"\nFATAL EMAIL ERROR: Could not connect to the email server. Reason: {e}")

    print("-" * 20)
    print(f"Email sending process finished.")
    print(f"{success_count} emails sent successfully.")
    print(f"{error_count} emails failed.")
    print("\nReturning to the menu in 5 seconds...")
    time.sleep(5)
    bilEmailHome(userid, logintime)
