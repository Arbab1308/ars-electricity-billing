#!/usr/bin/env python3
"""
Enhanced OCR Routes for Customer and Admin Login Integration
Integrates the Unified OCR system with manual entry options for date and connection type
"""

import os
import sys
from datetime import datetime, date
from werkzeug.utils import secure_filename
from flask import request, session, flash, redirect, url_for, render_template, jsonify
import mysql.connector as c

# Add image extractor directory to path for unified OCR
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'image extraxtor'))

try:
    from unified_ocr_integration import extract_meter_reading_unified, compare_ocr_methods
    UNIFIED_OCR_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Unified OCR not available: {e}")
    UNIFIED_OCR_AVAILABLE = False

# Database connection function (assuming it exists in main app)
def get_db_connection():
    """Get database connection - should match your existing app.py function"""
    return c.connect(
        host='localhost',
        user='root', 
        password='',  # Update with your DB password
        database='electricity_billing'
    )

# =================================================================
# ENHANCED CUSTOMER ROUTES WITH UNIFIED OCR
# =================================================================

def enhanced_customer_upload_meter_image(app):
    """Enhanced customer meter image upload with unified OCR and manual entry options"""
    
    @app.route('/customer/upload_meter_image', methods=['GET', 'POST'])
    def customer_upload_meter_image():
        last_bill = None
        extracted = None
        error = None
        units_consumed = None
        new_bill = None
        ocr_result = None
        manual_data = {}
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get current customer data
        cursor.execute(\"\"\"
            SELECT id, current_reading, previous_reading, tariff_category FROM customer
            WHERE consumerno=%s
            ORDER BY STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%%d %%M %%Y') DESC
            LIMIT 1
        \"\"\", (session['consumerno'],))
        last_bill = cursor.fetchone()
        cursor.fetchall()  # Consume any remaining results
        
        previous_reading = float(last_bill['current_reading']) if last_bill and last_bill['current_reading'] else 0.0
        
        if request.method == 'POST':
            # Check if this is manual entry or image upload
            manual_entry = request.form.get('manual_entry') == 'true'
            
            if manual_entry:
                # Handle manual entry
                try:
                    current_reading = float(request.form.get('manual_current_reading', 0))
                    bill_day = int(request.form.get('bill_day', datetime.now().day))
                    bill_month = request.form.get('bill_month', datetime.now().strftime('%B'))
                    bill_year = int(request.form.get('bill_year', datetime.now().year))
                    tariff_category = request.form.get('tariff_category', 'Domestic')
                    connection_type = request.form.get('connection_type', 'Active')
                    
                    # Validate manual entry
                    if current_reading < previous_reading:
                        error = f\"Current reading ({current_reading}) cannot be less than previous reading ({previous_reading})\"
                    elif current_reading > previous_reading + 2000:
                        error = f\"Current reading ({current_reading}) seems very high compared to previous reading ({previous_reading}). Please verify.\"
                    else:
                        units_consumed = round(current_reading - previous_reading, 2)
                        
                        # Calculate bill (you'll need to implement this function)
                        new_bill = calculate_enhanced_bill(tariff_category, units_consumed)
                        
                        # Update database with manual entry
                        bill_date = date(bill_year, list(calendar.month_name).index(bill_month), bill_day)
                        
                        cursor.execute(\"\"\"
                            UPDATE customer SET 
                                current_reading=%s, 
                                unit_consumed=%s, 
                                previous_reading=%s,
                                amountgen=%s,
                                tariff_category=%s,
                                updated_at=CURRENT_TIMESTAMP
                            WHERE consumerno=%s AND month=%s AND year=%s
                        \"\"\", (
                            current_reading, units_consumed, previous_reading, new_bill, tariff_category,
                            session['consumerno'], bill_month, bill_year
                        ))
                        
                        if cursor.rowcount == 0:
                            # Create new record if current month doesn't exist
                            cursor.execute(\"\"\"
                                INSERT INTO customer 
                                (consumerno, meterno, consumername, current_reading, previous_reading, 
                                 unit_consumed, month, year, amountgen, payment_status, tariff_category)
                                SELECT consumerno, meterno, consumername, %s, %s, %s, %s, %s, %s, 'Pending', %s
                                FROM customer WHERE consumerno=%s LIMIT 1
                            \"\"\", (
                                current_reading, previous_reading, units_consumed,
                                bill_month, bill_year, new_bill, tariff_category,
                                session['consumerno']
                            ))
                        
                        conn.commit()
                        
                        flash(f'✅ Manual entry successful: Reading {current_reading}, Units consumed: {units_consumed}', 'success')
                        extracted = current_reading
                        
                except ValueError as ve:
                    error = f\"Invalid input: {str(ve)}\"\n                except Exception as e:
                    error = f\"Manual entry failed: {str(e)}\"\n                    
            elif 'image' in request.files:
                # Handle image upload with Unified OCR
                file = request.files['image']
                if file and file.filename.rsplit('.', 1)[1].lower() in {'jpg', 'jpeg', 'png', 'bmp', 'tiff'}:
                    if not os.path.exists(app.config['UPLOAD_FOLDER']):
                        os.makedirs(app.config['UPLOAD_FOLDER'])
                        
                    filename = f\"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}\"
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    
                    # Use Unified OCR system
                    if UNIFIED_OCR_AVAILABLE:
                        try:
                            ocr_result = extract_meter_reading_unified(filepath, debug=True)
                            
                            if ocr_result['success']:
                                reading = ocr_result['reading']
                                confidence = ocr_result['confidence']
                                method = ocr_result['method']
                                processing_time = ocr_result['processing_time']
                                fallback_used = ocr_result.get('fallback_used', False)
                                
                                extracted = reading
                                
                                # Enhanced validation
                                if reading < previous_reading:
                                    error = f\"OCR extracted {reading}, but this is less than your previous reading ({previous_reading}). Please verify the meter image.\"\n                                elif reading > previous_reading + 2000:
                                    error = f\"OCR extracted {reading}, which seems very high compared to your previous reading ({previous_reading}). Please verify or enter manually.\"\n                                elif reading > 10000000:
                                    error = f\"OCR extracted {reading}, which seems unrealistic. Please verify the image quality.\"\n                                else:
                                    units_consumed = round(reading - previous_reading, 2)
                                    
                                    if units_consumed > 1500:
                                        error = f\"OCR extracted reading ({reading}) indicates very high consumption of {units_consumed} units. Please verify.\"
                                    else:
                                        # Calculate bill
                                        tariff_category = last_bill.get('tariff_category', 'Domestic')
                                        new_bill = calculate_enhanced_bill(tariff_category, units_consumed)
                                        
                                        # Update database
                                        cursor.execute(\"\"\"
                                            UPDATE customer SET 
                                                current_reading=%s, 
                                                unit_consumed=%s, 
                                                previous_reading=%s,
                                                amountgen=%s,
                                                updated_at=CURRENT_TIMESTAMP
                                            WHERE consumerno=%s AND month=%s AND year=%s
                                        \"\"\", (
                                            reading, units_consumed, previous_reading, new_bill,
                                            session['consumerno'],
                                            datetime.now().strftime('%B'),
                                            datetime.now().year
                                        ))
                                        
                                        if cursor.rowcount == 0:
                                            cursor.execute(\"\"\"
                                                INSERT INTO customer 
                                                (consumerno, meterno, consumername, current_reading, previous_reading, 
                                                 unit_consumed, month, year, amountgen, payment_status, tariff_category)
                                                SELECT consumerno, meterno, consumername, %s, %s, %s, %s, %s, %s, 'Pending', 
                                                       COALESCE(tariff_category, 'Domestic')
                                                FROM customer WHERE consumerno=%s LIMIT 1
                                            \"\"\", (
                                                reading, previous_reading, units_consumed,
                                                datetime.now().strftime('%B'), datetime.now().year, new_bill,
                                                session['consumerno']
                                            ))
                                        
                                        conn.commit()
                                        
                                        # Success message with method info
                                        method_emoji = \"🚀\" if method == 'fast_smart_ocr' else \"🔄\"
                                        fallback_text = \" (with fallback)\" if fallback_used else \"\"
                                        flash(f'{method_emoji} Unified OCR successful{fallback_text}: Reading {reading} extracted with {confidence}% confidence in {processing_time:.2f}s', 'success')
                                        
                            else:
                                error = f\"Unified OCR failed: {ocr_result.get('error', 'Unknown error')}\"\n                                flash(f\"❌ OCR extraction failed. {error}. Please try manual entry.\", 'danger')
                                
                        except Exception as e:
                            error = f\"OCR processing error: {str(e)}\"\n                            flash(f\"❌ OCR system error: {error}\", 'danger')
                    else:
                        error = \"OCR system not available. Please use manual entry.\"
                        flash(\"❌ OCR system not available. Please use manual entry.\", 'warning')
                    
                    # Clean up uploaded file
                    try:
                        os.remove(filepath)
                    except:
                        pass
        
        cursor.close()
        conn.close()
        
        return render_template('enhanced_customer_upload.html',
                              last_bill=last_bill,
                              extracted=extracted,
                              previous_reading=previous_reading,
                              units_consumed=units_consumed,
                              error=error,
                              new_bill=new_bill,
                              ocr_result=ocr_result,
                              current_date=datetime.now(),
                              months=get_month_list(),
                              tariff_categories=['Domestic', 'Agricultural', 'Commercial', 'Industrial'],
                              connection_types=['Active', 'Inactive', 'Suspended'])

# =================================================================
# ENHANCED ADMIN ROUTES WITH UNIFIED OCR
# =================================================================

def enhanced_admin_upload_meter_image(app):
    \"\"\"Enhanced admin meter image upload with unified OCR and manual options\"\"\"
    
    @app.route('/admin/upload_meter_image', methods=['GET', 'POST'])
    def admin_upload_meter_image():
        if session.get('branch') not in ['ADMIN', 'BILL GENERATION']:
            flash(\"Access denied: only ADMIN or BILL GENERATION can use this tool.\", \"danger\")
            return redirect(url_for('login'))
        
        consumerno = request.form.get('consumerno') or request.args.get('consumerno')
        readings = []
        ocr_result = None
        manual_data = {}
        
        if request.method == 'POST':
            consumerno = request.form.get('consumerno')
            if not consumerno:
                flash('Consumer number must be provided.', 'danger')
                return redirect(request.url)
            
            # Check if manual entry or image upload
            manual_entry = request.form.get('manual_entry') == 'true'
            
            if manual_entry:
                # Handle manual entry for admin
                try:
                    current_reading = float(request.form.get('manual_current_reading', 0))
                    previous_reading = float(request.form.get('manual_previous_reading', 0))
                    bill_day = int(request.form.get('bill_day', datetime.now().day))
                    bill_month = request.form.get('bill_month', datetime.now().strftime('%B'))
                    bill_year = int(request.form.get('bill_year', datetime.now().year))
                    tariff_category = request.form.get('tariff_category', 'Domestic')
                    connection_type = request.form.get('connection_type', 'Active')
                    admin_notes = request.form.get('admin_notes', '')
                    
                    # Validate and save manual entry
                    if current_reading >= previous_reading:
                        units_consumed = round(current_reading - previous_reading, 2)
                        
                        # Store in meter_readings table for admin tracking
                        conn = get_db_connection()
                        cursor = conn.cursor()
                        
                        manual_entry_text = f\"Manual Entry by Admin:\\nCurrent: {current_reading}\\nPrevious: {previous_reading}\\nUnits: {units_consumed}\\nCategory: {tariff_category}\\nType: {connection_type}\\nDate: {bill_day}/{bill_month}/{bill_year}\\nNotes: {admin_notes}\"\n                        \n                        cursor.execute(\n                            \"INSERT INTO meter_readings (consumerno, image_filename, extracted_reading, status, extraction_method, ocr_confidence, admin_notes) VALUES (%s, %s, %s, %s, %s, %s, %s)\",\n                            (consumerno, 'manual_entry', manual_entry_text, 'Approved', 'Manual_Entry', 100, admin_notes)\n                        )\n                        conn.commit()\n                        cursor.close()\n                        conn.close()\n                        \n                        flash(f'✅ Manual entry successful for consumer {consumerno}: Reading {current_reading}, Units {units_consumed}', 'success')\n                    else:\n                        flash(f'❌ Invalid readings: Current ({current_reading}) must be >= Previous ({previous_reading})', 'danger')\n                        \n                except ValueError as ve:\n                    flash(f'❌ Invalid input: {str(ve)}', 'danger')\n                except Exception as e:\n                    flash(f'❌ Manual entry failed: {str(e)}', 'danger')\n                    \n            elif 'image' in request.files and 'bulk_csv' not in request.files:\n                # Handle single image upload with Unified OCR\n                file = request.files.get('image')\n                if not file or file.filename == '':\n                    flash('No selected file.', 'danger')\n                    return redirect(request.url)\n                    \n                ext = file.filename.rsplit('.', 1)[1].lower()\n                if ext not in {'jpg', 'jpeg', 'png', 'bmp', 'tiff'}:\n                    flash('Only jpg, jpeg, png, bmp, tiff images are supported.', 'danger')\n                    return redirect(request.url)\n                    \n                if not os.path.exists(app.config['UPLOAD_FOLDER']):\n                    os.makedirs(app.config['UPLOAD_FOLDER'])\n                    \n                filename = f\"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}\"\n                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)\n                file.save(filepath)\n                \n                # Use Unified OCR system\n                if UNIFIED_OCR_AVAILABLE:\n                    try:\n                        ocr_result = extract_meter_reading_unified(filepath, debug=True)\n                        \n                        if ocr_result['success']:\n                            reading = ocr_result['reading']\n                            confidence = ocr_result['confidence']\n                            method = ocr_result['method']\n                            processing_time = ocr_result['processing_time']\n                            fallback_used = ocr_result.get('fallback_used', False)\n                            \n                            method_emoji = \"🚀\" if method == 'fast_smart_ocr' else \"🔄\"\n                            fallback_text = \" (with fallback)\" if fallback_used else \"\"\n                            \n                            text = f\"Unified OCR Reading: {reading} (Confidence: {confidence}%)\\nMethod: {method}{fallback_text}\\nProcessing Time: {processing_time:.2f}s\\nRaw: {ocr_result.get('raw_text', '')}\"\n                            \n                            flash(f'{method_emoji} Unified OCR successful{fallback_text}: Reading {reading} detected with {confidence}% confidence in {processing_time:.2f}s', 'success')\n                        else:\n                            text = f\"Unified OCR Error: {ocr_result.get('error', 'Unknown error')}\\nProcessing Time: {ocr_result.get('processing_time', 0):.2f}s\"\n                            flash(f\"❌ Unified OCR failed: {ocr_result.get('error', 'Unknown error')}\", 'danger')\n                            \n                    except Exception as e:\n                        ocr_result = {\n                            'success': False,\n                            'error': f'Unified OCR system error: {str(e)}',\n                            'reading': None,\n                            'confidence': 0,\n                            'processing_time': 0\n                        }\n                        text = f\"Unified OCR Error: {str(e)}\"\n                        flash(f\"❌ OCR system error: {str(e)}\", 'danger')\n                else:\n                    text = \"Unified OCR system not available\"\n                    flash(\"❌ OCR system not available. Please use manual entry.\", 'warning')\n                \n                # Store result in database\n                conn = get_db_connection()\n                cursor = conn.cursor()\n                cursor.execute(\n                    \"INSERT INTO meter_readings (consumerno, image_filename, extracted_reading, status, extraction_method, ocr_confidence) VALUES (%s, %s, %s, %s, %s, %s)\",\n                    (consumerno, filename, text, 'Pending', 'Unified_OCR', ocr_result.get('confidence', 0) if ocr_result else 0)\n                )\n                conn.commit()\n                cursor.close()\n                conn.close()\n                \n                flash('Image processed with Unified OCR! See results below.', 'success')\n                return redirect(url_for('admin_upload_meter_image', consumerno=consumerno))\n        \n        # On GET, fetch recent readings for consumerno\n        if consumerno:\n            conn = get_db_connection()\n            cursor = conn.cursor(dictionary=True)\n            cursor.execute(\"SELECT * FROM meter_readings WHERE consumerno=%s ORDER BY submitted_at DESC LIMIT 10\", (consumerno,))\n            readings = cursor.fetchall()\n            cursor.close()\n            conn.close()\n        \n        return render_template('enhanced_admin_upload.html', \n                              consumerno=consumerno, \n                              recent_readings=readings,\n                              ocr_result=ocr_result,\n                              current_date=datetime.now(),\n                              months=get_month_list(),\n                              tariff_categories=['Domestic', 'Agricultural', 'Commercial', 'Industrial'],\n                              connection_types=['Active', 'Inactive', 'Suspended'])\n\n# =================================================================\n# UTILITY FUNCTIONS\n# =================================================================\n\ndef get_month_list():\n    \"\"\"Get list of month names for dropdown\"\"\"\n    import calendar\n    return list(calendar.month_name)[1:]  # Exclude empty first element\n\ndef calculate_enhanced_bill(tariff_category, units_consumed):\n    \"\"\"Calculate bill based on tariff category and units consumed\"\"\"\n    # Implement your billing logic here\n    # This is a simplified version - replace with your actual calculation\n    \n    if tariff_category == 'Domestic':\n        if units_consumed <= 100:\n            return units_consumed * 3.0\n        elif units_consumed <= 200:\n            return 100 * 3.0 + (units_consumed - 100) * 4.5\n        else:\n            return 100 * 3.0 + 100 * 4.5 + (units_consumed - 200) * 6.0\n    elif tariff_category == 'Agricultural':\n        return units_consumed * 2.0  # Subsidized rate\n    elif tariff_category == 'Commercial':\n        return units_consumed * 8.0\n    elif tariff_category == 'Industrial':\n        return units_consumed * 10.0\n    else:\n        return units_consumed * 5.0  # Default rate\n\n# =================================================================\n# API ENDPOINTS FOR ENHANCED OCR\n# =================================================================\n\ndef enhanced_ocr_api_routes(app):\n    \"\"\"Add enhanced OCR API routes\"\"\"\n    \n    @app.route('/api/unified_ocr_extract', methods=['POST'])\n    def unified_ocr_extract_api():\n        \"\"\"API endpoint for Unified OCR extraction with auto-fill data\"\"\"\n        if 'image' not in request.files:\n            return jsonify({'error': 'No image file provided'}), 400\n        \n        file = request.files['image']\n        if file.filename == '':\n            return jsonify({'error': 'No selected file'}), 400\n        \n        if not file.filename.rsplit('.', 1)[1].lower() in {'jpg', 'jpeg', 'png', 'bmp', 'tiff'}:\n            return jsonify({'error': 'Invalid file type'}), 400\n        \n        if not UNIFIED_OCR_AVAILABLE:\n            return jsonify({'error': 'Unified OCR system not available'}), 503\n        \n        try:\n            # Save temporary file\n            if not os.path.exists(app.config['UPLOAD_FOLDER']):\n                os.makedirs(app.config['UPLOAD_FOLDER'])\n                \n            filename = f\"api_ocr_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}\"\n            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)\n            file.save(filepath)\n            \n            # Extract with Unified OCR\n            result = extract_meter_reading_unified(filepath, debug=False)\n            \n            # Add form auto-fill data\n            if result['success']:\n                form_data = {\n                    'success': True,\n                    'current_reading': result.get('reading'),\n                    'reading_confidence': result.get('confidence', 0),\n                    'processing_time': result.get('processing_time', 0),\n                    'method_used': result.get('method', 'unknown'),\n                    'fallback_used': result.get('fallback_used', False),\n                    'bill_date': datetime.now().strftime('%Y-%m-%d'),\n                    'bill_month': datetime.now().strftime('%B'),\n                    'bill_year': datetime.now().year,\n                    'bill_day': datetime.now().day,\n                    'candidates': result.get('candidates', []),\n                    'raw_text': result.get('raw_text', '')\n                }\n            else:\n                form_data = {\n                    'success': False,\n                    'error': result.get('error', 'OCR extraction failed'),\n                    'processing_time': result.get('processing_time', 0)\n                }\n            \n            # Clean up\n            try:\n                os.remove(filepath)\n            except:\n                pass\n            \n            return jsonify(form_data)\n            \n        except Exception as e:\n            return jsonify({'error': f'OCR processing failed: {str(e)}'}), 500\n    \n    @app.route('/api/compare_ocr_methods', methods=['POST'])\n    def compare_ocr_methods_api():\n        \"\"\"API endpoint to compare different OCR methods on the same image\"\"\"\n        if 'image' not in request.files:\n            return jsonify({'error': 'No image file provided'}), 400\n        \n        if not UNIFIED_OCR_AVAILABLE:\n            return jsonify({'error': 'Unified OCR system not available'}), 503\n        \n        try:\n            file = request.files['image']\n            filename = f\"compare_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}\"\n            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)\n            file.save(filepath)\n            \n            # Compare OCR methods\n            comparison = compare_ocr_methods(filepath, debug=False)\n            \n            # Clean up\n            try:\n                os.remove(filepath)\n            except:\n                pass\n            \n            return jsonify(comparison)\n            \n        except Exception as e:\n            return jsonify({'error': f'Comparison failed: {str(e)}'}), 500"