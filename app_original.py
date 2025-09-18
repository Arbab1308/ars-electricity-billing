#!/usr/bin/env python3
"""
ARS Electricity Billing System

A comprehensive web-based electricity billing management system built with Flask and MySQL.
Features customer portal, operator dashboard, OCR integration, and real-time billing.

Author: Ayush Saha, Dhruva Shaw, Smyan Kotkar
Optimized by: AI Assistant
"""

# Standard library imports
import csv
import hashlib
import json
import os
import re
import smtplib
import sys
from datetime import datetime, date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from functools import wraps
from math import ceil

# Third-party imports
from flask import (
    Flask, render_template, request, redirect, url_for, session, flash,
    send_from_directory, jsonify
)
from werkzeug.utils import secure_filename
import mysql.connector as c

# =================================================================
# App Configuration
# =================================================================
app = Flask(__name__)
# Load configuration
with open('config.json', 'r') as f:
    app_config = json.load(f)

app.secret_key = app_config.get('secret_key', 'your_very_secret_key_12345')

# Make datetime and config available in templates
@app.context_processor
def inject_datetime():
    return {
        'datetime': datetime, 
        'date': date,
        'config': app_config
    } 
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# ✅ FIXED: Added image extensions to ALLOWED_EXTENSIONS
ALLOWED_EXTENSIONS = {'csv', 'jpg', 'jpeg', 'png'}

# ✅ UPDATED: OpenCV Text Extractor (replaces Google Cloud Vision AI)
# Add the image extractor path to Python path for imports
import sys
opencv_extractor_path = os.path.join(os.path.dirname(__file__), 'image extraxtor')
if opencv_extractor_path not in sys.path:
    sys.path.append(opencv_extractor_path)

# =================================================================
# Database Connection
# =================================================================
def get_db_connection():
    """
    Creates a new database connection.
    
    Returns:
        mysql.connector.connection.MySQLConnection: Database connection object
        None: If connection fails
        
    Raises:
        Exception: If configuration file is not found or database connection fails
    """
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        connection = c.connect(
            host=config['host'],
            database=config['database'],
            user=config['user'],
            password=config['password'],
            auth_plugin='mysql_native_password',
            autocommit=False,  # Explicit transaction control
            use_unicode=True,
            charset='utf8mb4'
        )
        return connection
    except FileNotFoundError:
        print("FATAL ERROR: config.json not found!")
        raise Exception("Configuration file not found")
    except KeyError as e:
        print(f"FATAL ERROR: Missing configuration key: {e}")
        raise Exception(f"Missing configuration: {e}")
    except c.Error as err:
        print(f"FATAL DATABASE ERROR: {err}")
        raise Exception(f"Database connection failed: {err}")

# =================================================================
# Helper Functions & Login Management
# =================================================================
def allowed_file(filename):
    """
    Check if uploaded file has an allowed extension.
    
    Args:
        filename (str): Name of the uploaded file
        
    Returns:
        bool: True if file extension is allowed, False otherwise
    """
    if not filename or '.' not in filename:
        return False
    return filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ✅ UPDATED: Using OpenCV-based text extraction instead of Google Vision AI
def extract_text_from_image(image_path):
    """
    Extracts text from an image using OpenCV and Tesseract OCR.
    
    Args:
        image_path (str): Path to the image file
        
    Returns:
        str: Formatted text containing meter reading and confidence or error message
    """
    try:
        # Import the OpenCV text extractor
        opencv_extractor_path = os.path.join(os.path.dirname(__file__), 'image extraxtor')
        if opencv_extractor_path not in sys.path:
            sys.path.append(opencv_extractor_path)
        
        from opencv_text_extractor import extract_text_from_image_opencv
        
        result = extract_text_from_image_opencv(image_path)
        
        if result['success']:
            return (
                f"Meter Reading: {result['reading']}\n"
                f"Confidence: {result['confidence']}%\n"
                f"Raw Text: {result['raw_text']}"
            )
        else:
            return (
                f"OCR Error: {result['error']}\n"
                f"Raw Text: {result.get('raw_text', '')}"
            )
            
    except ImportError as e:
        error_msg = f"OCR module import error: {e}"
        print(error_msg)
        return error_msg
    except Exception as e:
        error_msg = f"OCR processing error: {e}"
        print(error_msg)
        return error_msg

def extract_meter_reading_opencv(image_path):
    """
    Extract numeric reading using OpenCV (for direct integration).
    
    Args:
        image_path (str): Path to the meter image
        
    Returns:
        dict: Result dictionary with success status, reading, confidence, and error info
    """
    try:
        opencv_extractor_path = os.path.join(os.path.dirname(__file__), 'image extraxtor')
        if opencv_extractor_path not in sys.path:
            sys.path.append(opencv_extractor_path)
            
        from opencv_text_extractor import extract_text_from_image_opencv
        
        result = extract_text_from_image_opencv(image_path)
        return result
        
    except ImportError as e:
        return {
            'success': False,
            'error': f"OCR module import failed: {str(e)}",
            'reading': None,
            'confidence': 0,
            'raw_text': ''
        }
    except Exception as e:
        return {
            'success': False,
            'error': f"OpenCV extraction failed: {str(e)}",
            'reading': None,
            'confidence': 0,
            'raw_text': ''
        }

def login_required(role="any"):
    """Decorator to ensure a user is logged in and has the correct role."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_type' not in session:
                flash('You need to be logged in to view this page.', 'danger')
                return redirect(url_for('login'))
            if role != "any" and session['user_type'] != role:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def calculate_bill(unit):
    """Legacy bill calculation for backward compatibility"""
    meter, MVCA, fixedChrge = 10, 60, 100
    untstr = str(unit)[-1]
    adjustment = int(untstr)
    if 1 <= unit <= 50:
        amount = (unit * 4.89)
        rebate = 1.0
    elif 50 < unit <= 150:
        amount = (50 * 4.89) + (unit - 50) * 5.4
        rebate = 1.4
    elif 150 < unit <= 250:
        amount = (50 * 4.89) + (100 * 5.4) + (unit - 150) * 6.41
        rebate = 1.5
    elif unit > 250:
        amount = (50 * 4.89) + (100 * 5.4) + (100 * 6.41) + (unit - 250) * 7.16
        rebate = 1.6
    else:
        return 0
    return ceil(amount + meter + MVCA + fixedChrge + adjustment - rebate)

def calculate_enhanced_bill(tariff_category, units):
    """
    Calculate electricity bill using configurable tariff rates.
    
    Args:
        tariff_category (str): Customer tariff category (domestic, commercial, etc.)
        units (float): Units consumed
        
    Returns:
        int: Calculated bill amount (rounded up)
        
    Raises:
        KeyError: If configuration is missing required keys
        ValueError: If units is negative
    """
    if units < 0:
        raise ValueError("Units consumed cannot be negative")
    
    try:
        # Get rates from config
        meter_rent = app_config['other_charges']['meter_rent']
        service_charge = app_config['other_charges']['service_charge']
        
        category_key = tariff_category.lower() if tariff_category else 'domestic'
        if category_key not in app_config['tariff_rates']:
            category_key = 'domestic'  # Default fallback
        
        tariff_config = app_config['tariff_rates'][category_key]
        fixed_charge = tariff_config['fixed_charge']
        slabs = tariff_config['slabs']
        
        energy_charge = 0
        
        # Calculate slab-wise charges
        for slab in slabs:
            slab_from = slab['from']
            slab_to = slab['to']
            rate = slab['rate']
            
            if units <= slab_from:
                continue
                
            if slab_to is None:  # Last slab (unlimited)
                slab_units = units - slab_from
            else:
                slab_units = min(units, slab_to) - slab_from
            
            if slab_units > 0:
                energy_charge += slab_units * rate
        
        total_amount = energy_charge + fixed_charge + meter_rent + service_charge
        return ceil(total_amount)
        
    except KeyError as e:
        print(f"Configuration error in bill calculation: {e}")
        raise KeyError(f"Missing configuration key: {e}")
    except Exception as e:
        print(f"Error in bill calculation: {e}")
        # Fallback to legacy calculation
        return calculate_bill(units)

def generate_transaction_id():
    """
    Generate unique transaction ID.
    
    Returns:
        str: Unique transaction ID in format TXN{timestamp}{uuid_part}
    """
    import uuid
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    uuid_part = str(uuid.uuid4())[:8].upper()
    return f"TXN{timestamp}{uuid_part}"

# =================================================================
# File Upload Route
# =================================================================
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# =================================================================
# Main Login & Logout Routes
# =================================================================
@app.route('/', methods=['GET', 'POST'])
def login():
    if 'user_type' in session:
        if session['user_type'] == 'operator':
            return redirect(url_for('dashboard'))
        elif session['user_type'] == 'customer':
            return redirect(url_for('customer_dashboard'))
    if request.method == 'POST':
        login_type = request.form.get('login_type')
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        if login_type == 'operator':
            dept_no = request.form['dept_no']
            userid = request.form['userid']
            password = request.form['password']
            hashpass = hashlib.md5(password.encode()).hexdigest()
            cursor.execute('SELECT * FROM user WHERE useradmin_id = %s AND password = %s AND dept_no = %s', (userid, hashpass, dept_no))
            user = cursor.fetchone()
            cursor.fetchall()  # Consume any remaining results
            if user:
                session['user_type'] = 'operator'
                session['userid'] = user['useradmin_id']
                session['username'] = user['username']
                session['branch'] = user['branch']
                flash('Operator login successful!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid Operator credentials.', 'danger')
        elif login_type == 'customer':
            consumerno = request.form['consumerno']
            meterno = request.form['meterno']
            cursor.execute('SELECT consumername, consumerno FROM customer WHERE consumerno = %s AND meterno = %s LIMIT 1', (consumerno, meterno))
            customer = cursor.fetchone()
            cursor.fetchall()  # Consume any remaining results
            if customer:
                session['user_type'] = 'customer'
                session['consumerno'] = customer['consumerno']
                session['consumername'] = customer['consumername']
                flash(f"Welcome, {customer['consumername']}!", 'success')
                return redirect(url_for('customer_dashboard'))
            else:
                flash('Invalid Consumer or Meter Number.', 'danger')
        cursor.close()
        conn.close()
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# =================================================================
# Operator (Admin, etc.) Routes
# =================================================================
@app.route('/dashboard')
@login_required(role="operator")
def dashboard():
    branch = session.get('branch', 'UNKNOWN')
    if branch == 'ADMIN':
        return redirect(url_for('admin_dashboard'))
    elif branch == 'BILL GENERATION':
        return redirect(url_for('bill_gen_dashboard'))
    elif branch == 'BILL DELIVERY':
        return redirect(url_for('bill_delivery_dashboard'))
    else: 
        flash('Unknown operator role. Logging out.', 'danger')
        return redirect(url_for('logout')) 

@app.route('/admin')
@login_required(role="operator")
def admin_dashboard():
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    return render_template('admin_dashboard.html')

@app.route('/bill_generation', methods=['GET', 'POST'])
@login_required(role="operator")
def bill_gen_dashboard():
    if session.get('branch') != 'BILL GENERATION':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    current_month_str = datetime.now().strftime("%B")
    current_year = datetime.now().year

    if request.method == 'POST':
        cursor.execute("SELECT * FROM customer WHERE month = %s AND year = %s AND amountgen = 0", (current_month_str, current_year))
        customers_to_bill = cursor.fetchall()

        if not customers_to_bill:
            flash(f"No new bills to generate for {current_month_str}, {current_year}.", 'info')
            return redirect(url_for('bill_gen_dashboard'))

        bills_generated = 0
        for customer in customers_to_bill:
            bill_amount = calculate_bill(customer['unit_consumed'])
            update_query = "UPDATE customer SET amountgen = %s WHERE id = %s"
            cursor.execute(update_query, (bill_amount, customer['id']))
            conn.commit()
            bills_generated += 1
        
        flash(f"Process complete! Generated {bills_generated} bills.", 'success')
        cursor.close()
        conn.close()
        return redirect(url_for('bill_gen_dashboard'))

    cursor.execute("SELECT COUNT(*) as count FROM customer WHERE month = %s AND year = %s AND amountgen = 0", (current_month_str, current_year))
    pending_count = cursor.fetchone()['count']
    cursor.fetchall()  # Consume any remaining results
    cursor.close()
    conn.close()
    
    return render_template('bill_generation_dashboard.html', pending_count=pending_count, month=current_month_str, year=current_year)

@app.route('/bill_delivery')
@login_required(role="operator")
def bill_delivery_dashboard():
    if session.get('branch') != 'BILL DELIVERY':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
                SELECT * FROM alerts
                WHERE alert_type='High Usage' AND is_read=0
                ORDER BY created_at DESC
                """)
    high_alerts = cursor.fetchall()
    # Pass high_alerts into render_template



    current_month_str = datetime.now().strftime("%B")
    current_year = datetime.now().year
    
    cursor.execute("SELECT * FROM customer WHERE month = %s AND year = %s AND amountgen > 0", (current_month_str, current_year))
    bills = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('bill_delivery_dashboard.html', bills=bills)

@app.route('/admin/create_user', methods=['GET', 'POST'])
@login_required(role="operator")
def create_user():
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        dept_no = request.form['dept_no']
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('create_user'))
        cursor.execute("SELECT deptname FROM dept WHERE dept_no = %s", (dept_no,))
        dept_data = cursor.fetchone()
        cursor.fetchall()  # Consume any remaining results
        branch = dept_data['deptname']
        cursor.execute("SELECT COUNT(*) as count FROM user WHERE username = %s", (username,))
        occurence_result = cursor.fetchone()
        cursor.fetchall()  # Consume any remaining results
        occurence = occurence_result['count'] if occurence_result else 0
        useradminid = f'{dept_no}{occurence+1}{username[:2]}#{branch}'
        hashpass = hashlib.md5(password.encode()).hexdigest()
        try:
            cursor.execute("INSERT INTO user (username, password, branch, dept_no, useradmin_id) VALUES (%s, %s, %s, %s, %s)",(username, hashpass, branch, dept_no, useradminid))
            conn.commit()
            flash(f"User '{username}' created successfully with ID: {useradminid}", 'success')
            return redirect(url_for('admin_dashboard'))
        except c.Error as err:
            flash(f'Database Error: {err}', 'danger')
            return redirect(url_for('create_user'))
        finally:
            cursor.close()
            conn.close()
    cursor.execute("SELECT dept_no, deptname FROM dept WHERE deptname != 'CUSTOMER'")
    departments = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('create_user.html', departments=departments)

@app.route('/admin/delete_user', methods=['GET', 'POST'])
@login_required(role="operator")
def delete_user():
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        user_id_to_delete = request.form['useradmin_id']
        if user_id_to_delete == session['userid']:
            flash("You cannot delete your own account!", 'danger')
            return redirect(url_for('delete_user'))
        try:
            cursor.execute("DELETE FROM user WHERE useradmin_id = %s", (user_id_to_delete,))
            conn.commit()
            flash(f"User {user_id_to_delete} has been deleted.", 'success')
        except c.Error as err:
            flash(f"Database error: {err}", 'danger')
        finally:
            cursor.close()
            conn.close()
        return redirect(url_for('delete_user'))
    cursor.execute("SELECT username, useradmin_id, branch FROM user WHERE useradmin_id != %s", (session['userid'],))
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('delete_user.html', users=users)

@app.route('/admin/import_csv', methods=['GET', 'POST'])
@login_required(role="operator")
def import_csv():
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    if request.method == 'POST':
        if 'csv_file' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        file = request.files['csv_file']
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            if not os.path.exists(app.config['UPLOAD_FOLDER']):
                os.makedirs(app.config['UPLOAD_FOLDER'])
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            conn = get_db_connection()
            cursor = conn.cursor()
            new_records = 0
            duplicates = 0
            with open(filepath, mode='r', encoding='utf-8') as csv_file:
                csv_reader = csv.reader(csv_file)
                for row in csv_reader:
                    try:
                        query = "INSERT INTO customer (id, meterno, consumerno, consumername, load_con, unit_consumed, month, year, email, mobileno, address, amountgen, green_points, payment_status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                        cursor.execute(query, tuple(row))
                        conn.commit()
                        new_records += 1
                    except c.IntegrityError:
                        conn.rollback()
                        duplicates += 1
                    except c.Error as err:
                        print(f"An error occurred: {err}")
                        conn.rollback()
            cursor.close()
            conn.close()
            flash(f'CSV file processed successfully! Added {new_records} new customers. Skipped {duplicates} duplicates.', 'success')
            return redirect(url_for('admin_dashboard'))
    return render_template('import_csv.html')

@app.route('/admin/generate_bills', methods=['GET', 'POST'])
@login_required(role="operator")
def generate_bills():
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    current_month_str = datetime.now().strftime("%B")
    current_year = datetime.now().year
    if request.method == 'POST':
        cursor.execute("SELECT * FROM customer WHERE month = %s AND year = %s AND amountgen = 0", (current_month_str, current_year))
        customers_to_bill = cursor.fetchall()
        if not customers_to_bill:
            flash(f"No new bills to generate for {current_month_str}, {current_year}.", 'info')
            return redirect(url_for('generate_bills'))
        with open('config.json', 'r') as f:
            config = json.load(f)
        sender_email, sender_password = config.get('email'), config.get('password_email')
        bills_generated, emails_sent, alerts_created, points_awarded = 0, 0, 0, 0
        try:
            server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
            server.login(sender_email, sender_password)
            for customer in customers_to_bill:
                bill_amount = calculate_bill(customer['unit_consumed'])
                prev_month_query = "SELECT unit_consumed, green_points FROM customer WHERE consumerno = %s AND STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') < STR_TO_DATE(CONCAT('01 ', %s, ' ', %s), '%%d %%M %%Y') ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC LIMIT 1"
                cursor.execute(prev_month_query, (customer['consumerno'], customer['month'], customer['year']))
                prev_bill = cursor.fetchone()
                cursor.fetchall()  # Consume any remaining results
                new_green_points = 0
                if prev_bill and customer['unit_consumed'] < prev_bill['unit_consumed']:
                    units_saved = prev_bill['unit_consumed'] - customer['unit_consumed']
                    new_green_points = units_saved * 10
                    points_awarded += new_green_points   
                update_query = "UPDATE customer SET amountgen = %s, green_points = %s WHERE id = %s"
                cursor.execute(update_query, (bill_amount, new_green_points, customer['id']))
                conn.commit()
                bills_generated += 1
                history_query = "SELECT unit_consumed FROM customer WHERE consumerno = %s AND id != %s ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC LIMIT 6"
                cursor.execute(history_query, (customer['consumerno'], customer['id']))
                past_consumptions = [row['unit_consumed'] for row in cursor.fetchall()]
                
                # After you calculate new bill_amount and before sending emails:
                # Fetch last 6 consumptions (excluding current)
            cursor.execute("""
                                SELECT unit_consumed FROM customer
                                WHERE consumerno=%s AND id != %s
                                ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
                                LIMIT 6
                                """, (customer['consumerno'], customer['id']))
            past = [r['unit_consumed'] for r in cursor.fetchall()]
            if past:
             avg = sum(past) / len(past)
            if customer['unit_consumed'] > avg * 1.5:
                alert_msg = f"High usage alert! Current {customer['unit_consumed']} kWh exceeds 150% of avg {int(avg)} kWh."
            cursor.execute(
            "INSERT INTO alerts (customer_bill_id, consumerno, alert_type, message) VALUES (%s, %s, %s, %s)",
            (customer['id'], customer['consumerno'], 'High Usage', alert_msg)
             )
            conn.commit()




            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"Your Electricity Bill for {customer['month']} {customer['year']}"
            msg['From'] = f"{config.get('company_name', 'ARS')} Billing <{sender_email}>"
            msg['To'] = customer['email']
            email_body = render_template('bill_email.html', customer=customer, bill_amount=bill_amount)
            msg.attach(MIMEText(email_body, 'html'))
            server.sendmail(sender_email, customer['email'], msg.as_string())
            emails_sent += 1
            server.quit()
            flash(f"Process complete! Generated {bills_generated} bills, sent {emails_sent} emails, created {alerts_created} alerts, and awarded {points_awarded} Green Points.", 'success')
        except smtplib.SMTPAuthenticationError:
            flash("Email login failed. Check your email credentials in config.json.", 'danger')
        except Exception as e:
            flash(f"An error occurred: {e}", 'danger')
        finally:
            cursor.close()
            conn.close()
        return redirect(url_for('admin_dashboard'))
    
    cursor.execute("SELECT COUNT(*) as count FROM customer WHERE month = %s AND year = %s AND amountgen = 0", (current_month_str, current_year))
    pending_count = cursor.fetchone()['count']
    cursor.fetchall()  # Consume any remaining results
    cursor.close()
    conn.close()
    
    return render_template('generate_bills.html', pending_count=pending_count, month=current_month_str, year=current_year)

# =================================================================
# NEW: AI/Vision OCR Routes
# =================================================================
@app.route('/admin/upload_meter_image', methods=['GET', 'POST'])
@login_required(role="operator")
def upload_meter_image():
    if session.get('branch') not in ['ADMIN', 'BILL GENERATION']:
        flash("Access denied: only ADMIN or BILL GENERATION can use this tool.", "danger")
        return redirect(url_for('login'))
    
    consumerno = request.form.get('consumerno') or request.args.get('consumerno')
    readings = []

    # Bulk CSV upload and processing
    if request.method == 'POST' and 'bulk_csv' in request.files:
        file = request.files['bulk_csv']
        if file.filename.endswith('.csv'):
            filename = f"bulk_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            results = []
            with open(filepath, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    cn = row.get('consumerno')
                    img_filename = row.get('image_filename')
                    img_path = os.path.join(app.config['UPLOAD_FOLDER'], img_filename)
                    if not (os.path.exists(img_path) and cn):
                        continue
                    try:
                        text = extract_text_from_image(img_path)
                        text = text[:1000]
                    except Exception as e:

                     # Extract all digit sequences (including decimals)
                        matches = re.findall(r"\d+[.,]?\d*", text)
                    if not matches:
                        error = "Could not detect a valid number in meter image."
                    else:
                    # Choose the longest sequence to capture full reading
                        longest = max(matches, key=len)
                        cleaned = longest.replace(',', '').strip()
                    # If contains a decimal, parse float, else int
                        reading = float(cleaned) if '.' in cleaned else int(cleaned)

                        text = f"OCR error: {e}"
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT INTO meter_readings (consumerno, image_filename, extracted_reading, status) VALUES (%s, %s, %s, %s)",
                        (cn, img_filename, text, 'Pending')
                    )
                    conn.commit()
                    cursor.close()
                    conn.close()
                    results.append({'consumerno': cn, 'filename': img_filename, 'text': text})
            flash(f'Bulk processing complete! {len(results)} readings added.', 'success')
        else:
            flash('Upload a valid CSV file (columns: consumerno,image_filename)', 'danger')
        return redirect(url_for('upload_meter_image'))

    # Single image upload + OCR
    if request.method == 'POST' and 'image' in request.files and 'bulk_csv' not in request.files:
        consumerno = request.form.get('consumerno')
        if not consumerno:
            flash('Consumer number must be provided.', 'danger')
            return redirect(request.url)
        file = request.files.get('image')
        if not file or file.filename == '':
            flash('No selected file.', 'danger')
            return redirect(request.url)
        ext = file.filename.rsplit('.', 1)[1].lower()
        if ext not in {'jpg', 'jpeg', 'png'}:
            flash('Only jpg, jpeg, png images are supported.', 'danger')
            return redirect(request.url)
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        # Use OpenCV-based text extraction
        ocr_result = extract_meter_reading_opencv(filepath)
        
        if ocr_result['success']:
            text = f"OpenCV Reading: {ocr_result['reading']} (Confidence: {ocr_result['confidence']}%)\nRaw: {ocr_result.get('raw_text', '')}"
            flash(f'✅ OpenCV OCR successful: Reading {ocr_result["reading"]} detected with {ocr_result["confidence"]}% confidence', 'success')
        else:
            # Fallback to original method
            try:
                text = extract_text_from_image(filepath)
                text = text[:1000]
                flash('⚠️ Used fallback OCR method', 'warning')
            except Exception as e:
                flash(f"Both OpenCV and fallback OCR failed: {e}", 'danger')
                return redirect(request.url)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO meter_readings (consumerno, image_filename, extracted_reading, status) VALUES (%s, %s, %s, %s)",
            (consumerno, filename, text, 'Pending')
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash('Image processed and saved! See AI reading below.', 'success')
        return redirect(url_for('upload_meter_image', consumerno=consumerno))

    # On GET, fetch recent readings for consumerno
    if consumerno:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM meter_readings WHERE consumerno=%s ORDER BY submitted_at DESC LIMIT 10", (consumerno,))
        readings = cursor.fetchall()
        cursor.close()
        conn.close()

    return render_template('upload_meter_image.html', consumerno=consumerno, recent_readings=readings)

@app.route('/admin/add_meter_reading', methods=['GET', 'POST'])
@login_required(role="operator")
def admin_add_meter_reading():
    """Admin interface for adding meter readings with date/time selection"""
    if session.get('branch') not in ['ADMIN', 'BILL GENERATION']:
        flash("Access denied: only ADMIN or BILL GENERATION can use this tool.", "danger")
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        consumerno = request.form.get('consumerno')
        current_reading = float(request.form.get('current_reading'))
        reading_date = request.form.get('reading_date')
        reading_month = request.form.get('reading_month')
        reading_year = int(request.form.get('reading_year'))
        reading_type = request.form.get('reading_type', 'manual')
        
        # Get customer details
        cursor.execute("SELECT * FROM customer WHERE consumerno = %s", (consumerno,))
        customer = cursor.fetchone()
        cursor.fetchall()  # Consume any remaining results
        
        if not customer:
            flash('Customer not found!', 'danger')
            return redirect(request.url)
        
        # Get previous reading
        cursor.execute("""
            SELECT current_reading FROM meter_readings 
            WHERE consumerno = %s 
            ORDER BY reading_date DESC 
            LIMIT 1
        """, (consumerno,))
        prev_reading_row = cursor.fetchone()
        cursor.fetchall()  # Consume any remaining results
        previous_reading = prev_reading_row['current_reading'] if prev_reading_row else 0
        
        if current_reading <= previous_reading:
            flash(f'Current reading ({current_reading}) must be greater than previous reading ({previous_reading})', 'danger')
            return redirect(request.url)
        
        units_consumed = current_reading - previous_reading
        
        # Handle photo upload if reading_type is 'photo'
        image_filename = None
        ocr_confidence = 0
        extraction_method = 'Manual'
        
        if reading_type == 'photo' and 'meter_image' in request.files:
            file = request.files['meter_image']
            if file and file.filename:
                filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                # Process with OpenCV
                ocr_result = extract_meter_reading_opencv(filepath)
                if ocr_result['success']:
                    image_filename = filename
                    ocr_confidence = ocr_result['confidence']
                    extraction_method = 'OpenCV'
                    flash(f'✅ Photo processed! OCR reading: {ocr_result["reading"]} (Confidence: {ocr_confidence}%)', 'success')
                else:
                    flash(f'⚠️ Could not extract reading from photo: {ocr_result["error"]}', 'warning')
                    image_filename = filename
                    extraction_method = 'Manual'
        
        # Calculate bill amount
        bill_amount = calculate_enhanced_bill(customer['tariff_category'], units_consumed)
        
        try:
            # Insert meter reading
            cursor.execute("""
                INSERT INTO meter_readings 
                (consumerno, meterno, previous_reading, current_reading, reading_date, 
                 month, year, image_filename, ocr_confidence, extraction_method, status, 
                 operator_id, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Confirmed', %s, %s)
            """, (
                consumerno, customer['meterno'], previous_reading, current_reading,
                reading_date, reading_month, reading_year, image_filename, ocr_confidence,
                extraction_method, session['userid'], f'Admin entry via {reading_type}'
            ))
            
            # Update customer record
            cursor.execute("""
                UPDATE customer SET 
                    previous_reading = %s, current_reading = %s, unit_consumed = %s,
                    reading_date = %s, month = %s, year = %s, amountgen = %s,
                    payment_status = 'Pending', updated_at = CURRENT_TIMESTAMP
                WHERE consumerno = %s
            """, (
                previous_reading, current_reading, units_consumed,
                reading_date, reading_month, reading_year, bill_amount,
                consumerno
            ))
            
            # Create alert for high usage (if applicable)
            if units_consumed > 300:  # High usage threshold
                cursor.execute("""
                    INSERT INTO alerts (consumerno, alert_type, priority, message)
                    VALUES (%s, 'High Usage', 'Medium', %s)
                """, (
                    consumerno,
                    f'High consumption detected: {units_consumed} units for {reading_month} {reading_year}'
                ))
            
            conn.commit()
            
            flash(f'✅ Meter reading added successfully! Consumer: {consumerno}, Units: {units_consumed}, Bill: ₹{bill_amount:.2f}', 'success')
            return redirect(url_for('admin_add_meter_reading'))
            
        except Exception as e:
            conn.rollback()
            flash(f'Error saving meter reading: {str(e)}', 'danger')
    
    cursor.close()
    conn.close()
    
    return render_template('admin_add_meter_reading.html')

@app.route('/admin/meter_reading_action/<int:reading_id>', methods=['POST'])
@login_required(role="operator")
def meter_reading_action(reading_id):
    if session.get('branch') not in ['ADMIN', 'BILL GENERATION']:
        return jsonify({"success": False, "error": "Access denied."}), 401

    action = request.form.get("action")
    if action not in ["confirm", "reject"]:
        return jsonify({"success": False, "error": "Invalid action."}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM meter_readings WHERE id = %s", (reading_id,))
    reading = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    if not reading:
        cursor.close()
        conn.close()
        return jsonify({"success": False, "error": "Reading not found"}), 404

    status = "Confirmed" if action == "confirm" else "Rejected"
    units = None
    try:
        if action == "confirm":
            # Extract numeric reading from OCR result text
            text = reading['extracted_reading']
            
            # Check if this is an OpenCV result (contains "OpenCV Reading:")
            if "OpenCV Reading:" in text:
                # Extract the reading from OpenCV format
                import re
                match = re.search(r"OpenCV Reading:\s*(\d+(?:\.\d+)?)", text)
                if match:
                    units = float(match.group(1)) if '.' in match.group(1) else int(match.group(1))
                else:
                    # Fallback to regex extraction
                    matches = re.findall(r"\d+[.,]?\d*", text)
                    if matches:
                        longest = max(matches, key=len)
                        cleaned = longest.replace(',', '').strip()
                        units = float(cleaned) if '.' in cleaned else int(cleaned)
            else:
                # Original extraction method for fallback OCR
                matches = re.findall(r"\d+[.,]?\d*", text)
                if matches:
                    longest = max(matches, key=len)
                    cleaned = longest.replace(',', '').strip()
                    units = float(cleaned) if '.' in cleaned else int(cleaned)

        cursor.execute("UPDATE meter_readings SET status=%s WHERE id=%s", (status, reading_id))
            # Update latest bill units for this consumerno
        if units is not None:
                cursor.execute(
                    "SELECT id FROM customer WHERE consumerno=%s ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC LIMIT 1",
                    (reading['consumerno'],)
                )
                bill = cursor.fetchone()
                cursor.fetchall()  # Consume any remaining results
                if bill:
                    cursor.execute("UPDATE customer SET unit_consumed=%s WHERE id=%s", (units, bill['id']))
                    conn.commit()
        else:
            cursor.execute("UPDATE meter_readings SET status=%s WHERE id=%s", (status, reading_id))
            conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True, "new_status": status, "units": units}), 200
    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        return jsonify({"success": False, "error": str(e)}), 500

# =================================================================
# Customer Routes
# =================================================================
@app.route('/customer/dashboard')
@login_required(role="customer")
def customer_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    latest_bill_query = "SELECT * FROM customer WHERE consumerno = %s ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%d %M %Y') DESC LIMIT 1"
    cursor.execute(latest_bill_query, (session['consumerno'],))
    latest_bill = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results

    # Defensive check if latest_bill is None for amountgen and others
    latest_bill_amountgen = 0.0
    if latest_bill and latest_bill.get('amountgen') is not None:
        latest_bill_amountgen = latest_bill['amountgen']

    # Fixed history query to show proper 6-month data with year
    history_query = "SELECT month, year, unit_consumed FROM customer WHERE consumerno = %s ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%d %M %Y') DESC LIMIT 6"
    cursor.execute(history_query, (session['consumerno'],))
    history = cursor.fetchall()

    cursor.execute("SELECT * FROM alerts WHERE consumerno = %s AND is_read = 0", (session['consumerno'],))
    alerts = cursor.fetchall()

    cursor.execute("SELECT SUM(green_points) as total_points FROM customer WHERE consumerno = %s", (session['consumerno'],))
    total_green_points_result = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    total_green_points = total_green_points_result['total_points'] if total_green_points_result else 0

    bill_history_query = "SELECT * FROM customer WHERE consumerno = %s ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%d %M %Y') DESC"
    cursor.execute(bill_history_query, (session['consumerno'],))
    bills = cursor.fetchall()

    cursor.close()
    conn.close()

    history.reverse()
    # Create proper labels with month and year for better display
    chart_labels = [f"{record['month']} {record['year']}" for record in history]
    chart_data = [record['unit_consumed'] for record in history]

    return render_template('customer_dashboard.html',
                           latest_bill=latest_bill,
                           latest_bill_amountgen=latest_bill_amountgen,
                           chart_labels=chart_labels,
                           chart_data=chart_data,
                           alerts=alerts,
                           total_green_points=total_green_points,
                           bills=bills)


# =================================================================
# CUSTOMER: Manual Meter Reading Entry
# =================================================================
@app.route('/customer/manual_meter_entry', methods=['GET', 'POST'])
@login_required(role="customer")
def manual_meter_entry():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    # Get previous reading
    cursor.execute("""
        SELECT id, month, year, unit_consumed FROM customer
        WHERE consumerno=%s
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 1
    """, (session['consumerno'],))
    last_bill = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results

    error = None
    success = None
    new_bill = None

    if request.method == 'POST':
        try:
            new_reading = int(request.form.get('current_reading', '').strip())
            old_reading = int(last_bill['unit_consumed'])
            if new_reading < old_reading:
                error = f"Entered value {new_reading} is less than your previous reading {old_reading}. Please enter a valid value."
            else:
                cursor.execute(
                    "UPDATE customer SET unit_consumed=%s WHERE id=%s",
                    (new_reading, last_bill['id'])
                )
                conn.commit()
                # Calculate the bill immediately
                new_bill_amt = calculate_bill(new_reading)
                success = f"Meter reading updated to {new_reading}. Your current bill is ₹{new_bill_amt}."
                new_bill = new_bill_amt
        except Exception as e:
            error = f"Error processing reading: {str(e)}"

    cursor.close()
    conn.close()
    return render_template('customer_manual_meter_entry.html',
                           last_bill=last_bill,
                           error=error,
                           success=success,
                           new_bill=new_bill)

# =================================================================
# CUSTOMER: AI Meter Image Upload & Reading
# =================================================================
@app.route('/customer/add_meter_reading', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_add_meter_reading():
    """Enhanced meter reading entry with date/time selection and real-time billing"""
    conn = None
    cursor = None
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get customer details
        cursor.execute("SELECT * FROM customer WHERE consumerno = %s ORDER BY id DESC LIMIT 1", (session['consumerno'],))
        customer = cursor.fetchone()
        cursor.fetchall()  # Consume any remaining results
        
        if not customer:
            flash('Customer record not found!', 'danger')
            return redirect(url_for('customer_dashboard'))
        
        # Get latest meter reading - try meter_readings table first, then customer table
        cursor.execute("""
            SELECT current_reading, reading_date, month, year 
            FROM meter_readings 
            WHERE consumerno = %s 
            ORDER BY reading_date DESC 
            LIMIT 1
        """, (session['consumerno'],))
        latest_reading = cursor.fetchone()
        cursor.fetchall()  # Consume any remaining results
        
        # If no meter reading found, use customer table data
        if not latest_reading:
            previous_reading = float(customer.get('current_reading', 0)) if customer.get('current_reading') else 0.0
        else:
            previous_reading = float(latest_reading['current_reading']) if latest_reading['current_reading'] else 0.0
        
        if request.method == 'POST':
            try:
                # Get form data with validation
                reading_type = request.form.get('reading_type', 'manual')
                current_reading_str = request.form.get('current_reading', '').strip()
                reading_date = request.form.get('reading_date', '').strip()
                reading_month = request.form.get('reading_month', '').strip()
                reading_year_str = request.form.get('reading_year', '').strip()
                
                # Validate required fields
                if not all([current_reading_str, reading_date, reading_month, reading_year_str]):
                    flash('All fields are required!', 'danger')
                    return redirect(request.url)
                
                # Convert and validate numeric values
                try:
                    current_reading = float(current_reading_str)
                    reading_year = int(reading_year_str)
                except ValueError:
                    flash('Invalid reading or year format!', 'danger')
                    return redirect(request.url)
                
                # Business validation
                if current_reading <= previous_reading:
                    flash(f'Current reading ({current_reading}) must be greater than previous reading ({previous_reading})', 'danger')
                    return redirect(request.url)
                
                if current_reading > previous_reading + 10000:  # Sanity check
                    flash('Reading seems unusually high. Please verify the reading.', 'warning')
                
                units_consumed = current_reading - previous_reading
                
                # Handle photo upload if reading_type is 'photo'
                image_filename = None
                ocr_confidence = 0
                extraction_method = 'Manual'
                
                if reading_type == 'photo' and 'meter_image' in request.files:
                    file = request.files['meter_image']
                    if file and file.filename and file.filename.rsplit('.', 1)[1].lower() in {'jpg', 'jpeg', 'png'}:
                        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
                        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                        file.save(filepath)
                        
                        # Process with OpenCV (if available)
                        try:
                            ocr_result = extract_meter_reading_opencv(filepath)
                            if ocr_result['success']:
                                ocr_reading = ocr_result['reading']
                                tolerance = abs(current_reading - ocr_reading) / current_reading * 100 if current_reading > 0 else 100
                                
                                if tolerance <= 5:  # 5% tolerance
                                    image_filename = filename
                                    ocr_confidence = ocr_result['confidence']
                                    extraction_method = 'OpenCV'
                                    flash(f'✅ Photo verified! OCR reading: {ocr_reading} (Confidence: {ocr_confidence}%)', 'success')
                                else:
                                    flash(f'⚠️ Photo reading ({ocr_reading}) differs from entered reading ({current_reading}). Using manual entry.', 'warning')
                                    image_filename = filename
                                    extraction_method = 'Manual_Verified'
                            else:
                                flash(f'⚠️ Could not extract reading from photo. Using manual entry.', 'warning')
                                image_filename = filename
                                extraction_method = 'Manual'
                        except Exception as ocr_error:
                            flash('Photo uploaded but OCR processing failed. Using manual entry.', 'warning')
                            image_filename = filename
                            extraction_method = 'Manual'
                
                # Calculate bill amount using enhanced calculation
                tariff_category = customer.get('tariff_category', 'Domestic')
                bill_amount = calculate_enhanced_bill(tariff_category, units_consumed)
                
                # Database transaction
                try:
                    # Insert meter reading
                    cursor.execute("""
                        INSERT INTO meter_readings 
                        (consumerno, meterno, previous_reading, current_reading, reading_date, 
                         month, year, image_filename, ocr_confidence, extraction_method, status, notes)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Confirmed', %s)
                    """, (
                        session['consumerno'], customer['meterno'], previous_reading, current_reading,
                        reading_date, reading_month, reading_year, image_filename, ocr_confidence,
                        extraction_method, f'Customer self-reading via {reading_type}'
                    ))
                    
                    reading_id = cursor.lastrowid
                    
                    # Update customer record
                    cursor.execute("""
                        UPDATE customer SET 
                            previous_reading = %s, current_reading = %s, unit_consumed = %s,
                            reading_date = %s, month = %s, year = %s, amountgen = %s,
                            payment_status = 'Pending', updated_at = CURRENT_TIMESTAMP
                        WHERE consumerno = %s
                    """, (
                        previous_reading, current_reading, units_consumed,
                        reading_date, reading_month, reading_year, bill_amount,
                        session['consumerno']
                    ))
                    
                    # Create alert for high usage (if applicable)
                    if units_consumed > 300:  # High usage threshold
                        cursor.execute("""
                            INSERT INTO alerts (consumerno, alert_type, priority, message)
                            VALUES (%s, 'High Usage', 'Medium', %s)
                        """, (
                            session['consumerno'],
                            f'High consumption detected: {units_consumed} units for {reading_month} {reading_year}'
                        ))
                    
                    conn.commit()
                    
                    flash(f'✅ Meter reading added successfully! Units consumed: {units_consumed}, Bill amount: ₹{bill_amount:.2f}', 'success')
                    return redirect(url_for('customer_dashboard'))
                    
                except Exception as db_error:
                    conn.rollback()
                    flash(f'Error saving meter reading: {str(db_error)}', 'danger')
                    print(f"DEBUG: Database error in customer_add_meter_reading: {str(db_error)}")
                    
            except Exception as form_error:
                flash(f'Error processing form data: {str(form_error)}', 'danger')
                print(f"DEBUG: Form processing error: {str(form_error)}")
        
        return render_template('customer_add_meter_reading.html', 
                             customer=customer, 
                             previous_reading=previous_reading,
                             latest_reading=latest_reading)
                             
    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'danger')
        print(f"DEBUG: General error in customer_add_meter_reading: {str(e)}")
        return redirect(url_for('customer_dashboard'))
        
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@app.route('/customer/upload_meter_image', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_upload_meter_image():
    last_bill = None
    extracted = None
    error = None
    units_consumed = None
    new_bill = None
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT id, current_reading, previous_reading FROM customer
        WHERE consumerno=%s
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 1
    """, (session['consumerno'],))
    last_bill = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    previous_reading = float(last_bill['current_reading']) if last_bill and last_bill['current_reading'] else 0.0

    if request.method == 'POST' and 'image' in request.files:
        file = request.files['image']
        if file and file.filename.rsplit('.', 1)[1].lower() in {'jpg', 'jpeg', 'png'}:
            filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Use OpenCV-based text extraction
            ocr_result = extract_meter_reading_opencv(filepath)
            
            if ocr_result['success']:
                reading = ocr_result['reading']
                extracted = reading
                
                # Safety checks for OCR reading
                if reading < previous_reading:
                    error = f"OpenCV OCR extracted {reading}, which is less than your previous reading ({previous_reading}). Please upload a valid meter photo."
                elif reading > previous_reading + 1000:
                    error = f"OpenCV OCR extracted {reading}, which seems too high compared to your previous reading ({previous_reading}). Please verify the image or enter manually."
                elif reading > 100000:  # Unrealistic meter reading
                    error = f"OpenCV OCR extracted {reading}, which seems unrealistic. Please verify the image or enter manually."
                else:
                    units_consumed = round(reading - previous_reading, 2)
                    
                    # Validate the reading is reasonable
                    if units_consumed > 1000:  # More than 1000 units seems unrealistic for quick upload
                        error = f"OCR extracted reading ({reading}) seems too high. Previous: {previous_reading}, Units: {units_consumed}. Please verify manually."
                    else:
                        # Update only the current customer record for current month
                        cursor.execute("""
                            UPDATE customer SET 
                                current_reading=%s, 
                                unit_consumed=%s, 
                                previous_reading=%s,
                                amountgen=%s,
                                updated_at=CURRENT_TIMESTAMP
                            WHERE consumerno=%s AND month=%s AND year=%s
                        """, (
                            reading, units_consumed, previous_reading, 
                            calculate_enhanced_bill('Domestic', units_consumed),
                            session['consumerno'],
                            datetime.now().strftime('%B'),
                            datetime.now().year
                        ))
                        
                        if cursor.rowcount == 0:
                            # If no current month record, create one
                            cursor.execute("""
                                INSERT INTO customer 
                                (consumerno, meterno, consumername, current_reading, previous_reading, 
                                 unit_consumed, month, year, amountgen, payment_status, tariff_category)
                                SELECT consumerno, meterno, consumername, %s, %s, %s, %s, %s, %s, 'Pending', 
                                       COALESCE(tariff_category, 'Domestic')
                                FROM customer WHERE consumerno=%s LIMIT 1
                            """, (
                                reading, previous_reading, units_consumed,
                                datetime.now().strftime('%B'), datetime.now().year,
                                calculate_enhanced_bill('Domestic', units_consumed),
                                session['consumerno']
                            ))
                        
                        conn.commit()
                        new_bill = calculate_enhanced_bill('Domestic', units_consumed)
                        flash(f'✅ Meter reading extracted successfully: {reading} (Confidence: {ocr_result["confidence"]}%)', 'success')
            else:
                error = f"OpenCV OCR Error: {ocr_result['error']}"
                # Fallback: try the old method as backup
                try:
                    text = extract_text_from_image(filepath)
                    matches = re.findall(r"\d+[.,]?\d*", text)
                    if matches:
                        str_read = matches[0].replace(',', '').replace(' ', '')
                        reading = float(str_read) if '.' in str_read else int(str_read)
                        if 100 <= reading <= 999999:  # Reasonable meter reading range
                            extracted = reading
                            if reading >= previous_reading:
                                units_consumed = round(reading - previous_reading, 2)
                                
                                # Validate the reading is reasonable
                                if units_consumed > 1000:
                                    error = f"Fallback OCR extracted reading ({reading}) seems too high. Previous: {previous_reading}, Units: {units_consumed}. Please verify manually."
                                else:
                                    # Update only current month record
                                    cursor.execute("""
                                        UPDATE customer SET 
                                            current_reading=%s, 
                                            unit_consumed=%s, 
                                            previous_reading=%s,
                                            amountgen=%s,
                                            updated_at=CURRENT_TIMESTAMP
                                        WHERE consumerno=%s AND month=%s AND year=%s
                                    """, (
                                        reading, units_consumed, previous_reading,
                                        calculate_enhanced_bill('Domestic', units_consumed),
                                        session['consumerno'],
                                        datetime.now().strftime('%B'),
                                        datetime.now().year
                                    ))
                                    conn.commit()
                                    new_bill = calculate_enhanced_bill('Domestic', units_consumed)
                                    error = None
                                    flash('⚠️ Fallback OCR successful', 'warning')
                except Exception as fallback_error:
                    error = f"Both OpenCV and fallback OCR failed: {ocr_result['error']}"
    cursor.close()
    conn.close()
    return render_template('customer_upload_meter_image.html',
                           last_bill=last_bill,
                           extracted=extracted,
                           previous_reading=previous_reading,
                           units_consumed=units_consumed,
                           error=error,
                           new_bill=new_bill)
@app.route('/customer/view_bill/<int:reading_id>')
@login_required(role="customer")
def customer_view_bill(reading_id):
    """View generated bill with payment options"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get meter reading and customer details
    cursor.execute("""
        SELECT mr.*, c.consumername, c.tariff_category, c.address, c.email, c.mobileno,
               c.amountgen, c.payment_status, c.connection_status
        FROM meter_readings mr
        JOIN customer c ON mr.consumerno = c.consumerno
        WHERE mr.id = %s AND mr.consumerno = %s
    """, (reading_id, session['consumerno']))
    
    bill_data = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    
    if not bill_data:
        flash('Bill not found!', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    # Get payment history for this bill
    cursor.execute("""
        SELECT * FROM payment_transactions 
        WHERE consumerno = %s 
        ORDER BY payment_date DESC
        LIMIT 5
    """, (session['consumerno'],))
    
    payment_history = cursor.fetchall()
    
    # Calculate bill breakdown
    units = bill_data['units_consumed']
    tariff = bill_data['tariff_category']
    
    bill_breakdown = calculate_bill_breakdown(tariff, units)
    
    cursor.close()
    conn.close()
    
    return render_template('customer_view_bill.html', 
                         bill=bill_data, 
                         payment_history=payment_history,
                         bill_breakdown=bill_breakdown)

@app.route('/customer/pay_bill/<int:reading_id>', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_pay_bill(reading_id):
    """Process bill payment"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get bill details
    cursor.execute("""
        SELECT mr.*, c.consumername, c.amountgen, c.payment_status
        FROM meter_readings mr
        JOIN customer c ON mr.consumerno = c.consumerno
        WHERE mr.id = %s AND mr.consumerno = %s
    """, (reading_id, session['consumerno']))
    
    bill = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    
    if not bill:
        flash('Bill not found!', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        amount = float(request.form.get('amount', bill['amountgen']))
        
        # Generate transaction ID
        transaction_id = generate_transaction_id()
        receipt_number = f"RCP{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        try:
            # Insert payment transaction
            cursor.execute("""
                INSERT INTO payment_transactions 
                (consumerno, amount, payment_method, payment_status, transaction_id, 
                 receipt_number, payment_date, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                session['consumerno'], amount, payment_method, 'Success',
                transaction_id, receipt_number, datetime.now(),
                f'Payment for {bill["month"]} {bill["year"]} bill'
            ))
            
            # Update customer payment status
            new_status = 'Paid' if amount >= bill['amountgen'] else 'Partial'
            cursor.execute("""
                UPDATE customer SET payment_status = %s, updated_at = CURRENT_TIMESTAMP
                WHERE consumerno = %s
            """, (new_status, session['consumerno']))
            
            conn.commit()
            
            flash(f'✅ Payment successful! Transaction ID: {transaction_id}', 'success')
            return redirect(url_for('customer_payment_receipt', transaction_id=transaction_id))
            
        except Exception as e:
            conn.rollback()
            flash(f'Payment failed: {str(e)}', 'danger')
    
    cursor.close()
    conn.close()
    
    return render_template('customer_pay_bill.html', bill=bill)

@app.route('/customer/payment_receipt/<transaction_id>')
@login_required(role="customer")
def customer_payment_receipt(transaction_id):
    """Display payment receipt"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT pt.*, c.consumername, c.address, c.meterno
        FROM payment_transactions pt
        JOIN customer c ON pt.consumerno = c.consumerno
        WHERE pt.transaction_id = %s AND pt.consumerno = %s
    """, (transaction_id, session['consumerno']))
    
    receipt = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    
    cursor.close()
    conn.close()
    
    if not receipt:
        flash('Receipt not found!', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    return render_template('customer_payment_receipt.html', receipt=receipt)

def calculate_bill_breakdown(tariff_category, units):
    """Calculate detailed bill breakdown using config.json rates"""
    # Get rates from config
    meter_rent = app_config['other_charges']['meter_rent']
    service_charge = app_config['other_charges']['service_charge']
    
    category_key = tariff_category.lower()
    if category_key not in app_config['tariff_rates']:
        category_key = 'domestic'  # Default fallback
    
    tariff_config = app_config['tariff_rates'][category_key]
    fixed_charge = tariff_config['fixed_charge']
    slabs = tariff_config['slabs']
    
    breakdown = {
        'energy_charges': [],
        'fixed_charge': fixed_charge,
        'meter_rent': meter_rent,
        'service_charge': service_charge,
        'total_energy': 0,
        'total_amount': 0
    }
    
    for slab in slabs:
        slab_from = slab['from']
        slab_to = slab['to']
        rate = slab['rate']
        
        if units <= slab_from:
            continue
            
        if slab_to is None:  # Last slab (unlimited)
            slab_units = units - slab_from
            slab_name = f"{slab_from}+ units"
        else:
            if units <= slab_to:
                slab_units = units - slab_from
            else:
                slab_units = slab_to - slab_from
            slab_name = f"{slab_from}-{slab_to} units"
        
        if slab_units > 0:
            slab_amount = slab_units * rate
            breakdown['energy_charges'].append({
                'slab': slab_name,
                'units': slab_units,
                'rate': rate,
                'amount': slab_amount
            })
            breakdown['total_energy'] += slab_amount
    
    breakdown['total_amount'] = ceil(
        breakdown['total_energy'] + 
        breakdown['fixed_charge'] + 
        breakdown['meter_rent'] + 
        breakdown['service_charge']
    )
    
    return breakdown

#--------------------------------------------

@app.route('/customer/bill/<int:bill_id>')
@login_required(role="customer")
def view_bill(bill_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM customer WHERE id = %s AND consumerno = %s", (bill_id, session['consumerno']))
    bill = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    cursor.close()
    conn.close()
    if not bill:
        flash("Bill not found or you do not have permission to view it.", 'danger')
        return redirect(url_for('customer_dashboard'))
    return render_template('bill_details.html', bill=bill)

@app.route('/customer/payment_history')
@login_required(role="customer")
def payment_history():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    history_query = "SELECT * FROM customer WHERE consumerno = %s ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC"
    cursor.execute(history_query, (session['consumerno'],))
    bills = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('payment_history.html', bills=bills)

@app.route('/customer/profile', methods=['GET', 'POST'])
@login_required(role="customer")
def profile():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        new_email = request.form['email']
        new_mobileno = request.form['mobileno']
        try:
            update_query = "UPDATE customer SET email = %s, mobileno = %s WHERE consumerno = %s"
            cursor.execute(update_query, (new_email, new_mobileno, session['consumerno']))
            conn.commit()
            flash("Profile updated successfully!", 'success')
        except c.Error as err:
            flash(f"Database error: {err}", 'danger')
        finally:
            cursor.close()
            conn.close()
        return redirect(url_for('profile'))
    cursor.execute("SELECT * FROM customer WHERE consumerno = %s ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC LIMIT 1", (session['consumerno'],))
    customer_data = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    cursor.close()
    conn.close()
    return render_template('profile.html', customer=customer_data)

@app.route('/customer/payment_success/<int:bill_id>')
@login_required(role="customer")
def payment_success(bill_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    update_query = "UPDATE customer SET payment_status = 'Paid' WHERE id = %s AND consumerno = %s"
    cursor.execute(update_query, (bill_id, session['consumerno']))
    conn.commit()
    cursor.close()
    conn.close()
    return render_template('payment_success.html')

@app.route('/customer/estimator', methods=['GET', 'POST'])
@login_required(role="customer")
def estimator():
    appliances = {
        'Air Conditioner (1.5 Ton)': 1500, 'Refrigerator (250L)': 200,
        'LED TV (42 inch)': 80, 'Washing Machine': 500,
        'Ceiling Fan': 75, 'LED Bulb': 9, 'Microwave Oven': 1200,
        'Water Heater (Geyser)': 2000, 'Computer': 150
    }
    if request.method == 'POST':
        total_kwh = 0
        for appliance, watts in appliances.items():
            try:
                hours = float(request.form.get(appliance, 0))
                daily_kwh = (watts * hours) / 1000
                monthly_kwh = daily_kwh * 30
                total_kwh += monthly_kwh
            except (ValueError, TypeError):
                continue
        estimated_bill = calculate_bill(total_kwh)
        return render_template('estimator.html', appliances=appliances, result={'kwh': round(total_kwh), 'bill': estimated_bill})
    return render_template('estimator.html', appliances=appliances, result=None)

# =================================================================
# Main Execution
# =================================================================
if __name__ == '__main__':
    app.run(debug=True)
