import hashlib
import json
import sys
import time
from datetime import datetime

# These are the custom modules the program needs
from adminBillGen import adminHome
from billGen import bilGenHome
from clearscreen import clear
from billEmail import bilEmailHome
from customerView import consumerDetails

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
    mycursor = connection.cursor(dictionary=True) # Use dictionary cursor for easier data access
except c.Error as err:
    print(f"FATAL ERROR: Could not connect to the database.")
    print(f"MySQL Error: {err}")
    exit()
# =================================================================
# END OF FIX
# =================================================================


# Welcome message
def welcome_message():
    '''The first welcome message, now with a dynamic department list.'''
    clear()

    print(f"Welcome to the {config.get('company_name', 'Billing System')} ELECTRICITY BILL MANAGEMENT")
    print("\nThe following departments are available for the login.\n")
    
    # --- DYNAMIC MENU GENERATION ---
    print("SLNO.| DEPARTMENT NAME                                      | DEPARTMENT NO.")
    print("_________________________________________________________________________________________________________")
    
    try:
        # Fetch all departments from the database
        mycursor.execute("SELECT deptname, dept_no FROM dept ORDER BY id")
        departments = mycursor.fetchall()
        
        # **FIX**: Removed the line that manually appended the duplicate customer entry.
        # The 'CUSTOMER' department is now correctly loaded from the database only.

        for idx, dept in enumerate(departments, start=1):
            # Format each row to align the columns
            dept_name = dept.get('deptname', 'N/A')
            if dept_name == 'CUSTOMER':
                dept_name = 'CUSTOMER VIEW BILL SERVICES (ONLY CONSUMERS)'
            
            print(f"({idx}). | {dept_name:<50} | {dept.get('dept_no', 'N/A')}")

    except c.Error as err:
        print(f"Error fetching departments: {err}")

    print("_________________________________________________________________________________________________________")
    print("\nPLEASE ENTER THE RESPECTIVE DEPARTMENT NO. IN THE INPUT FIELD GIVEN BELOW\n")

    # Calling the login_deptno function
    login_deptno()


# Login system
# ############################################################################################################################################################################################################################################


# ############################################################################################

# The function 1 and 2 are related to each other
# The first function catches exception and the second function is for validation

# (1) Makes the user to get logged in into the correct deptno

def login_deptno(message=''):
    '''Makes the user to get logged in into the correct deptno'''
    while True:
        print(message)
        try:
            deptno_in = int(input('Please enter the department no.\n'))
            if deptno_in == 15675812:
                consumerDetails()
            else:
                logincheck(deptno_in)
            break
        except ValueError:
            print()
            print('Please recheck department no (Tip: Enter all numbers not alphabets !)')


# (2) Checks the login (Validation)

def logincheck(deptno):
    '''This is a function to check if the user exists in database and gets him logged in'''

    # Department No dictionary
    mycursor.execute('SELECT dept_no FROM dept')
    # Use dictionary=True cursor to get results as a list of dicts
    sqlquery = mycursor.fetchall()
    deptno_list = [d['dept_no'] for d in sqlquery]

    # Check if the department no entered is correct
    newline='\n'
    if deptno not in deptno_list:
        login_deptno(f'{deptno} Department No is invalid {newline} Please enter a valid department no !!')
    else:
        login_user(deptno)

# ####################################################################################################################


# ####################################################################################################################
'''
Similarly here the function 3 and 4 are realated to each other the 3rd function
is used to logged the user answer in and 4th function isused for creating a
session and then give the user out the appropriate page
'''

#  (3) Make user logged in

def login_user(deptno):
    '''This is the login screen'''
    clear()

    print()
    print('Now please enter your login credentials')
    print('---------------------------------------')
    userid = input('Please enter your USERID\n').strip()
    print('---------------------------------------')
    password = input('Please enter your password\n').strip()
    hashpass = hashlib.md5(password.encode())

    query = "SELECT * FROM user WHERE password = %s AND dept_no = %s AND useradmin_id = %s"
    values = (hashpass.hexdigest(), deptno, userid)
    
    mycursor.execute(query, values)
    result = mycursor.fetchall()

    if not result:
        print('The given credentials where wrong')
        print('Please wait for 2 sec!')
        time.sleep(2)
        welcome_message()
    else:
        login_user_in(userid,hashpass.hexdigest(),deptno)


# (4) Checks the logged in user branch and gives out the appropriate page

def login_user_in(userid,hashpass,deptno,work=None):
    '''Checks the logged in user branch and gives out the appropriate page'''
    logintime = datetime.now()  # Creating session

    mycursor.execute(f'SELECT branch FROM user WHERE useradmin_id="{userid}"')
    branch_result = mycursor.fetchone() # Use fetchone() as we expect one result
    branch = branch_result['branch']

    if work==None:
        query = "INSERT INTO login(userid, branch, session_in, session_out, dept_no) VALUES (%s, %s, %s, %s, %s)"
        values = (userid, branch, logintime, None, deptno)
        mycursor.execute(query, values)
        connection.commit()
    else:
        mycursor.execute(f'UPDATE login set session_in="{datetime.now()}" WHERE userid="{userid}" AND session_out IS NULL')
        connection.commit()


    print('Please wait you are being redirected! in 5 sec.....')
    time.sleep(5)

    if branch=='ADMIN':
        adminHome(userid,logintime)
    elif branch=='BILL GENERATION':
        bilGenHome(userid,logintime)
    elif branch=='BILL DELIVERY':
        bilEmailHome(userid,logintime)
    else:
      print('Error: Invalid user branch found!')
      time.sleep(3)
      welcome_message()
# ####################################################################################################################

# ############################################################################################################################################################################################################################################
