import csv
import hashlib
import os
import sys
import time
from datetime import datetime

# Custom modules
from billEmail import bilEmailHome
from billGen import bilGenHome
from clearscreen import clear
from logout import logout

# =================================================================
# DATABASE CONNECTION FIX:
# This block now correctly reads from your config.json file.
# =================================================================
import json
import mysql.connector as c
from mysql.connector import Error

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


# Admin
# ############################################################################################################################################################################################################################################


def adminHome(userid, logintime):
    # Here userinput is for the functioncode coming from the other function
    '''This the admin homepage'''

    clear()  # Clear the screen

    # The admin welcome message
    try:
        admin_message = open('files/messages/admin_message.txt', 'r').read()
        # Use the correctly loaded 'config' dictionary
        print(admin_message.format(config['company_name'], userid, logintime, datetime.now()))
    except FileNotFoundError:
        print("Admin Dashboard")
        print("-" * 20)
        print(f"Welcome {userid}")
        print(f"Login Time: {logintime}")
        print("-" * 20)


    userinput = input()

    funcAdminTuple = ('01#01', '05#02', '06#03', '04#01', '00#01', '02#01', '07#44', '03#01')

    if userinput not in funcAdminTuple:
        clear()  # Clear the screen
        adminHome(userid, logintime)

    else:
        if userinput == '01#01':
            create_user(userid, logintime)
        elif userinput == '05#02':
            delete_user(userid, logintime)

        elif userinput == '06#03':
            dumpdata('customer', userid, logintime)
        elif userinput == '07#44':
            dumpdata('user', userid, logintime)

        elif userinput == '03#01':
            exportdatatoTable(userid, logintime)

        elif userinput == '02#01':
            bilGenHome(userid, logintime)
        elif userinput == '04#01':
            bilEmailHome(userid, logintime)

        # For the Logout
        elif userinput == '00#01':
            logout(userid)


# ####################################################################################################################


# ####################################################################################################################

def create_user(userid23, logintime23):
    '''This function is used to create a user of the software'''
    clear()  # Clear the screen
    mycursor.execute('SELECT dept_no, deptname from dept')
    dept = mycursor.fetchall()

    # Printing the department no
    print('      Department No      |            Department name')
    print('------------------------------------------------------------')
    for i, j in dept:
        print(f'      {i:<18} | {j}')
    print('Following are the department no')
    print()

    # Department No dictionary
    mycursor.execute('SELECT dept_no FROM dept')
    sqlquery = mycursor.fetchall()

    # Asking to enter the department no
    while True:
        try:
            deptno1 = int(input('Enter the department no\n'))

            if (deptno1,) in sqlquery:
                break
            else:
                print(f'{deptno1} Department No is not valid \n Please enter a valid department no !')
        except ValueError:
            print('Enter numbers, not characters!')

    # Asking to enter the name
    name1 = input('Please enter the name\n')
    name = ''.join(filter(str.isalpha, name1)) # A more efficient way to get only letters

    while True:
        # ENTERING THE PASSWORD
        password1 = input('Please enter a password\n')
        password2 = input('Please retype the password\n')
        if password1 == password2:
            break
        else:
            clear()
            print("Enter again, the two passwords didn't match!")

    hashpass1 = hashlib.md5(password1.encode())
    mycursor.execute(f'SELECT deptname FROM dept WHERE dept_no={deptno1}')
    # Getting the branch name
    branch = mycursor.fetchall()[0][0]

    # generating the useradminid
    mycursor.execute(f'select username from user where username="{name}"')
    occurence = len(mycursor.fetchall())
    useradminid = f'{deptno1}{occurence+1}{name[:2]}#{branch}'

    # Inserting the data into database
    mycursor.execute(f'INSERT INTO user VALUES(NULL,"{name}","{hashpass1.hexdigest()}","{branch}",{deptno1},"{useradminid}")')
    connection.commit()

    # The admin welcome message
    clear()
    try:
        created_message = open('files/messages/create_msg.txt', 'r').read()
        print(created_message.format(name, password1, branch, deptno1, useradminid))
    except FileNotFoundError:
        print("User Created Successfully!")
        print(f"Username: {name}, UserID: {useradminid}")

    print()
    input('Press any key to continue')
    adminHome(userid23, logintime23)


# ####################################################################################################################


# ####################################################################################################################

def delete_user(userid, logintime):
    clear()
    # Department No dictionary
    mycursor.execute('SELECT useradmin_id FROM user')
    sqlquery = mycursor.fetchall()
    # Asking to enter the department no
    while True:
        UserAdminId = input('Enter the UserAdminId \n')

        if (UserAdminId,) in sqlquery:
            break
        else:
            print(f'{UserAdminId} UserAdminId is not valid \n Please enter a valid UserAdminId !')

    mycursor.execute(f'DELETE FROM user WHERE useradmin_id="{UserAdminId}"')
    connection.commit()
    print('The user was successfully deleted')
    time.sleep(1)
    adminHome(userid, logintime)


# ####################################################################################################################


# ####################################################################################################################
def dumpdata(tablename, userid, logintime):
    '''This Function is used to dump all the data from tables to a csv files'''
    QUERY = f'SELECT * FROM {tablename}'
    mycursor.execute(QUERY)
    result = mycursor.fetchall()
    # No need to commit a SELECT query
    # connection.commit()

    if tablename == 'user':
        filename = 'employee_details'
    else:
        filename = 'customer_details'
    BASE_DIR = os.getcwd()
    
    file_path = os.path.join(BASE_DIR, 'files', 'details', f'{filename}.csv')
    
    try:
        with open(file_path, 'w', newline='') as c1_file:
            c1 = csv.writer(c1_file)
            for x in result:
                c1.writerow(x)

        print('The data has been successfully dumped.')
        print('The path of the file is:')
        print(file_path)
    except IOError as e:
        print(f"Error writing to file: {e}")


    time.sleep(2)
    adminHome(userid, logintime)


# ####################################################################################################################

# ####################################################################################################################

def exportdatatoTable(userid, logintime):
    print()

    BASE_DIR = os.getcwd()
    export_path = os.path.join(BASE_DIR, 'files', 'export')

    print('YOU NEED TO WRITE THE DATA IN A CSV FILE')
    print()
    print('AND PLACE IT IN THE FOLLOWING PATH:')
    print(export_path)
    print()

    filename = input('Please enter your filename that you put in that directory \n(no need of putting the .csv after the filename)\n')
    full_path = os.path.join(export_path, f'{filename}.csv')
    
    n = 0
    try:
        with open(full_path, 'r') as csv_file:
            csv_data = csv.reader(csv_file)
            for row in csv_data:
                try:
                    # Using parameterized queries to prevent SQL injection
                    query = "INSERT INTO customer VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                    mycursor.execute(query, tuple(row))
                    connection.commit()
                except Error:
                    n += 1 # Count duplicates or other errors
    except FileNotFoundError:
        print(f"ERROR: The file '{full_path}' was not found.")
        time.sleep(3)
        adminHome(userid, logintime)
        return


    print(n, 'number of duplicate values detected and skipped!!')
    time.sleep(2)
    adminHome(userid, logintime)


# ####################################################################################################################
