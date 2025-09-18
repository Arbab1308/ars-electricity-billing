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
from datetime import datetime, date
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
        
        # Use enhanced OCR extraction
        ocr_result = extract_text_from_image_enhanced(filepath, debug=True)
        
        if ocr_result['success']:
            reading = ocr_result['reading']
            confidence = ocr_result['confidence']
            method = ocr_result.get('method', 'advanced')
            alternatives = ocr_result.get('alternatives', [])
            total_candidates = ocr_result.get('total_candidates', 0)
            
            text = f"Enhanced OCR Reading: {reading} (Confidence: {confidence}%)\nMethod: {method}\nAlternatives: {alternatives}\nTotal candidates analyzed: {total_candidates}\nRaw: {ocr_result.get('raw_text', '')}"
            
            flash(f'✅ Enhanced OCR successful: Reading {reading} detected with {confidence}% confidence using {method}', 'success')
            
            if alternatives:
                flash(f'📊 Alternative readings found: {", ".join(map(str, alternatives))}', 'info')
                
        else:
            text = f"Enhanced OCR Error: {ocr_result.get('error', 'Unknown error')}\nRaw: {ocr_result.get('raw_text', '')}"
            flash(f"❌ Enhanced OCR failed: {ocr_result.get('error', 'Unknown error')}", 'danger')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO meter_readings (consumerno, image_filename, extracted_reading, status, extraction_method, ocr_confidence) VALUES (%s, %s, %s, %s, %s, %s)",
            (consumerno, filename, text, 'Pending', 'Enhanced_OCR', ocr_result.get('confidence', 0))
        )
        conn.commit()
        cursor.close()
        conn.close()
        
        flash('Image processed with Enhanced OCR! See results below.', 'success')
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
            
            # Use enhanced OCR extraction
            ocr_result = extract_text_from_image_enhanced(filepath, debug=False)
            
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
                        success_msg = f'✅ Enhanced OCR successful: Reading {reading} extracted with {confidence}% confidence'
                        if alternatives:
                            success_msg += f' (Alternatives: {", ".join(map(str, alternatives[:3]))})'
                        flash(success_msg, 'success')
                        
            else:
                error = f"Enhanced OCR failed: {ocr_result.get('error', 'Unknown error')}"
                flash(f"❌ Enhanced OCR extraction failed. {error}", 'danger')
                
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
# API ROUTE FOR TESTING OCR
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
# MAIN EXECUTION
# =================================================================
if __name__ == '__main__':
    # Ensure uploads directory exists
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    
    print("🚀 ARS Electricity Billing System - Enhanced with Advanced OCR")
    print("📊 Features: Multi-stage preprocessing, confidence scoring, enhanced accuracy")
    print("🔗 Access: http://localhost:5000")
    print("📖 Documentation: Check SYSTEM_STATUS_REPORT.md for login credentials")
    
    app.run(debug=True, host='0.0.0.0', port=5000)