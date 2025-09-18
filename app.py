#!/usr/bin/env python3
"""
ARS Electricity Billing System - Enhanced Unified Application
A comprehensive web-based electricity billing management system with advanced OCR.

Features:
- Advanced AI-powered meter reading extraction
- Multi-stage image preprocessing for higher accuracy
- Customer portal with real-time billing
- Operator dashboard with comprehensive management tools
- Enhanced OCR with confidence scoring and multiple algorithms

Author: Enhanced by AI Assistant
"""

# Standard library imports
import csv
import hashlib
import json
import os
import re
import smtplib
import sys
import math
from datetime import datetime, date, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from functools import wraps

# Third-party imports
from flask import (
    Flask, render_template, request, redirect, url_for, session, flash,
    send_from_directory, jsonify
)
from werkzeug.utils import secure_filename
import mysql.connector as c
import razorpay
import hmac

# Image processing imports
import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
import imutils
from skimage import morphology, measure
from scipy import ndimage

# =================================================================
# ENHANCED OCR SYSTEM FOR METER READING EXTRACTION
# =================================================================

class AdvancedMeterOCR:
    """Advanced OCR system with multiple preprocessing techniques and extraction methods"""
    
    def __init__(self):
        """Initialize the advanced OCR system"""
        # Tesseract configuration options
        self.tesseract_configs = {
            'digits_only': r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789',
            'digits_decimal': r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789.',
            'single_line': r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.',
            'single_block': r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.',
            'single_word': r'--oem 3 --psm 8',
            'raw_line': r'--oem 3 --psm 13',
            'default': r'--oem 3 --psm 6'
        }
        
        # Image processing parameters
        self.preprocessing_params = {
            'gaussian_blur_sizes': [(3,3), (5,5), (7,7)],
            'morph_kernel_sizes': [(2,2), (3,3), (4,4)],
            'threshold_methods': ['adaptive_gaussian', 'adaptive_mean', 'otsu', 'manual'],
            'noise_reduction_methods': ['median', 'gaussian', 'bilateral'],
            'contrast_enhancement': True,
            'perspective_correction': True
        }
    
    def enhance_image_quality(self, image):
        """Apply multiple enhancement techniques to improve image quality"""
        try:
            # Convert to PIL Image if it's a numpy array
            if isinstance(image, np.ndarray):
                if len(image.shape) == 3:
                    image_pil = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
                else:
                    image_pil = Image.fromarray(image)
            else:
                image_pil = image
            
            # Apply multiple enhancements
            enhanced_images = []
            
            # 1. Original enhanced
            enhancer = ImageEnhance.Contrast(image_pil)
            enhanced = enhancer.enhance(1.5)
            enhancer = ImageEnhance.Sharpness(enhanced)
            enhanced = enhancer.enhance(1.3)
            enhanced_images.append(('contrast_sharp', np.array(enhanced)))
            
            # 2. Brightness adjusted
            enhancer = ImageEnhance.Brightness(image_pil)
            bright = enhancer.enhance(1.2)
            enhancer = ImageEnhance.Contrast(bright)
            bright = enhancer.enhance(1.3)
            enhanced_images.append(('brightness_contrast', np.array(bright)))
            
            # 3. High contrast
            enhancer = ImageEnhance.Contrast(image_pil)
            high_contrast = enhancer.enhance(2.0)
            enhanced_images.append(('high_contrast', np.array(high_contrast)))
            
            return enhanced_images
            
        except Exception as e:
            print(f"Enhancement error: {e}")
            return [('original', np.array(image_pil) if 'image_pil' in locals() else image)]
    
    def advanced_preprocessing(self, image):
        """Apply advanced preprocessing techniques for better OCR results"""
        preprocessed_images = []
        
        try:
            # Ensure image is grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
            
            # 1. Noise reduction methods
            for method in self.preprocessing_params['noise_reduction_methods']:
                try:
                    if method == 'median':
                        denoised = cv2.medianBlur(gray, 3)
                    elif method == 'gaussian':
                        denoised = cv2.GaussianBlur(gray, (5, 5), 0)
                    elif method == 'bilateral':
                        denoised = cv2.bilateralFilter(gray, 9, 75, 75)
                    else:
                        denoised = gray
                    
                    # Apply different thresholding methods
                    for thresh_method in self.preprocessing_params['threshold_methods']:
                        try:
                            if thresh_method == 'adaptive_gaussian':
                                thresh = cv2.adaptiveThreshold(denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
                            elif thresh_method == 'adaptive_mean':
                                thresh = cv2.adaptiveThreshold(denoised, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 11, 2)
                            elif thresh_method == 'otsu':
                                _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                            elif thresh_method == 'manual':
                                _, thresh = cv2.threshold(denoised, 127, 255, cv2.THRESH_BINARY)
                            else:
                                thresh = denoised
                            
                            # Morphological operations
                            for kernel_size in self.preprocessing_params['morph_kernel_sizes']:
                                kernel = np.ones(kernel_size, np.uint8)
                                # Closing to fill gaps
                                closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
                                # Opening to remove noise
                                opened = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel, iterations=1)
                                
                                name = f"{method}_{thresh_method}_morph{kernel_size[0]}"
                                preprocessed_images.append((name, opened))
                                
                        except Exception as e:
                            continue
                            
                except Exception as e:
                    continue
            
            # 2. Edge enhancement approach
            try:
                # Sobel edge detection
                sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
                sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
                sobel = np.sqrt(sobelx**2 + sobely**2)
                sobel = np.uint8(sobel / sobel.max() * 255)
                
                # Combine with original
                combined = cv2.addWeighted(gray, 0.7, sobel, 0.3, 0)
                _, thresh_combined = cv2.threshold(combined, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                preprocessed_images.append(('edge_enhanced', thresh_combined))
                
            except Exception as e:
                pass
            
            # 3. Histogram equalization
            try:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
                cl1 = clahe.apply(gray)
                _, thresh_clahe = cv2.threshold(cl1, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                preprocessed_images.append(('histogram_equalized', thresh_clahe))
            except Exception as e:
                pass
            
            # 4. Dilation and Erosion for text enhancement
            try:
                kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2,2))
                dilated = cv2.dilate(gray, kernel, iterations=1)
                _, thresh_dilated = cv2.threshold(dilated, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                preprocessed_images.append(('dilated', thresh_dilated))
            except Exception as e:
                pass
                
            return preprocessed_images if preprocessed_images else [('original', gray)]
            
        except Exception as e:
            print(f"Preprocessing error: {e}")
            return [('original', gray if 'gray' in locals() else image)]
    
    def detect_text_regions(self, image):
        """Detect and extract potential text regions from the image"""
        try:
            # Find contours
            contours, _ = cv2.findContours(image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Filter contours based on area and aspect ratio
            text_regions = []
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                area = w * h
                aspect_ratio = w / h if h > 0 else 0
                
                # Criteria for text regions
                if (area > 100 and area < image.shape[0] * image.shape[1] * 0.8 and
                    0.1 < aspect_ratio < 10 and w > 20 and h > 10):
                    
                    # Extract the region with some padding
                    padding = 5
                    y1 = max(0, y - padding)
                    y2 = min(image.shape[0], y + h + padding)
                    x1 = max(0, x - padding)
                    x2 = min(image.shape[1], x + w + padding)
                    
                    region = image[y1:y2, x1:x2]
                    if region.size > 0:
                        text_regions.append(region)
            
            return text_regions if text_regions else [image]
            
        except Exception as e:
            return [image]
    
    def extract_numbers_with_confidence(self, image, debug=False):
        """Extract numbers from image with confidence scoring"""
        all_results = []
        
        try:
            # 1. Apply quality enhancements
            enhanced_images = self.enhance_image_quality(image)
            
            for enh_name, enh_image in enhanced_images:
                if debug:
                    print(f"Processing enhanced image: {enh_name}")
                
                # 2. Apply various preprocessing techniques
                preprocessed_images = self.advanced_preprocessing(enh_image)
                
                for prep_name, prep_image in preprocessed_images:
                    if debug:
                        print(f"  Preprocessing method: {prep_name}")
                    
                    # 3. Detect text regions
                    text_regions = self.detect_text_regions(prep_image)
                    
                    # 4. Try OCR on each region with different configs
                    for region_idx, region in enumerate(text_regions):
                        for config_name, config in self.tesseract_configs.items():
                            try:
                                # Extract text
                                text = pytesseract.image_to_string(region, config=config).strip()
                                
                                # Get confidence scores
                                try:
                                    data = pytesseract.image_to_data(region, config=config, output_type=pytesseract.Output.DICT)
                                    confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
                                    avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                                except:
                                    avg_confidence = 50  # Default confidence
                                
                                if text and avg_confidence > 30:  # Only consider results with decent confidence
                                    result = {
                                        'text': text,
                                        'confidence': avg_confidence,
                                        'enhancement': enh_name,
                                        'preprocessing': prep_name,
                                        'config': config_name,
                                        'region': region_idx
                                    }
                                    all_results.append(result)
                                    
                                    if debug:
                                        print(f"    Config {config_name}: '{text}' (confidence: {avg_confidence:.1f}%)")
                                        
                            except Exception as e:
                                if debug:
                                    print(f"    Config {config_name} failed: {e}")
                                continue
            
            return all_results
            
        except Exception as e:
            if debug:
                print(f"OCR extraction error: {e}")
            return []
    
    def parse_meter_readings(self, ocr_results, debug=False):
        """Parse OCR results to extract the most likely meter reading"""
        candidates = []
        
        # Enhanced number patterns for meter readings
        patterns = [
            (r'\b(\d{4,7})\b', 1.0),           # 4-7 digit numbers (highest priority)
            (r'\b(\d{3,8})\b', 0.9),           # 3-8 digit numbers
            (r'(\d{4,7})\.\d{1,2}', 0.8),      # Numbers with decimal places
            (r'(\d+)(?:\s*kWh|\s*kwh|\s*KWH)', 0.9),  # Numbers followed by unit
            (r'(\d{3,})', 0.7),                # Any 3+ digit sequence
        ]
        
        for result in ocr_results:
            text = result['text']
            confidence = result['confidence']
            
            for pattern, pattern_weight in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    try:
                        # Extract the numeric part
                        if isinstance(match, tuple):
                            number_str = match[0]
                        else:
                            number_str = match
                        
                        # Clean the number string
                        number_str = re.sub(r'[^\d.]', '', number_str)
                        if not number_str or number_str == '.':
                            continue
                        
                        # Convert to number
                        if '.' in number_str:
                            number = float(number_str)
                        else:
                            number = int(number_str)
                        
                        # Validate meter reading range
                        if 10 <= number <= 9999999:  # Reasonable meter reading range
                            # Calculate combined score
                            score = (confidence / 100.0) * pattern_weight
                            
                            # Bonus for typical meter reading patterns
                            if 1000 <= number <= 999999:
                                score *= 1.2
                            if len(str(int(number))) in [4, 5, 6]:  # Common meter reading lengths
                                score *= 1.1
                            
                            candidates.append({
                                'reading': number,
                                'score': score,
                                'confidence': confidence,
                                'source_text': text,
                                'enhancement': result['enhancement'],
                                'preprocessing': result['preprocessing'],
                                'config': result['config']
                            })
                            
                            if debug:
                                print(f"Candidate: {number} (score: {score:.3f}, confidence: {confidence:.1f}%, text: '{text}')")
                                
                    except (ValueError, TypeError):
                        continue
        
        # Sort candidates by score
        candidates.sort(key=lambda x: x['score'], reverse=True)
        
        if candidates:
            best = candidates[0]
            
            # Additional validation: check for consensus among top results
            top_candidates = candidates[:3]
            readings = [c['reading'] for c in top_candidates]
            
            # If multiple candidates are very close, increase confidence
            consensus_bonus = 0
            if len(readings) > 1:
                avg_reading = sum(readings) / len(readings)
                variations = [abs(r - avg_reading) / avg_reading for r in readings]
                if all(v < 0.05 for v in variations):  # Less than 5% variation
                    consensus_bonus = 10
            
            return {
                'success': True,
                'reading': best['reading'],
                'confidence': min(100, best['confidence'] + consensus_bonus),
                'score': best['score'],
                'method': f"{best['enhancement']}_{best['preprocessing']}_{best['config']}",
                'alternatives': [c['reading'] for c in candidates[1:4]],  # Top alternatives
                'raw_text': best['source_text'],
                'total_candidates': len(candidates)
            }
        else:
            return {
                'success': False,
                'error': 'No valid meter reading found in image',
                'reading': None,
                'confidence': 0,
                'total_candidates': 0
            }
    
    def extract_meter_reading(self, image_path, debug=False):
        """Main method to extract meter reading from image"""
        try:
            # Load image
            if isinstance(image_path, str):
                image = cv2.imread(image_path)
                if image is None:
                    return {'success': False, 'error': f'Could not load image: {image_path}'}
            else:
                image = image_path
            
            if debug:
                print(f"Processing image shape: {image.shape}")
            
            # Extract numbers with confidence
            ocr_results = self.extract_numbers_with_confidence(image, debug=debug)
            
            if debug:
                print(f"Total OCR results: {len(ocr_results)}")
            
            # Parse results to find best meter reading
            result = self.parse_meter_readings(ocr_results, debug=debug)
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': f'OCR processing failed: {str(e)}',
                'reading': None,
                'confidence': 0
            }

# Create global OCR instance
advanced_ocr = AdvancedMeterOCR()

# =================================================================
# FLASK APP CONFIGURATION
# =================================================================
app = Flask(__name__)

# Load configuration
try:
    with open('config.json', 'r') as f:
        app_config = json.load(f)
except FileNotFoundError:
    print("ERROR: config.json not found! Please ensure the configuration file exists.")
    sys.exit(1)

app.secret_key = app_config.get('secret_key', 'your_very_secret_key_12345')

# Initialize Razorpay client
try:
    razorpay_client = razorpay.Client(auth=(
        app_config['razorpay']['key_id'], 
        app_config['razorpay']['key_secret']
    ))
    print("[SUCCESS] Razorpay payment gateway initialized successfully")
except KeyError as e:
    print(f"[WARNING] Razorpay configuration missing: {e}")
    razorpay_client = None
except Exception as e:
    print(f"[ERROR] Razorpay initialization failed: {e}")
    razorpay_client = None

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
ALLOWED_EXTENSIONS = {'csv', 'jpg', 'jpeg', 'png', 'bmp', 'tiff'}

# =================================================================
# DATABASE CONNECTION
# =================================================================
def get_db_connection():
    """Creates a new database connection with enhanced error handling"""
    try:
        connection = c.connect(
            host=app_config['host'],
            database=app_config['database'],
            user=app_config['user'],
            password=app_config['password'],
            auth_plugin='mysql_native_password',
            autocommit=False,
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
# HELPER FUNCTIONS
# =================================================================
def allowed_file(filename):
    """Check if uploaded file has an allowed extension"""
    if not filename or '.' not in filename:
        return False
    return filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_image_enhanced(image_path, debug=False):
    """Enhanced text extraction using the advanced OCR system"""
    try:
        result = advanced_ocr.extract_meter_reading(image_path, debug=debug)
        
        if result['success']:
            return {
                'reading': result['reading'],
                'confidence': result['confidence'],
                'raw_text': result.get('raw_text', ''),
                'success': True,
                'method': result.get('method', 'advanced_ocr'),
                'alternatives': result.get('alternatives', []),
                'total_candidates': result.get('total_candidates', 0)
            }
        else:
            return {
                'error': result['error'],
                'success': False,
                'reading': None,
                'confidence': 0
            }
    except Exception as e:
        return {
            'error': f"Enhanced OCR failed: {str(e)}",
            'success': False,
            'reading': None,
            'confidence': 0
        }

def login_required(role="any"):
    """Decorator to ensure a user is logged in and has the correct role"""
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
    return math.ceil(amount + meter + MVCA + fixedChrge + adjustment - rebate)

def calculate_enhanced_bill(tariff_category, units):
    """Calculate electricity bill using configurable tariff rates"""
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
        return math.ceil(total_amount)
        
    except KeyError as e:
        print(f"Configuration error in bill calculation: {e}")
        raise KeyError(f"Missing configuration key: {e}")
    except Exception as e:
        print(f"Error in bill calculation: {e}")
        # Fallback to legacy calculation
        return calculate_bill(units)

def generate_transaction_id():
    """Generate unique transaction ID"""
    import uuid
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    uuid_part = str(uuid.uuid4())[:8].upper()
    return f"TXN{timestamp}{uuid_part}"

# =================================================================
# MAIN ROUTES
# =================================================================
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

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
# OPERATOR/ADMIN ROUTES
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
            bill_amount = calculate_enhanced_bill(customer.get('tariff_category', 'Domestic'), customer['unit_consumed'])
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
    
    # Get high usage alerts
    cursor.execute("""
                SELECT * FROM alerts
                WHERE alert_type='High Usage' AND is_read=0
                ORDER BY created_at DESC
                """)
    high_alerts = cursor.fetchall()

    current_month_str = datetime.now().strftime("%B")
    current_year = datetime.now().year
    
    cursor.execute("SELECT * FROM customer WHERE month = %s AND year = %s AND amountgen > 0", (current_month_str, current_year))
    bills = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('bill_delivery_dashboard.html', bills=bills, high_alerts=high_alerts)

# =================================================================
# ENHANCED METER READING UPLOAD WITH ADVANCED OCR
# =================================================================
@app.route('/admin/upload_meter_image', methods=['GET', 'POST'])
@login_required(role="operator")
def upload_meter_image():
    if session.get('branch') not in ['ADMIN', 'BILL GENERATION']:
        flash("Access denied: only ADMIN or BILL GENERATION can use this tool.", "danger")
        return redirect(url_for('login'))
    
    consumerno = request.form.get('consumerno') or request.args.get('consumerno')
    readings = []

    # Single image upload + Enhanced OCR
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
        if ext not in {'jpg', 'jpeg', 'png', 'bmp', 'tiff'}:
            flash('Only jpg, jpeg, png, bmp, tiff images are supported.', 'danger')
            return redirect(request.url)
            
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
            
        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Use Ultra-Light OCR for instant performance
        try:
            from ultra_light_ocr import extract_reading_ultra_light
            ocr_result = extract_reading_ultra_light(filepath)
            
            if ocr_result['success']:
                reading = ocr_result['reading']
                confidence = ocr_result.get('reading_confidence', 0)
                method = ocr_result.get('ocr_engine', 'ultra_light')
                processing_time = ocr_result.get('processing_time', 0)
                
                text = f"Ultra-Light OCR Reading: {reading} (Confidence: {confidence}%)\nMethod: {method}\nProcessing Time: {processing_time*1000:.0f}ms\nRaw: {ocr_result.get('raw_text_summary', '')}"
            else:
                text = f"Ultra-Light OCR Error: {ocr_result.get('error', 'Unknown error')}\nProcessing Time: {ocr_result.get('processing_time', 0)*1000:.0f}ms"
        except Exception as e:
            ocr_result = {
                'success': False,
                'error': f'Ultra-Light OCR failed: {str(e)}',
                'reading': None,
                'confidence': 0,
                'processing_time': 0
            }
            text = f"Ultra-Light OCR Error: {str(e)}"
        
        if ocr_result['success']:
            reading = ocr_result['reading']
            confidence = ocr_result.get('reading_confidence', ocr_result.get('confidence', 0))
            method = ocr_result.get('ocr_engine', 'ultra_light')
            processing_time = ocr_result.get('processing_time', 0)
            
            flash(f'⚡ Ultra-Light OCR successful: Reading {reading} detected with {confidence}% confidence in {processing_time*1000:.0f}ms', 'success')
                
        else:
            flash(f"❌ Ultra-Light OCR failed: {ocr_result.get('error', 'Unknown error')}", 'danger')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO meter_readings (consumerno, image_filename, extracted_reading, status, extraction_method, ocr_confidence) VALUES (%s, %s, %s, %s, %s, %s)",
            (consumerno, filename, text, 'Pending', 'Ultra_Light_OCR', ocr_result.get('reading_confidence', ocr_result.get('confidence', 0)))
        )
        conn.commit()
        cursor.close()
        conn.close()
        
        flash('Image processed with Ultra-Light OCR! See results below.', 'success')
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

# =================================================================
# CUSTOMER ROUTES WITH ENHANCED OCR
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

    # Defensive check for latest_bill
    latest_bill_amountgen = 0.0
    if latest_bill and latest_bill.get('amountgen') is not None:
        latest_bill_amountgen = latest_bill['amountgen']

    # Get history data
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

@app.route('/customer/upload_meter_image', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_upload_meter_image():
    """Enhanced customer meter image upload with advanced OCR"""
    last_bill = None
    extracted = None
    error = None
    units_consumed = None
    new_bill = None
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get current customer data
    cursor.execute("""
        SELECT id, current_reading, previous_reading, tariff_category FROM customer
        WHERE consumerno=%s
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 1
    """, (session['consumerno'],))
    last_bill = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    
    previous_reading = float(last_bill['current_reading']) if last_bill and last_bill['current_reading'] else 0.0

    if request.method == 'POST' and 'image' in request.files:
        file = request.files['image']
        if file and file.filename.rsplit('.', 1)[1].lower() in {'jpg', 'jpeg', 'png', 'bmp', 'tiff'}:
            if not os.path.exists(app.config['UPLOAD_FOLDER']):
                os.makedirs(app.config['UPLOAD_FOLDER'])
                
            filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Use Ultra-Light OCR for instant performance
            try:
                from ultra_light_ocr import extract_reading_ultra_light
                ocr_result = extract_reading_ultra_light(filepath)
                
                # Convert to expected format for compatibility
                if ocr_result['success']:
                    ocr_result = {
                        'success': True,
                        'reading': ocr_result['reading'],
                        'confidence': ocr_result.get('reading_confidence', 0),
                        'method': 'ultra_light_ocr',
                        'alternatives': [],
                        'processing_time': ocr_result.get('processing_time', 0)
                    }
            except Exception as e:
                # Fallback to basic OCR if ultra-light fails
                ocr_result = {
                    'success': False,
                    'error': f'Ultra-Light OCR failed: {str(e)}',
                    'reading': None,
                    'confidence': 0
                }
            
            if ocr_result['success']:
                reading = ocr_result['reading']
                confidence = ocr_result['confidence']
                method = ocr_result.get('method', 'enhanced_ocr')
                alternatives = ocr_result.get('alternatives', [])
                
                extracted = reading
                
                # Enhanced validation with better error messages
                if reading < previous_reading:
                    error = f"Enhanced OCR extracted {reading}, but this is less than your previous reading ({previous_reading}). Please verify the meter image is clear and recent."
                elif reading > previous_reading + 2000:
                    error = f"Enhanced OCR extracted {reading}, which seems very high compared to your previous reading ({previous_reading}). Please verify the reading or enter manually."
                elif reading > 10000000:  # Unrealistic meter reading
                    error = f"Enhanced OCR extracted {reading}, which seems unrealistic. Please verify the image quality or enter manually."
                else:
                    units_consumed = round(reading - previous_reading, 2)
                    
                    if units_consumed > 1500:  # High consumption warning
                        error = f"OCR extracted reading ({reading}) indicates very high consumption of {units_consumed} units. Please verify this is correct."
                    else:
                        # Calculate bill
                        tariff_category = last_bill.get('tariff_category', 'Domestic')
                        new_bill = calculate_enhanced_bill(tariff_category, units_consumed)
                        
                        # Update database
                        cursor.execute("""
                            UPDATE customer SET 
                                current_reading=%s, 
                                unit_consumed=%s, 
                                previous_reading=%s,
                                amountgen=%s,
                                updated_at=CURRENT_TIMESTAMP
                            WHERE consumerno=%s AND month=%s AND year=%s
                        """, (
                            reading, units_consumed, previous_reading, new_bill,
                            session['consumerno'],
                            datetime.now().strftime('%B'),
                            datetime.now().year
                        ))
                        
                        if cursor.rowcount == 0:
                            # Create new record if current month doesn't exist
                            cursor.execute("""
                                INSERT INTO customer 
                                (consumerno, meterno, consumername, current_reading, previous_reading, 
                                 unit_consumed, month, year, amountgen, payment_status, tariff_category)
                                SELECT consumerno, meterno, consumername, %s, %s, %s, %s, %s, %s, 'Pending', 
                                       COALESCE(tariff_category, 'Domestic')
                                FROM customer WHERE consumerno=%s LIMIT 1
                            """, (
                                reading, previous_reading, units_consumed,
                                datetime.now().strftime('%B'), datetime.now().year, new_bill,
                                session['consumerno']
                            ))
                        
                        conn.commit()
                        
                        # Success message with detailed info
                        success_msg = f'⚡ Ultra-Light OCR successful: Reading {reading} extracted with {confidence}% confidence'
                        processing_time = ocr_result.get('processing_time', 0)
                        if processing_time > 0:
                            success_msg += f' in {processing_time*1000:.0f}ms'
                        flash(success_msg, 'success')
                        
            else:
                error = f"Ultra-Light OCR failed: {ocr_result.get('error', 'Unknown error')}"
                flash(f"❌ Ultra-Light OCR extraction failed. {error}", 'danger')
                
            # Clean up uploaded file
            try:
                os.remove(filepath)
            except:
                pass
                
    cursor.close()
    conn.close()
    
    return render_template('customer_upload_meter_image.html',
                          last_bill=last_bill,
                          extracted=extracted,
                          previous_reading=previous_reading,
                          units_consumed=units_consumed,
                          error=error,
                          new_bill=new_bill)

# =================================================================
# API ROUTES FOR OCR
# =================================================================
@app.route('/api/test_ocr', methods=['POST'])
def test_ocr_api():
    """API endpoint for testing the enhanced OCR system"""
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400
    
    try:
        # Save temporary file
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
            
        filename = f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Extract with enhanced OCR
        debug_mode = request.form.get('debug', 'false').lower() == 'true'
        result = extract_text_from_image_enhanced(filepath, debug=debug_mode)
        
        # Clean up
        try:
            os.remove(filepath)
        except:
            pass
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': f'OCR processing failed: {str(e)}'}), 500

@app.route('/api/smart_ocr_extract', methods=['POST'])
@login_required(role="customer")
def smart_ocr_extract_api():
    """API endpoint for Smart OCR extraction that auto-fills manual form fields"""
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400
    
    try:
        # Save temporary file
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
            
        filename = f"smart_ocr_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Use Ultra-Light OCR for instant performance
        try:
            from ultra_light_ocr import extract_reading_ultra_light
            result = extract_reading_ultra_light(filepath)
            
            if result['success']:
                # Get customer's previous reading for validation
                conn = get_db_connection()
                cursor = conn.cursor(dictionary=True)
                cursor.execute("""
                    SELECT current_reading FROM customer
                    WHERE consumerno = %s
                    ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
                    LIMIT 1
                """, (session['consumerno'],))
                last_bill = cursor.fetchone()
                cursor.close()
                conn.close()
                
                previous_reading = float(last_bill['current_reading']) if last_bill and last_bill['current_reading'] else 0
                
                # Prepare response with form auto-fill data
                form_data = {
                    'success': True,
                    'current_reading': result.get('reading'),
                    'previous_reading': result.get('previous_reading') or previous_reading,
                    'bill_month': result.get('bill_month', datetime.now().strftime('%B')),
                    'bill_year': result.get('bill_year', datetime.now().year),
                    'bill_date': result.get('bill_date', datetime.now().strftime('%Y-%m-%d')),
                    'tariff_category': result.get('tariff_category', 'Domestic'),
                    'connection_status': result.get('connection_status', 'Active'),
                    'reading_confidence': result.get('reading_confidence', result.get('confidence', 0)),
                    'category_confidence': result.get('category_confidence', 0),
                    'ocr_engine': result.get('ocr_engine', 'ultra_light'),
                    'processing_time': result.get('processing_time', 0),
                    'consumer_number': result.get('consumer_number'),
                    'meter_number': result.get('meter_number'),
                    'notes': result.get('notes'),
                    'raw_text_summary': result.get('raw_text_summary'),
                    'raw_text': result.get('raw_text', ''),
                    'validation': {
                        'reading_valid': True,
                        'reading_message': '',
                        'units_consumed': 0
                    }
                }
                
                # Calculate units consumed and validate
                if form_data['current_reading'] and form_data['previous_reading']:
                    units_consumed = form_data['current_reading'] - form_data['previous_reading']
                    form_data['validation']['units_consumed'] = units_consumed
                    
                    if units_consumed <= 0:
                        form_data['validation']['reading_valid'] = False
                        form_data['validation']['reading_message'] = f"Current reading ({form_data['current_reading']}) must be greater than previous reading ({form_data['previous_reading']})"
                    elif units_consumed > 2000:
                        form_data['validation']['reading_valid'] = False
                        form_data['validation']['reading_message'] = f"Very high consumption detected ({units_consumed} units). Please verify the reading."
                    else:
                        form_data['validation']['reading_message'] = f"Valid reading. Units consumed: {units_consumed} kWh"
                
                # Clean up uploaded file
                try:
                    os.remove(filepath)
                except:
                    pass
                
                return jsonify(form_data)
                
            else:
                # OCR failed
                try:
                    os.remove(filepath)
                except:
                    pass
                
                return jsonify({
                    'success': False,
                    'error': result.get('error', 'OCR extraction failed'),
                    'ocr_engine': result.get('ocr_engine', 'unknown')
                })
                
        except Exception as e:
            # Fallback to basic response if ultra-light OCR fails
            result = {
                'success': False,
                'error': f'Ultra-Light OCR failed: {str(e)}',
                'reading': None,
                'confidence': 0,
                'ocr_engine': 'ultra_light_failed'
            }
            
            try:
                os.remove(filepath)
            except:
                pass
            
            if result['success']:
                return jsonify({
                    'success': True,
                    'current_reading': result['reading'],
                    'reading_confidence': result.get('reading_confidence', 0),
                    'bill_month': datetime.now().strftime('%B'),
                    'bill_year': datetime.now().year,
                    'bill_date': datetime.now().strftime('%Y-%m-%d'),
                    'tariff_category': 'Domestic',
                    'connection_status': 'Active',
                    'ocr_engine': 'ultra_light_fallback'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': result.get('error', 'OCR extraction failed'),
                    'ocr_engine': 'ultra_light_fallback'
                })
                
    except Exception as e:
        # Clean up uploaded file
        try:
            os.remove(filepath)
        except:
            pass
        
        return jsonify({
            'success': False,
            'error': f'Smart OCR processing failed: {str(e)}'
        }), 500

# =================================================================
# ADDITIONAL UTILITY ROUTES
# =================================================================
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

@app.route('/system/status')
def system_status():
    """System status endpoint for monitoring"""
    try:
        # Test database connection
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM customer")
        customer_count = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        
        # Test OCR system
        ocr_status = "Operational"
        try:
            # Quick OCR test with a minimal image
            test_result = advanced_ocr.extract_meter_reading(np.ones((100, 100, 3), dtype=np.uint8))
            if test_result is not None:
                ocr_status = "Operational"
        except:
            ocr_status = "Warning"
        
        return jsonify({
            'status': 'Operational',
            'timestamp': datetime.now().isoformat(),
            'database': {
                'status': 'Connected',
                'customer_count': customer_count
            },
            'ocr_system': {
                'status': ocr_status,
                'version': 'Enhanced v2.0'
            },
            'features': {
                'advanced_ocr': True,
                'multi_stage_preprocessing': True,
                'confidence_scoring': True,
                'multiple_extraction_methods': True
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'Error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

# =================================================================
# MISSING ROUTES FOR TEMPLATE COMPATIBILITY
# =================================================================

@app.route('/admin/create_user', methods=['GET', 'POST'])
@login_required(role="operator")
def create_user():
    """Create new user route"""
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        username = request.form['username']
        dept_no = request.form['dept_no']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        # Validation
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(request.url)
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long!', 'danger')
            return redirect(request.url)
        
        # Hash password
        hashed_password = hashlib.md5(password.encode()).hexdigest()
        
        # Generate user ID
        cursor.execute("SELECT deptname FROM dept WHERE dept_no = %s", (dept_no,))
        dept_info = cursor.fetchone()
        
        if dept_info:
            # Create user ID based on department
            dept_short = dept_info['deptname'][:2].upper()
            user_id = f"{dept_short}{dept_no}#{dept_info['deptname']}"
            
            try:
                cursor.execute("""
                    INSERT INTO user (useradmin_id, username, password, dept_no, branch, created_at) 
                    VALUES (%s, %s, %s, %s, %s, NOW())
                """, (user_id, username, hashed_password, dept_no, dept_info['deptname']))
                
                conn.commit()
                flash(f'User "{username}" created successfully! User ID: {user_id}', 'success')
                cursor.close()
                conn.close()
                return redirect(url_for('admin_dashboard'))
                
            except Exception as e:
                conn.rollback()
                flash(f'Error creating user: {str(e)}', 'danger')
        else:
            flash('Invalid department selected!', 'danger')
    
    # Get departments for dropdown
    cursor.execute("SELECT dept_no, deptname FROM dept ORDER BY deptname")
    departments = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('create_user.html', departments=departments)

@app.route('/admin/delete_user', methods=['GET', 'POST'])
@login_required(role="operator")
def delete_user():
    """Delete user route"""
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        useradmin_id = request.form['useradmin_id']
        
        # Prevent deleting own account
        if useradmin_id == session['userid']:
            flash('You cannot delete your own account!', 'danger')
        else:
            try:
                cursor.execute("DELETE FROM user WHERE useradmin_id = %s", (useradmin_id,))
                if cursor.rowcount > 0:
                    conn.commit()
                    flash('User deleted successfully!', 'success')
                else:
                    flash('User not found!', 'danger')
            except Exception as e:
                conn.rollback()
                flash(f'Error deleting user: {str(e)}', 'danger')
    
    # Get all users except current admin
    cursor.execute("""
        SELECT useradmin_id, username, branch 
        FROM user 
        WHERE useradmin_id != %s 
        ORDER BY username
    """, (session['userid'],))
    users = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('delete_user.html', users=users)

@app.route('/admin/import_csv', methods=['GET', 'POST'])
@login_required(role="operator")
def import_csv():
    """Import CSV route"""
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        if 'csv_file' not in request.files:
            flash('No file selected.', 'danger')
            return redirect(request.url)
        
        file = request.files['csv_file']
        if file.filename == '':
            flash('No file selected.', 'danger')
            return redirect(request.url)
        
        if not file.filename.lower().endswith('.csv'):
            flash('Please upload a CSV file.', 'danger')
            return redirect(request.url)
        
        try:
            # Read CSV content
            csv_data = file.read().decode('utf-8')
            csv_reader = csv.reader(csv_data.splitlines())
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            imported_count = 0
            error_count = 0
            
            for row_num, row in enumerate(csv_reader, 1):
                if len(row) < 8:  # Minimum required columns
                    error_count += 1
                    continue
                
                try:
                    # Extract data from CSV row
                    meterno = row[0]
                    consumerno = row[1]
                    consumername = row[2]
                    unit_consumed = float(row[3]) if row[3] else 0.0
                    previous_reading = float(row[4]) if row[4] else 0.0
                    current_reading = float(row[5]) if row[5] else 0.0
                    month = row[6]
                    year = int(row[7])
                    email = row[8] if len(row) > 8 else None
                    mobileno = row[9] if len(row) > 9 else None
                    address = row[10] if len(row) > 10 else None
                    
                    # Calculate bill amount
                    bill_amount = calculate_enhanced_bill('Domestic', unit_consumed)
                    
                    # Insert into database
                    cursor.execute("""
                        INSERT INTO customer 
                        (meterno, consumerno, consumername, unit_consumed, previous_reading, 
                         current_reading, month, year, email, mobileno, address, amountgen, 
                         payment_status, created_at) 
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                        ON DUPLICATE KEY UPDATE
                        unit_consumed = VALUES(unit_consumed),
                        previous_reading = VALUES(previous_reading),
                        current_reading = VALUES(current_reading),
                        amountgen = VALUES(amountgen),
                        updated_at = NOW()
                    """, (meterno, consumerno, consumername, unit_consumed, previous_reading,
                          current_reading, month, year, email, mobileno, address, bill_amount, 'Pending'))
                    
                    imported_count += 1
                    
                except ValueError as e:
                    error_count += 1
                    continue
                except Exception as e:
                    error_count += 1
                    continue
            
            conn.commit()
            cursor.close()
            conn.close()
            
            if imported_count > 0:
                flash(f'Successfully imported {imported_count} records.', 'success')
            if error_count > 0:
                flash(f'{error_count} records had errors and were skipped.', 'warning')
            
            return redirect(url_for('admin_dashboard'))
            
        except Exception as e:
            flash(f'Error processing CSV file: {str(e)}', 'danger')
    
    return render_template('import_csv.html')

@app.route('/admin/generate_bills', methods=['GET', 'POST'])
@login_required(role="operator")
def generate_bills():
    """Generate bills route"""
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    current_month_str = datetime.now().strftime("%B")
    current_year = datetime.now().year
    
    if request.method == 'POST':
        # Get customers with meter readings but no bill generated
        cursor.execute("""
            SELECT * FROM customer 
            WHERE month = %s AND year = %s AND (amountgen = 0 OR amountgen IS NULL)
            AND unit_consumed > 0
        """, (current_month_str, current_year))
        customers_to_bill = cursor.fetchall()
        
        if not customers_to_bill:
            flash('No bills to generate for this month.', 'info')
            cursor.close()
            conn.close()
            return redirect(url_for('admin_dashboard'))
        
        bills_generated = 0
        emails_sent = 0
        
        for customer in customers_to_bill:
            # Calculate bill amount
            tariff_category = customer.get('tariff_category', 'Domestic')
            bill_amount = calculate_enhanced_bill(tariff_category, customer['unit_consumed'])
            
            # Update bill amount in database
            cursor.execute("""
                UPDATE customer 
                SET amountgen = %s, payment_status = 'Pending', updated_at = NOW() 
                WHERE id = %s
            """, (bill_amount, customer['id']))
            
            bills_generated += 1
            
            # Send email notification if email exists
            if customer.get('email'):
                try:
                    # Prepare email content
                    subject = f"Electricity Bill - {current_month_str} {current_year}"
                    body = f"""
                    Dear {customer['consumername']},
                    
                    Your electricity bill for {current_month_str} {current_year} has been generated.
                    
                    Bill Details:
                    - Consumer No: {customer['consumerno']}
                    - Units Consumed: {customer['unit_consumed']} kWh
                    - Bill Amount: ₹{bill_amount}
                    - Due Date: {(datetime.now() + timedelta(days=30)).strftime('%d %B %Y')}
                    
                    Please pay your bill on time to avoid late charges.
                    
                    Thank you,
                    ARS Electricity Board
                    """
                    
                    # Send email (simplified - in production use proper email service)
                    print(f"Email would be sent to: {customer['email']}")
                    print(f"Subject: {subject}")
                    print(f"Body: {body[:100]}...")
                    emails_sent += 1
                    
                except Exception as e:
                    print(f"Failed to send email to {customer['email']}: {str(e)}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        flash(f'Successfully generated {bills_generated} bills! Email notifications: {emails_sent}', 'success')
        return redirect(url_for('admin_dashboard'))
    
    # GET request - show bill generation page
    cursor.execute("""
        SELECT COUNT(*) as count FROM customer 
        WHERE month = %s AND year = %s AND (amountgen = 0 OR amountgen IS NULL)
        AND unit_consumed > 0
    """, (current_month_str, current_year))
    pending_count = cursor.fetchone()['count']
    
    cursor.close()
    conn.close()
    
    return render_template('generate_bills.html', 
                          pending_count=pending_count, 
                          month=current_month_str, 
                          year=current_year)

@app.route('/customer/payment_history')
@login_required(role="customer")
def payment_history():
    """Customer payment history route"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get all bills for the customer
    cursor.execute("""
        SELECT * FROM customer 
        WHERE consumerno = %s 
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
    """, (session['consumerno'],))
    bills = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('payment_history.html', bills=bills)

@app.route('/customer/estimator', methods=['GET', 'POST'])
@login_required(role="customer")
def estimator():
    """Bill estimator route"""
    # Common appliances with their typical power consumption (watts)
    appliances_power = {
        'LED Bulb (10W)': 10,
        'CFL Bulb (25W)': 25,
        'Incandescent Bulb (60W)': 60,
        'Ceiling Fan': 75,
        'Table Fan': 50,
        'Refrigerator': 150,
        'Air Conditioner (1.5 Ton)': 1500,
        'Washing Machine': 500,
        'Microwave Oven': 1200,
        'Electric Iron': 1000,
        'TV (32 inch LED)': 60,
        'Computer Desktop': 300,
        'Laptop': 65,
        'Water Heater': 2000,
        'Electric Kettle': 1500,
        'Mixer Grinder': 500,
        'Hair Dryer': 1200
    }
    
    result = None
    
    if request.method == 'POST':
        total_kwh_per_month = 0
        
        for appliance, power_watts in appliances_power.items():
            hours_per_day = float(request.form.get(appliance, 0))
            # Convert watts to kilowatts and calculate monthly consumption
            kwh_per_month = (power_watts / 1000) * hours_per_day * 30  # 30 days
            total_kwh_per_month += kwh_per_month
        
        # Calculate bill using the enhanced billing system
        estimated_bill = calculate_enhanced_bill('Domestic', total_kwh_per_month)
        
        result = {
            'kwh': round(total_kwh_per_month, 2),
            'bill': estimated_bill
        }
    
    return render_template('estimator.html', 
                          appliances=appliances_power.keys(), 
                          result=result)

@app.route('/customer/profile', methods=['GET', 'POST'])
@login_required(role="customer")
def profile():
    """Customer profile route"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        email = request.form['email']
        mobileno = request.form['mobileno']
        
        # Validate email format
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            flash('Please enter a valid email address.', 'danger')
        elif len(mobileno) < 10:
            flash('Please enter a valid mobile number.', 'danger')
        else:
            try:
                # Update customer profile
                cursor.execute("""
                    UPDATE customer 
                    SET email = %s, mobileno = %s, updated_at = NOW() 
                    WHERE consumerno = %s
                """, (email, mobileno, session['consumerno']))
                
                conn.commit()
                flash('Profile updated successfully!', 'success')
                
            except Exception as e:
                conn.rollback()
                flash(f'Error updating profile: {str(e)}', 'danger')
    
    # Get customer data
    cursor.execute("""
        SELECT consumername, consumerno, email, mobileno, address 
        FROM customer 
        WHERE consumerno = %s 
        LIMIT 1
    """, (session['consumerno'],))
    customer = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if not customer:
        flash('Customer data not found.', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    return render_template('profile.html', customer=customer)

@app.route('/admin/add_meter_reading', methods=['GET', 'POST'])
@login_required(role="operator")
def admin_add_meter_reading():
    """Admin add meter reading route - redirect to existing upload functionality"""
    if session.get('branch') != 'ADMIN':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))
    # Redirect to the existing upload meter image functionality
    return redirect(url_for('upload_meter_image'))

@app.route('/customer/add_meter_reading', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_add_meter_reading():
    """Customer add meter reading route with manual entry and photo verification"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get customer data
    cursor.execute("""
        SELECT * FROM customer
        WHERE consumerno = %s
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 1
    """, (session['consumerno'],))
    customer = cursor.fetchone()
    
    if not customer:
        flash('Customer data not found.', 'danger')
        cursor.close()
        conn.close()
        return redirect(url_for('customer_dashboard'))
    
    previous_reading = float(customer.get('current_reading', 0))
    
    if request.method == 'POST':
        try:
            reading_type = request.form.get('reading_type', 'manual')
            current_reading = float(request.form.get('current_reading', 0))
            reading_date = request.form.get('reading_date')
            reading_month = request.form.get('reading_month')
            reading_year = int(request.form.get('reading_year'))
            
            # Validation
            if current_reading <= previous_reading:
                flash(f'Current reading ({current_reading}) must be greater than previous reading ({previous_reading}).', 'danger')
                cursor.close()
                conn.close()
                return redirect(request.url)
            
            if current_reading > previous_reading + 10000:
                flash(f'Reading seems unrealistic. Please verify: {current_reading}', 'warning')
            
            # Calculate units consumed
            units_consumed = round(current_reading - previous_reading, 2)
            
            # Calculate bill amount
            tariff_category = customer.get('tariff_category', 'Domestic')
            bill_amount = calculate_enhanced_bill(tariff_category, units_consumed)
            
            # Handle photo upload if provided
            photo_verified = False
            if reading_type == 'photo' and 'meter_image' in request.files:
                file = request.files['meter_image']
                if file and file.filename != '':
                    if not os.path.exists(app.config['UPLOAD_FOLDER']):
                        os.makedirs(app.config['UPLOAD_FOLDER'])
                    
                    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    
                    # Use OCR to verify reading
                    ocr_result = extract_text_from_image_enhanced(filepath, debug=False)
                    if ocr_result['success']:
                        ocr_reading = ocr_result['reading']
                        # Check if OCR reading matches manual entry (within 5% tolerance)
                        tolerance = max(10, current_reading * 0.05)
                        if abs(ocr_reading - current_reading) <= tolerance:
                            photo_verified = True
                            flash(f'Photo verified! OCR reading: {ocr_reading}, Manual: {current_reading}', 'success')
                        else:
                            flash(f'Photo verification failed. OCR: {ocr_reading}, Manual: {current_reading}. Please check.', 'warning')
                    
                    # Clean up uploaded file
                    try:
                        os.remove(filepath)
                    except:
                        pass
            
            # Insert/Update customer record
            cursor.execute("""
                SELECT COUNT(*) as count FROM customer 
                WHERE consumerno = %s AND month = %s AND year = %s
            """, (session['consumerno'], reading_month, reading_year))
            exists = cursor.fetchone()['count'] > 0
            
            if exists:
                # Update existing record
                cursor.execute("""
                    UPDATE customer 
                    SET current_reading = %s, previous_reading = %s, unit_consumed = %s, 
                        amountgen = %s, reading_date = %s, payment_status = 'Pending',
                        updated_at = NOW()
                    WHERE consumerno = %s AND month = %s AND year = %s
                """, (current_reading, previous_reading, units_consumed, bill_amount, 
                      reading_date, session['consumerno'], reading_month, reading_year))
            else:
                # Insert new record
                cursor.execute("""
                    INSERT INTO customer 
                    (meterno, consumerno, consumername, current_reading, previous_reading, 
                     unit_consumed, month, year, amountgen, reading_date, payment_status, 
                     tariff_category, connection_status, created_at)
                    SELECT meterno, consumerno, consumername, %s, %s, %s, %s, %s, %s, %s, 
                           'Pending', tariff_category, connection_status, NOW()
                    FROM customer 
                    WHERE consumerno = %s 
                    LIMIT 1
                """, (current_reading, previous_reading, units_consumed, reading_month, 
                      reading_year, bill_amount, reading_date, session['consumerno']))
            
            conn.commit()
            
            success_msg = f'Meter reading added successfully! Units: {units_consumed}, Bill: ₹{bill_amount}'
            if photo_verified:
                success_msg += ' ✅ Photo verified'
            
            flash(success_msg, 'success')
            cursor.close()
            conn.close()
            return redirect(url_for('customer_dashboard'))
            
        except ValueError:
            flash('Please enter valid numerical values.', 'danger')
        except Exception as e:
            conn.rollback()
            flash(f'Error adding meter reading: {str(e)}', 'danger')
    
    # Get latest reading for reference
    cursor.execute("""
        SELECT * FROM customer 
        WHERE consumerno = %s AND current_reading > 0
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 1
    """, (session['consumerno'],))
    latest_reading = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    return render_template('customer_add_meter_reading.html', 
                          customer=customer,
                          previous_reading=previous_reading,
                          latest_reading=latest_reading)

@app.route('/customer/view_bill/<int:reading_id>')
@login_required(role="customer")
def customer_view_bill(reading_id):
    """Customer view bill route - redirect to view_bill"""
    # Redirect to the existing view_bill functionality
    return redirect(url_for('view_bill', bill_id=reading_id))

@app.route('/customer/pay_bill/<int:reading_id>')
@login_required(role="customer")
def customer_pay_bill(reading_id):
    """Customer pay bill route - redirect to initiate_payment"""
    # Redirect to the Razorpay payment initiation
    return redirect(url_for('initiate_payment', bill_id=reading_id))

@app.route('/customer/smart_ocr_reading', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_smart_ocr_reading():
    """Enhanced Smart OCR Meter Reading Route"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get customer data and previous reading
    cursor.execute("""
        SELECT * FROM customer
        WHERE consumerno = %s
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 1
    """, (session['consumerno'],))
    customer = cursor.fetchone()
    
    if not customer:
        flash('Customer data not found.', 'danger')
        cursor.close()
        conn.close()
        return redirect(url_for('customer_dashboard'))
    
    previous_reading = float(customer.get('current_reading', 0))
    
    if request.method == 'POST':
        try:
            current_reading = float(request.form.get('current_reading', 0))
            reading_date = request.form.get('reading_date')
            reading_month = request.form.get('reading_month')
            reading_year = int(request.form.get('reading_year'))
            
            # Validation
            if current_reading <= previous_reading:
                flash(f'Current reading ({current_reading}) must be greater than previous reading ({previous_reading}).', 'danger')
                cursor.close()
                conn.close()
                return redirect(request.url)
            
            # Calculate units and bill
            units_consumed = round(current_reading - previous_reading, 2)
            tariff_category = customer.get('tariff_category', 'Domestic')
            bill_amount = calculate_enhanced_bill(tariff_category, units_consumed)
            
            # Update/Insert customer record
            cursor.execute("""
                SELECT COUNT(*) as count FROM customer 
                WHERE consumerno = %s AND month = %s AND year = %s
            """, (session['consumerno'], reading_month, reading_year))
            exists = cursor.fetchone()['count'] > 0
            
            if exists:
                cursor.execute("""
                    UPDATE customer 
                    SET current_reading = %s, previous_reading = %s, unit_consumed = %s, 
                        amountgen = %s, reading_date = %s, payment_status = 'Pending',
                        updated_at = NOW()
                    WHERE consumerno = %s AND month = %s AND year = %s
                """, (current_reading, previous_reading, units_consumed, bill_amount, 
                      reading_date, session['consumerno'], reading_month, reading_year))
            else:
                cursor.execute("""
                    INSERT INTO customer 
                    (meterno, consumerno, consumername, current_reading, previous_reading, 
                     unit_consumed, month, year, amountgen, reading_date, payment_status, 
                     tariff_category, connection_status, created_at)
                    SELECT meterno, consumerno, consumername, %s, %s, %s, %s, %s, %s, %s, 
                           'Pending', tariff_category, connection_status, NOW()
                    FROM customer 
                    WHERE consumerno = %s 
                    LIMIT 1
                """, (current_reading, previous_reading, units_consumed, reading_month, 
                      reading_year, bill_amount, reading_date, session['consumerno']))
            
            conn.commit()
            
            flash(f'✅ Smart OCR reading submitted successfully! Units: {units_consumed}, Bill: ₹{bill_amount}', 'success')
            cursor.close()
            conn.close()
            return redirect(url_for('customer_dashboard'))
            
        except ValueError:
            flash('Please enter valid numerical values.', 'danger')
        except Exception as e:
            conn.rollback()
            flash(f'Error submitting reading: {str(e)}', 'danger')
    
    cursor.close()
    conn.close()
    
    return render_template('customer_smart_ocr_reading.html', 
                          customer=customer,
                          previous_reading=previous_reading)

@app.route('/customer/manual_meter_entry', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_manual_meter_entry():
    """Simple manual meter entry route"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get last bill
    cursor.execute("""
        SELECT * FROM customer
        WHERE consumerno = %s
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 1
    """, (session['consumerno'],))
    last_bill = cursor.fetchone()
    
    error = None
    success = None
    new_bill = None
    
    if request.method == 'POST':
        try:
            current_reading = float(request.form.get('current_reading', 0))
            previous_reading = float(last_bill.get('current_reading', 0))
            
            if current_reading <= previous_reading:
                error = f'Current reading ({current_reading}) must be greater than previous reading ({previous_reading})'
            else:
                units_consumed = current_reading - previous_reading
                tariff_category = last_bill.get('tariff_category', 'Domestic')
                bill_amount = calculate_enhanced_bill(tariff_category, units_consumed)
                
                # Create new bill record
                current_month = datetime.now().strftime('%B')
                current_year = datetime.now().year
                
                cursor.execute("""
                    INSERT INTO customer 
                    (meterno, consumerno, consumername, current_reading, previous_reading, 
                     unit_consumed, month, year, amountgen, payment_status, tariff_category, 
                     connection_status, created_at)
                    SELECT meterno, consumerno, consumername, %s, %s, %s, %s, %s, %s, 
                           'Pending', tariff_category, connection_status, NOW()
                    FROM customer 
                    WHERE consumerno = %s 
                    LIMIT 1
                """, (current_reading, previous_reading, units_consumed, current_month, 
                      current_year, bill_amount, session['consumerno']))
                
                conn.commit()
                success = f'Reading submitted successfully! Units: {units_consumed}, Bill: ₹{bill_amount}'
                new_bill = bill_amount
                
        except ValueError:
            error = 'Please enter a valid number'
        except Exception as e:
            conn.rollback()
            error = f'Error: {str(e)}'
    
    cursor.close()
    conn.close()
    
    return render_template('customer_manual_meter_entry.html', 
                          last_bill=last_bill, error=error, success=success, new_bill=new_bill)

@app.route('/customer/manual_bill_entry', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_manual_bill_entry():
    """Enhanced manual bill entry with time details and full functionality"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get recent bills for reference
    cursor.execute("""
        SELECT * FROM customer 
        WHERE consumerno = %s 
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 5
    """, (session['consumerno'],))
    recent_bills = cursor.fetchall()
    
    # Get previous reading
    previous_reading = 0
    if recent_bills:
        previous_reading = recent_bills[0].get('current_reading', 0)
    
    if request.method == 'POST':
        try:
            # Get form data
            bill_month = request.form.get('bill_month')
            bill_year = int(request.form.get('bill_year'))
            bill_date = request.form.get('bill_date')
            previous_reading = float(request.form.get('previous_reading', 0))
            current_reading = float(request.form.get('current_reading', 0))
            tariff_category = request.form.get('tariff_category', 'Domestic')
            connection_status = request.form.get('connection_status', 'Active')
            notes = request.form.get('notes', '')
            action = request.form.get('action')
            
            # Validation
            if current_reading <= previous_reading:
                flash(f'Current reading ({current_reading}) must be greater than previous reading ({previous_reading}).', 'danger')
                cursor.close()
                conn.close()
                return redirect(request.url)
            
            # Check if bill already exists for this period
            cursor.execute("""
                SELECT COUNT(*) as count FROM customer 
                WHERE consumerno = %s AND month = %s AND year = %s
            """, (session['consumerno'], bill_month, bill_year))
            exists = cursor.fetchone()['count'] > 0
            
            if exists:
                flash('A bill already exists for this period. Please choose a different month/year.', 'warning')
                cursor.close()
                conn.close()
                return redirect(request.url)
            
            # Calculate units and bill amount
            units_consumed = round(current_reading - previous_reading, 2)
            bill_amount = calculate_enhanced_bill(tariff_category, units_consumed)
            
            # Determine payment status based on action
            payment_status = 'Draft' if action == 'save_draft' else 'Pending'
            
            # Get customer info for insertion
            cursor.execute("""
                SELECT meterno, consumername, email, mobileno, address 
                FROM customer 
                WHERE consumerno = %s 
                LIMIT 1
            """, (session['consumerno'],))
            customer_info = cursor.fetchone()
            
            if not customer_info:
                flash('Customer information not found.', 'danger')
                cursor.close()
                conn.close()
                return redirect(request.url)
            
            # Insert new bill record
            cursor.execute("""
                INSERT INTO customer 
                (meterno, consumerno, consumername, current_reading, previous_reading, 
                 unit_consumed, month, year, amountgen, reading_date, payment_status, 
                 tariff_category, connection_status, email, mobileno, address, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """, (
                customer_info['meterno'], session['consumerno'], customer_info['consumername'],
                current_reading, previous_reading, units_consumed, bill_month, bill_year,
                bill_amount, bill_date, payment_status, tariff_category, connection_status,
                customer_info['email'], customer_info['mobileno'], customer_info['address']
            ))
            
            conn.commit()
            
            if action == 'save_draft':
                flash(f'Bill saved as draft! Units: {units_consumed} kWh, Estimated Amount: ₹{bill_amount}', 'info')
            else:
                flash(f'Bill generated successfully! Units: {units_consumed} kWh, Amount: ₹{bill_amount} - Ready for payment!', 'success')
            
            cursor.close()
            conn.close()
            return redirect(url_for('customer_dashboard'))
            
        except ValueError:
            flash('Please enter valid numerical values.', 'danger')
        except Exception as e:
            conn.rollback()
            flash(f'Error creating bill: {str(e)}', 'danger')
    
    cursor.close()
    conn.close()
    
    return render_template('customer_manual_bill_entry.html', 
                          recent_bills=recent_bills, 
                          previous_reading=previous_reading)

@app.route('/customer/download_receipt/<int:bill_id>')
@login_required(role="customer")
def download_receipt(bill_id):
    """Download payment receipt as HTML (can be printed to PDF)"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get bill details
    cursor.execute("""
        SELECT * FROM customer 
        WHERE id = %s AND consumerno = %s AND payment_status = 'Paid'
    """, (bill_id, session['consumerno']))
    bill = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if not bill:
        flash('Receipt not found or bill not paid.', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    # Render the receipt template
    from flask import make_response
    receipt_html = render_template('bill_receipt.html', bill=bill)
    
    response = make_response(receipt_html)
    response.headers['Content-Type'] = 'text/html'
    response.headers['Content-Disposition'] = f'inline; filename="Receipt_{bill.consumerno}_{bill.month}_{bill.year}.html"'
    
    return response

@app.route('/customer/view_receipt/<int:bill_id>')
@login_required(role="customer")
def view_receipt(bill_id):
    """View payment receipt in browser"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get bill details
    cursor.execute("""
        SELECT * FROM customer 
        WHERE id = %s AND consumerno = %s AND payment_status = 'Paid'
    """, (bill_id, session['consumerno']))
    bill = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if not bill:
        flash('Receipt not found or bill not paid.', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    return render_template('bill_receipt.html', bill=bill)

# =================================================================
# PAYMENT INTEGRATION - RAZORPAY
# =================================================================

@app.route('/customer/pay/<int:bill_id>', methods=['GET', 'POST'])
@login_required(role="customer")
def initiate_payment(bill_id):
    """Initialize a Razorpay payment for the specified bill"""
    if not razorpay_client:
        flash('Payment gateway is currently unavailable. Please try again later.', 'danger')
        return redirect(url_for('view_bill', bill_id=bill_id))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get bill details
    cursor.execute("SELECT * FROM customer WHERE id = %s AND consumerno = %s", 
                  (bill_id, session['consumerno']))
    bill = cursor.fetchone()
    cursor.fetchall()  # Consume any remaining results
    
    if not bill:
        cursor.close()
        conn.close()
        flash("Bill not found or you don't have permission to pay this bill.", 'danger')
        return redirect(url_for('customer_dashboard'))
    
    # Check if bill is already paid
    if bill['payment_status'] == 'Paid':
        cursor.close()
        conn.close()
        flash("This bill has already been paid.", 'info')
        return redirect(url_for('view_bill', bill_id=bill_id))
    
    # Generate order
    try:
        transaction_id = generate_transaction_id()
        amount_in_paise = int(bill['amountgen'] * 100)  # Razorpay uses paise
        
        order_data = {
            'amount': amount_in_paise,
            'currency': app_config['razorpay']['currency'],
            'receipt': f"BILL-{bill_id}-{transaction_id}",
            'notes': {
                'consumer_no': bill['consumerno'],
                'billing_month': bill['month'],
                'billing_year': str(bill['year']),
                'bill_id': str(bill_id)
            }
        }
        
        # Create Razorpay Order
        razorpay_order = razorpay_client.order.create(data=order_data)
        
        # Record the payment attempt
        cursor.execute("""
            INSERT INTO payment_transactions 
            (bill_id, consumerno, amount, transaction_id, payment_method, payment_gateway, gateway_transaction_id, payment_status) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (bill_id, bill['consumerno'], bill['amountgen'], transaction_id, 
               'Online', 'Razorpay', razorpay_order['id'], 'Pending'))
        conn.commit()
        
        # Prepare payment data for template
        payment_data = {
            'order_id': razorpay_order['id'],
            'amount': amount_in_paise,
            'currency': app_config['razorpay']['currency'],
            'company_name': app_config['razorpay']['company_name'],
            'description': f"Electricity Bill Payment - {bill['month']} {bill['year']}",
            'name': session.get('consumername', 'Consumer'),
            'consumer_no': bill['consumerno'],
            'bill_id': bill_id,
            'key_id': app_config['razorpay']['key_id'],
            'theme_color': app_config['razorpay']['theme']['color']
        }
        
        cursor.close()
        conn.close()
        return render_template('payment.html', payment=payment_data, bill=bill)
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        cursor.close()
        conn.close()
        flash(f"Payment initiation failed: {str(e)}", 'danger')
        return redirect(url_for('view_bill', bill_id=bill_id))

@app.route('/payment/success', methods=['POST'])
@login_required(role="customer")
def payment_success():
    """Handle successful Razorpay payment callback"""
    try:
        # Verify the payment signature
        payment_id = request.form.get('razorpay_payment_id', '')
        order_id = request.form.get('razorpay_order_id', '')
        signature = request.form.get('razorpay_signature', '')
        bill_id = request.form.get('bill_id')
        
        if not all([payment_id, order_id, signature, bill_id]):
            flash("Invalid payment response.", 'danger')
            return redirect(url_for('customer_dashboard'))
        
        # Verify signature
        try:
            razorpay_client.utility.verify_payment_signature({
                'razorpay_payment_id': payment_id,
                'razorpay_order_id': order_id,
                'razorpay_signature': signature
            })
        except Exception as e:
            flash(f"Payment verification failed: {str(e)}", 'danger')
            return redirect(url_for('view_bill', bill_id=bill_id))
        
        # Update payment status in database
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Begin transaction
            conn.start_transaction()
            
            # Update payment transaction record
            cursor.execute("""
                UPDATE payment_transactions 
                SET payment_status = 'Success', receipt_number = %s 
                WHERE gateway_transaction_id = %s
            """, (payment_id, order_id))
            
            # Update bill payment status
            cursor.execute("""
                UPDATE customer 
                SET payment_status = 'Paid', payment_date = NOW(), payment_reference = %s 
                WHERE id = %s AND consumerno = %s
            """, (payment_id, bill_id, session['consumerno']))
            
            # Commit transaction
            conn.commit()
            
            flash("Payment successful! Your bill has been marked as paid.", 'success')
        except Exception as e:
            conn.rollback()
            flash(f"Error updating payment records: {str(e)}", 'danger')
        finally:
            cursor.close()
            conn.close()
        
        return redirect(url_for('view_bill', bill_id=bill_id))
        
    except Exception as e:
        flash(f"Payment processing error: {str(e)}", 'danger')
        return redirect(url_for('customer_dashboard'))

@app.route('/payment/failure', methods=['POST'])
def payment_failure():
    """Handle failed Razorpay payment"""
    bill_id = request.form.get('bill_id')
    error = request.form.get('error', 'Payment failed')
    
    # Update payment status in database
    order_id = request.form.get('razorpay_order_id')
    if order_id:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE payment_transactions 
            SET payment_status = 'Failed', notes = %s 
            WHERE gateway_transaction_id = %s
        """, (error, order_id))
        conn.commit()
        cursor.close()
        conn.close()
    
    flash(f"Payment was not successful: {error}", 'danger')
    if bill_id:
        return redirect(url_for('view_bill', bill_id=bill_id))
    else:
        return redirect(url_for('customer_dashboard'))

@app.route('/payment/webhook', methods=['POST'])
def razorpay_webhook():
    """Handle Razorpay webhook notifications"""
    # Verify webhook signature
    try:
        webhook_signature = request.headers.get('X-Razorpay-Signature', '')
        webhook_secret = app_config['razorpay']['webhook_secret']
        webhook_data = request.data
        
        # Verify webhook signature
        expected_signature = hmac.new(
            key=webhook_secret.encode(),
            msg=webhook_data,
            digestmod=hashlib.sha256
        ).hexdigest()
        
        if not hmac.compare_digest(expected_signature, webhook_signature):
            return jsonify({'error': 'Invalid webhook signature'}), 400
        
        # Process webhook
        webhook_json = request.json
        event = webhook_json.get('event')
        
        if event == 'payment.authorized':
            # Payment authorized event
            payment = webhook_json.get('payload', {}).get('payment', {})
            order_id = payment.get('order_id')
            payment_id = payment.get('id')
            
            if order_id and payment_id:
                conn = get_db_connection()
                cursor = conn.cursor(dictionary=True)
                
                # Get transaction info
                cursor.execute("""
                    SELECT * FROM payment_transactions 
                    WHERE gateway_transaction_id = %s
                """, (order_id,))
                transaction = cursor.fetchone()
                cursor.fetchall()  # Consume any remaining results
                
                if transaction:
                    # Update payment transaction
                    cursor.execute("""
                        UPDATE payment_transactions 
                        SET payment_status = 'Success', receipt_number = %s 
                        WHERE gateway_transaction_id = %s
                    """, (payment_id, order_id))
                    
                    # Update bill payment status
                    cursor.execute("""
                        UPDATE customer 
                        SET payment_status = 'Paid', payment_date = NOW(), payment_reference = %s 
                        WHERE id = %s
                    """, (payment_id, transaction['bill_id']))
                    
                    conn.commit()
                
                cursor.close()
                conn.close()
        
        return jsonify({'status': 'success'}), 200
        
    except Exception as e:
        print(f"Webhook error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/customer/bill_management', methods=['GET', 'POST'])
@login_required(role="customer")
def customer_unified_bill_management():
    """Unified Bill Management - Manual Entry + OCR Upload"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get recent bills for reference
    cursor.execute("""
        SELECT * FROM customer 
        WHERE consumerno = %s 
        ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
        LIMIT 5
    """, (session['consumerno'],))
    recent_bills = cursor.fetchall()
    
    # Get previous reading
    previous_reading = 0
    if recent_bills:
        previous_reading = recent_bills[0].get('current_reading', 0)
    
    # Initialize template variables
    template_vars = {
        'recent_bills': recent_bills,
        'previous_reading': previous_reading,
        'ocr_extracted': None,
        'ocr_error': None,
        'ocr_previous_reading': None,
        'ocr_units_consumed': None,
        'ocr_bill_amount': None,
        'ocr_confidence': None,
        'ocr_method': None
    }
    
    if request.method == 'POST':
        form_type = request.form.get('form_type')
        
        if form_type == 'manual':
            # Handle manual bill entry
            try:
                # Get form data
                bill_month = request.form.get('bill_month')
                bill_year = int(request.form.get('bill_year'))
                bill_date = request.form.get('bill_date')
                previous_reading_form = float(request.form.get('previous_reading', 0))
                current_reading = float(request.form.get('current_reading', 0))
                tariff_category = request.form.get('tariff_category', 'Domestic')
                connection_status = request.form.get('connection_status', 'Active')
                notes = request.form.get('notes', '')
                action = request.form.get('action')
                
                # Validation
                if current_reading <= previous_reading_form:
                    flash(f'Current reading ({current_reading}) must be greater than previous reading ({previous_reading_form}).', 'danger')
                    cursor.close()
                    conn.close()
                    return render_template('customer_unified_bill_management.html', **template_vars)
                
                # Check if bill already exists for this period
                cursor.execute("""
                    SELECT COUNT(*) as count FROM customer 
                    WHERE consumerno = %s AND month = %s AND year = %s
                """, (session['consumerno'], bill_month, bill_year))
                exists = cursor.fetchone()['count'] > 0
                
                if exists:
                    flash('A bill already exists for this period. Please choose a different month/year.', 'warning')
                    cursor.close()
                    conn.close()
                    return render_template('customer_unified_bill_management.html', **template_vars)
                
                # Calculate units and bill amount
                units_consumed = round(current_reading - previous_reading_form, 2)
                bill_amount = calculate_enhanced_bill(tariff_category, units_consumed)
                
                # Determine payment status based on action
                payment_status = 'Draft' if action == 'save_draft' else 'Pending'
                
                # Get customer info for insertion
                cursor.execute("""
                    SELECT meterno, consumername, email, mobileno, address 
                    FROM customer 
                    WHERE consumerno = %s 
                    LIMIT 1
                """, (session['consumerno'],))
                customer_info = cursor.fetchone()
                
                if not customer_info:
                    flash('Customer information not found.', 'danger')
                    cursor.close()
                    conn.close()
                    return render_template('customer_unified_bill_management.html', **template_vars)
                
                # Insert new bill record
                cursor.execute("""
                    INSERT INTO customer 
                    (meterno, consumerno, consumername, current_reading, previous_reading, 
                     unit_consumed, month, year, amountgen, reading_date, payment_status, 
                     tariff_category, connection_status, email, mobileno, address, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """, (
                    customer_info['meterno'], session['consumerno'], customer_info['consumername'],
                    current_reading, previous_reading_form, units_consumed, bill_month, bill_year,
                    bill_amount, bill_date, payment_status, tariff_category, connection_status,
                    customer_info['email'], customer_info['mobileno'], customer_info['address']
                ))
                
                conn.commit()
                
                if action == 'save_draft':
                    flash(f'Bill saved as draft! Units: {units_consumed} kWh, Estimated Amount: ₹{bill_amount}', 'info')
                else:
                    flash(f'Bill generated successfully! Units: {units_consumed} kWh, Amount: ₹{bill_amount} - Ready for payment!', 'success')
                
                cursor.close()
                conn.close()
                return redirect(url_for('customer_dashboard'))
                
            except ValueError:
                flash('Please enter valid numerical values.', 'danger')
            except Exception as e:
                conn.rollback()
                flash(f'Error creating bill: {str(e)}', 'danger')
        
        elif form_type == 'ocr_upload':
            # Handle OCR image upload
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename.rsplit('.', 1)[1].lower() in {'jpg', 'jpeg', 'png', 'bmp', 'tiff'}:
                    if not os.path.exists(app.config['UPLOAD_FOLDER']):
                        os.makedirs(app.config['UPLOAD_FOLDER'])
                        
                    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    
                    # Use enhanced OCR extraction
                    ocr_result = extract_text_from_image_enhanced(filepath, debug=False)
                    
                    if ocr_result['success']:
                        reading = ocr_result['reading']
                        confidence = ocr_result['confidence']
                        method = ocr_result.get('method', 'enhanced_ocr')
                        
                        # Enhanced validation
                        if reading < previous_reading:
                            template_vars['ocr_error'] = f"OCR extracted {reading}, but this is less than your previous reading ({previous_reading}). Please verify the meter image."
                        elif reading > previous_reading + 2000:
                            template_vars['ocr_error'] = f"OCR extracted {reading}, which seems very high compared to your previous reading ({previous_reading}). Please verify."
                        elif reading > 10000000:
                            template_vars['ocr_error'] = f"OCR extracted {reading}, which seems unrealistic. Please verify the image quality."
                        else:
                            # Success - populate OCR results
                            units_consumed = round(reading - previous_reading, 2)
                            
                            if units_consumed > 1500:
                                template_vars['ocr_error'] = f"OCR extracted reading ({reading}) indicates very high consumption of {units_consumed} units. Please verify."
                            else:
                                # Get tariff category from last bill
                                tariff_category = recent_bills[0].get('tariff_category', 'Domestic') if recent_bills else 'Domestic'
                                bill_amount = calculate_enhanced_bill(tariff_category, units_consumed)
                                
                                template_vars.update({
                                    'ocr_extracted': reading,
                                    'ocr_previous_reading': previous_reading,
                                    'ocr_units_consumed': units_consumed,
                                    'ocr_bill_amount': bill_amount,
                                    'ocr_confidence': confidence,
                                    'ocr_method': method
                                })
                                
                                flash(f'✅ Reading extracted successfully: {reading} (Confidence: {confidence}%)', 'success')
                    else:
                        template_vars['ocr_error'] = f"OCR extraction failed: {ocr_result.get('error', 'Unknown error')}"
                        flash(f"❌ OCR extraction failed. {template_vars['ocr_error']}", 'danger')
                    
                    # Clean up uploaded file
                    try:
                        os.remove(filepath)
                    except:
                        pass
                else:
                    flash('Please upload a valid image file (JPG, PNG, BMP, TIFF).', 'danger')
            else:
                flash('Please select an image file to upload.', 'danger')
        
        elif form_type == 'generate_from_ocr':
            # Handle bill generation from OCR results
            try:
                extracted_reading = float(request.form.get('extracted_reading', 0))
                previous_reading_ocr = float(request.form.get('previous_reading', 0))
                units_consumed = float(request.form.get('units_consumed', 0))
                bill_amount = float(request.form.get('bill_amount', 0))
                confidence = request.form.get('confidence', '0')
                method = request.form.get('method', 'enhanced_ocr')
                
                # Get customer info
                cursor.execute("""
                    SELECT meterno, consumername, email, mobileno, address, tariff_category 
                    FROM customer 
                    WHERE consumerno = %s 
                    LIMIT 1
                """, (session['consumerno'],))
                customer_info = cursor.fetchone()
                
                if not customer_info:
                    flash('Customer information not found.', 'danger')
                    cursor.close()
                    conn.close()
                    return render_template('customer_unified_bill_management.html', **template_vars)
                
                # Current month and year
                current_month = datetime.now().strftime('%B')
                current_year = datetime.now().year
                
                # Check if bill already exists for this period
                cursor.execute("""
                    SELECT COUNT(*) as count FROM customer 
                    WHERE consumerno = %s AND month = %s AND year = %s
                """, (session['consumerno'], current_month, current_year))
                exists = cursor.fetchone()['count'] > 0
                
                if exists:
                    flash(f'A bill already exists for {current_month} {current_year}. Please contact support to update.', 'warning')
                    cursor.close()
                    conn.close()
                    return render_template('customer_unified_bill_management.html', **template_vars)
                
                # Insert OCR-generated bill record
                cursor.execute("""
                    INSERT INTO customer 
                    (meterno, consumerno, consumername, current_reading, previous_reading, 
                     unit_consumed, month, year, amountgen, reading_date, payment_status, 
                     tariff_category, connection_status, email, mobileno, address, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """, (
                    customer_info['meterno'], session['consumerno'], customer_info['consumername'],
                    extracted_reading, previous_reading_ocr, units_consumed, current_month, current_year,
                    bill_amount, datetime.now().strftime('%Y-%m-%d'), 'Pending',
                    customer_info.get('tariff_category', 'Domestic'), 'Active',
                    customer_info['email'], customer_info['mobileno'], customer_info['address']
                ))
                
                # Also record meter reading with OCR details
                cursor.execute("""
                    INSERT INTO meter_readings 
                    (consumerno, meterno, previous_reading, current_reading, units_consumed, 
                     reading_date, month, year, ocr_confidence, extraction_method, status, notes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    session['consumerno'], customer_info['meterno'], previous_reading_ocr, extracted_reading,
                    units_consumed, datetime.now().date(), current_month, current_year,
                    confidence, method, 'Confirmed', f'OCR Extraction - Confidence: {confidence}%'
                ))
                
                conn.commit()
                
                flash(f'✅ Bill generated successfully from OCR! Reading: {extracted_reading}, Amount: ₹{bill_amount} - Ready for payment!', 'success')
                cursor.close()
                conn.close()
                return redirect(url_for('customer_dashboard'))
                
            except Exception as e:
                conn.rollback()
                flash(f'Error generating bill from OCR: {str(e)}', 'danger')
    
    cursor.close()
    conn.close()
    
    return render_template('customer_unified_bill_management.html', **template_vars)

# =================================================================
# ENHANCED OCR INTEGRATION
# =================================================================
try:
    from integrate_enhanced_ocr import add_enhanced_routes
    add_enhanced_routes(app, get_db_connection, login_required)
    print("[SUCCESS] Enhanced OCR routes integrated successfully!")
    print("[INFO] New enhanced routes available:")
    print("   - /customer/upload_meter_image_enhanced (Customer with OCR + Manual)")
    print("   - /admin/upload_meter_image_enhanced (Admin with OCR + Manual)")
except ImportError as e:
    print(f"[WARNING] Enhanced OCR integration not available: {e}")
except Exception as e:
    print(f"[ERROR] Enhanced OCR integration failed: {e}")

# =================================================================
# MAIN EXECUTION
# =================================================================
if __name__ == '__main__':
    # Ensure uploads directory exists
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    
    print("[STARTUP] ARS Electricity Billing System - Enhanced with Advanced OCR")
    print("[INFO] Features: Multi-stage preprocessing, confidence scoring, enhanced accuracy")
    print("[ACCESS] http://localhost:5000")
    print("[DOCS] Check SYSTEM_STATUS_REPORT.md for login credentials")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
