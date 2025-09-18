#!/usr/bin/env python3
"""
Integration Script for Enhanced OCR Routes
This script modifies your existing app.py to integrate the unified OCR system
with manual entry options for both customer and admin interfaces.
"""

import os
import sys
import calendar
from datetime import datetime, date
from werkzeug.utils import secure_filename
from flask import request, session, flash, redirect, url_for, render_template, jsonify

# Add image extractor directory to path for unified OCR
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'image extraxtor'))

try:
    from unified_ocr_integration import extract_meter_reading_unified, compare_ocr_methods
    UNIFIED_OCR_AVAILABLE = True
    print("✅ Unified OCR system loaded successfully")
except ImportError as e:
    print(f"⚠️  Warning: Unified OCR not available: {e}")
    UNIFIED_OCR_AVAILABLE = False

def get_month_list():
    """Get list of month names for dropdown"""
    return list(calendar.month_name)[1:]  # Exclude empty first element

def calculate_enhanced_bill(tariff_category, units_consumed):
    """Calculate bill based on tariff category and units consumed"""
    if tariff_category == 'Domestic':
        if units_consumed <= 100:
            return units_consumed * 3.0
        elif units_consumed <= 200:
            return 100 * 3.0 + (units_consumed - 100) * 4.5
        else:
            return 100 * 3.0 + 100 * 4.5 + (units_consumed - 200) * 6.0
    elif tariff_category == 'Agricultural':
        return units_consumed * 2.0  # Subsidized rate
    elif tariff_category == 'Commercial':
        return units_consumed * 8.0
    elif tariff_category == 'Industrial':
        return units_consumed * 10.0
    else:
        return units_consumed * 5.0  # Default rate

def add_enhanced_routes(app, get_db_connection, login_required):
    """
    Add enhanced OCR routes to existing Flask app
    
    Args:
        app: Flask application instance
        get_db_connection: Database connection function from your app
        login_required: Login required decorator from your app
    """
    
    # =================================================================
    # ENHANCED CUSTOMER ROUTE
    # =================================================================
    
    @app.route('/customer/upload_meter_image_enhanced', methods=['GET', 'POST'])
    @login_required(role="customer")
    def customer_upload_meter_image_enhanced():
        """Enhanced customer meter image upload with unified OCR and manual entry options"""
        last_bill = None
        extracted = None
        error = None
        units_consumed = None
        new_bill = None
        ocr_result = None
        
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
                        error = f"Current reading ({current_reading}) cannot be less than previous reading ({previous_reading})"
                    elif current_reading > previous_reading + 2000:
                        error = f"Current reading ({current_reading}) seems very high compared to previous reading ({previous_reading}). Please verify."
                    else:
                        units_consumed = round(current_reading - previous_reading, 2)
                        
                        # Calculate bill
                        new_bill = calculate_enhanced_bill(tariff_category, units_consumed)
                        
                        # Update database with manual entry
                        cursor.execute("""
                            UPDATE customer SET 
                                current_reading=%s, 
                                unit_consumed=%s, 
                                previous_reading=%s,
                                amountgen=%s,
                                tariff_category=%s,
                                updated_at=CURRENT_TIMESTAMP
                            WHERE consumerno=%s AND month=%s AND year=%s
                        """, (
                            current_reading, units_consumed, previous_reading, new_bill, tariff_category,
                            session['consumerno'], bill_month, bill_year
                        ))
                        
                        if cursor.rowcount == 0:
                            # Create new record if current month doesn't exist
                            cursor.execute("""
                                INSERT INTO customer 
                                (consumerno, meterno, consumername, current_reading, previous_reading, 
                                 unit_consumed, month, year, amountgen, payment_status, tariff_category)
                                SELECT consumerno, meterno, consumername, %s, %s, %s, %s, %s, %s, 'Pending', %s
                                FROM customer WHERE consumerno=%s LIMIT 1
                            """, (
                                current_reading, previous_reading, units_consumed,
                                bill_month, bill_year, new_bill, tariff_category,
                                session['consumerno']
                            ))
                        
                        conn.commit()
                        
                        flash(f'✅ Manual entry successful: Reading {current_reading}, Units consumed: {units_consumed}', 'success')
                        extracted = current_reading
                        
                except ValueError as ve:
                    error = f"Invalid input: {str(ve)}"
                except Exception as e:
                    error = f"Manual entry failed: {str(e)}"
                    
            elif 'image' in request.files:
                # Handle image upload with Unified OCR
                file = request.files['image']
                if file and file.filename.rsplit('.', 1)[1].lower() in {'jpg', 'jpeg', 'png', 'bmp', 'tiff'}:
                    if not os.path.exists(app.config['UPLOAD_FOLDER']):
                        os.makedirs(app.config['UPLOAD_FOLDER'])
                        
                    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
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
                                    error = f"OCR extracted {reading}, but this is less than your previous reading ({previous_reading}). Please verify the meter image."
                                elif reading > previous_reading + 2000:
                                    error = f"OCR extracted {reading}, which seems very high compared to your previous reading ({previous_reading}). Please verify or enter manually."
                                elif reading > 10000000:
                                    error = f"OCR extracted {reading}, which seems unrealistic. Please verify the image quality."
                                else:
                                    units_consumed = round(reading - previous_reading, 2)
                                    
                                    if units_consumed > 1500:
                                        error = f"OCR extracted reading ({reading}) indicates very high consumption of {units_consumed} units. Please verify."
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
                                        
                                        # Success message with method info
                                        method_emoji = "🚀" if method == 'fast_smart_ocr' else "🔄"
                                        fallback_text = " (with fallback)" if fallback_used else ""
                                        flash(f'{method_emoji} Unified OCR successful{fallback_text}: Reading {reading} extracted with {confidence}% confidence in {processing_time:.2f}s', 'success')
                                        
                            else:
                                error = f"Unified OCR failed: {ocr_result.get('error', 'Unknown error')}"
                                flash(f"❌ OCR extraction failed. {error}. Please try manual entry.", 'danger')
                                
                        except Exception as e:
                            error = f"OCR processing error: {str(e)}"
                            flash(f"❌ OCR system error: {error}", 'danger')
                    else:
                        error = "OCR system not available. Please use manual entry."
                        flash("❌ OCR system not available. Please use manual entry.", 'warning')
                    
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
    # ENHANCED ADMIN ROUTE
    # =================================================================
    
    @app.route('/admin/upload_meter_image_enhanced', methods=['GET', 'POST'])
    @login_required(role="operator")
    def admin_upload_meter_image_enhanced():
        """Enhanced admin meter image upload with unified OCR and manual options"""
        if session.get('branch') not in ['ADMIN', 'BILL GENERATION']:
            flash("Access denied: only ADMIN or BILL GENERATION can use this tool.", "danger")
            return redirect(url_for('login'))
        
        consumerno = request.form.get('consumerno') or request.args.get('consumerno')
        readings = []
        ocr_result = None
        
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
                        
                        manual_entry_text = f"Manual Entry by Admin:\\nCurrent: {current_reading}\\nPrevious: {previous_reading}\\nUnits: {units_consumed}\\nCategory: {tariff_category}\\nType: {connection_type}\\nDate: {bill_day}/{bill_month}/{bill_year}\\nNotes: {admin_notes}"
                        
                        cursor.execute(
                            "INSERT INTO meter_readings (consumerno, image_filename, extracted_reading, status, extraction_method, ocr_confidence, admin_notes) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                            (consumerno, 'manual_entry', manual_entry_text, 'Approved', 'Manual_Entry', 100, admin_notes)
                        )
                        conn.commit()
                        cursor.close()
                        conn.close()
                        
                        flash(f'✅ Manual entry successful for consumer {consumerno}: Reading {current_reading}, Units {units_consumed}', 'success')
                    else:
                        flash(f'❌ Invalid readings: Current ({current_reading}) must be >= Previous ({previous_reading})', 'danger')
                        
                except ValueError as ve:
                    flash(f'❌ Invalid input: {str(ve)}', 'danger')
                except Exception as e:
                    flash(f'❌ Manual entry failed: {str(e)}', 'danger')
                    
            elif 'image' in request.files and 'bulk_csv' not in request.files:
                # Handle single image upload with Unified OCR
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
                            
                            method_emoji = "🚀" if method == 'fast_smart_ocr' else "🔄"
                            fallback_text = " (with fallback)" if fallback_used else ""
                            
                            text = f"Unified OCR Reading: {reading} (Confidence: {confidence}%)\\nMethod: {method}{fallback_text}\\nProcessing Time: {processing_time:.2f}s\\nRaw: {ocr_result.get('raw_text', '')}"
                            
                            flash(f'{method_emoji} Unified OCR successful{fallback_text}: Reading {reading} detected with {confidence}% confidence in {processing_time:.2f}s', 'success')
                        else:
                            text = f"Unified OCR Error: {ocr_result.get('error', 'Unknown error')}\\nProcessing Time: {ocr_result.get('processing_time', 0):.2f}s"
                            flash(f"❌ Unified OCR failed: {ocr_result.get('error', 'Unknown error')}", 'danger')
                            
                    except Exception as e:
                        ocr_result = {
                            'success': False,
                            'error': f'Unified OCR system error: {str(e)}',
                            'reading': None,
                            'confidence': 0,
                            'processing_time': 0
                        }
                        text = f"Unified OCR Error: {str(e)}"
                        flash(f"❌ OCR system error: {str(e)}", 'danger')
                else:
                    text = "Unified OCR system not available"
                    flash("❌ OCR system not available. Please use manual entry.", 'warning')
                
                # Store result in database
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO meter_readings (consumerno, image_filename, extracted_reading, status, extraction_method, ocr_confidence) VALUES (%s, %s, %s, %s, %s, %s)",
                    (consumerno, filename, text, 'Pending', 'Unified_OCR', ocr_result.get('confidence', 0) if ocr_result else 0)
                )
                conn.commit()
                cursor.close()
                conn.close()
                
                flash('Image processed with Unified OCR! See results below.', 'success')
                return redirect(url_for('admin_upload_meter_image_enhanced', consumerno=consumerno))
        
        # On GET, fetch recent readings for consumerno
        if consumerno:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM meter_readings WHERE consumerno=%s ORDER BY submitted_at DESC LIMIT 10", (consumerno,))
            readings = cursor.fetchall()
            cursor.close()
            conn.close()
        
        return render_template('enhanced_admin_upload.html', 
                              consumerno=consumerno, 
                              recent_readings=readings,
                              ocr_result=ocr_result,
                              current_date=datetime.now(),
                              months=get_month_list(),
                              tariff_categories=['Domestic', 'Agricultural', 'Commercial', 'Industrial'],
                              connection_types=['Active', 'Inactive', 'Suspended'])
    
    # =================================================================
    # ENHANCED API ROUTES
    # =================================================================
    
    @app.route('/api/unified_ocr_extract', methods=['POST'])
    def unified_ocr_extract_api():
        """API endpoint for Unified OCR extraction with auto-fill data"""
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400
        
        if not file.filename.rsplit('.', 1)[1].lower() in {'jpg', 'jpeg', 'png', 'bmp', 'tiff'}:
            return jsonify({'error': 'Invalid file type'}), 400
        
        if not UNIFIED_OCR_AVAILABLE:
            return jsonify({'error': 'Unified OCR system not available'}), 503
        
        try:
            # Save temporary file
            if not os.path.exists(app.config['UPLOAD_FOLDER']):
                os.makedirs(app.config['UPLOAD_FOLDER'])
                
            filename = f"api_ocr_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secure_filename(file.filename)}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Extract with Unified OCR
            result = extract_meter_reading_unified(filepath, debug=False)
            
            # Add form auto-fill data
            if result['success']:
                form_data = {
                    'success': True,
                    'current_reading': result.get('reading'),
                    'reading_confidence': result.get('confidence', 0),
                    'processing_time': result.get('processing_time', 0),
                    'method_used': result.get('method', 'unknown'),
                    'fallback_used': result.get('fallback_used', False),
                    'bill_date': datetime.now().strftime('%Y-%m-%d'),
                    'bill_month': datetime.now().strftime('%B'),
                    'bill_year': datetime.now().year,
                    'bill_day': datetime.now().day,
                    'candidates': result.get('candidates', []),
                    'raw_text': result.get('raw_text', '')
                }
            else:
                form_data = {
                    'success': False,
                    'error': result.get('error', 'OCR extraction failed'),
                    'processing_time': result.get('processing_time', 0)
                }
            
            # Clean up
            try:
                os.remove(filepath)
            except:
                pass
            
            return jsonify(form_data)
            
        except Exception as e:
            return jsonify({'error': f'OCR processing failed: {str(e)}'}), 500
    
    print("✅ Enhanced OCR routes added successfully!")
    print("📌 New routes available:")
    print("   - /customer/upload_meter_image_enhanced (Customer with OCR + Manual)")
    print("   - /admin/upload_meter_image_enhanced (Admin with OCR + Manual)")
    print("   - /api/unified_ocr_extract (API for OCR extraction)")

# Example usage and instructions
if __name__ == "__main__":
    print("🔧 Enhanced OCR Integration Script")
    print("=" * 50)
    print()
    print("To integrate this into your existing Flask app:")
    print()
    print("1. In your app.py, add this import:")
    print("   from integrate_enhanced_ocr import add_enhanced_routes")
    print()
    print("2. After creating your Flask app and defining get_db_connection and login_required:")
    print("   add_enhanced_routes(app, get_db_connection, login_required)")
    print()
    print("3. Copy the template files:")
    print("   - templates/enhanced_customer_upload.html")
    print("   - templates/enhanced_admin_upload.html")
    print()
    print("4. Update your navigation to link to the new enhanced routes:")
    print("   - /customer/upload_meter_image_enhanced")
    print("   - /admin/upload_meter_image_enhanced")
    print()
    print("5. The system will automatically use the unified OCR integration")
    print("   with fast processing and fallback capabilities.")
    print()
    print("🎉 Ready to enhance your OCR system!")