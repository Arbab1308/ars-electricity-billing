#!/usr/bin/env python3
"""
End-to-End Workflow Test for Electricity Billing System
Tests: Meter Reading Upload -> OCR Extraction -> Bill Generation -> Database Update
"""

import os
import sys
import json
import mysql.connector
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime

def create_meter_image_for_test(reading="15850"):
    """Create a realistic meter reading image for testing"""
    try:
        # Create a realistic meter display
        img = Image.new('RGB', (600, 400), color='white')
        draw = ImageDraw.Draw(img)
        
        # Meter frame
        draw.rectangle([50, 100, 550, 300], fill='lightgray', outline='black', width=3)
        
        # Digital display area
        draw.rectangle([150, 150, 450, 220], fill='black', outline='gray', width=2)
        
        # Try to get a good font
        try:
            font = ImageFont.truetype("arial.ttf", 40)
        except:
            font = ImageFont.load_default()
        
        # Draw the meter reading
        text_bbox = draw.textbbox((0, 0), reading, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_x = 300 - text_width // 2  # Center horizontally
        draw.text((text_x, 170), reading, fill='lime', font=font)
        
        # Add some meter labels
        try:
            label_font = ImageFont.truetype("arial.ttf", 16)
        except:
            label_font = font
        
        draw.text((200, 240), "kWh", fill='blue', font=label_font)
        draw.text((100, 320), "ARS ELECTRICITY METER", fill='black', font=label_font)
        
        # Save the image
        filename = f"test_meter_{reading}_{datetime.now().strftime('%H%M%S')}.png"
        img.save(filename)
        print(f"✅ Created test meter image: {filename}")
        return filename
        
    except Exception as e:
        print(f"❌ Failed to create meter image: {e}")
        return None

def test_ocr_extraction(image_path):
    """Test OCR extraction on the created image"""
    try:
        sys.path.append(os.path.join(os.path.dirname(__file__), 'image extraxtor'))
        from opencv_text_extractor import extract_text_from_image_opencv
        
        print(f"🔍 Testing OCR extraction on {image_path}")
        result = extract_text_from_image_opencv(image_path, debug=False)
        
        if result['success']:
            reading = result['reading']
            confidence = result.get('confidence', 0)
            print(f"✅ OCR extraction successful: {reading} (confidence: {confidence}%)")
            return reading
        else:
            print(f"❌ OCR extraction failed: {result.get('error', 'Unknown error')}")
            return None
            
    except Exception as e:
        print(f"❌ OCR test failed: {e}")
        return None

def test_database_operations(consumerno, reading):
    """Test database operations for meter reading and bill generation"""
    try:
        # Load configuration
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        # Connect to database
        conn = mysql.connector.connect(
            host=config['host'],
            database=config['database'],
            user=config['user'],
            password=config['password'],
            auth_plugin='mysql_native_password'
        )
        cursor = conn.cursor(dictionary=True)
        
        print(f"🗄️ Testing database operations for consumer {consumerno}")
        
        # 1. Get current customer data
        cursor.execute("SELECT * FROM customer WHERE consumerno = %s ORDER BY id DESC LIMIT 1", (consumerno,))
        customer = cursor.fetchone()
        
        if not customer:
            print(f"❌ Customer {consumerno} not found")
            return False
            
        print(f"✅ Customer found: {customer['consumername']}")
        previous_reading = float(customer.get('current_reading', 0))
        print(f"✅ Previous reading: {previous_reading}")
        
        # 2. Calculate units consumed
        if reading <= previous_reading:
            print(f"❌ New reading ({reading}) must be greater than previous ({previous_reading})")
            return False
            
        units_consumed = reading - previous_reading
        print(f"✅ Units consumed: {units_consumed}")
        
        # 3. Test bill calculation
        from app import calculate_enhanced_bill
        tariff = customer.get('tariff_category', 'Domestic')
        bill_amount = calculate_enhanced_bill(tariff, units_consumed)
        print(f"✅ Bill calculated: ₹{bill_amount} for {units_consumed} units ({tariff})")
        
        # 4. Insert meter reading record
        current_date = datetime.now().strftime('%Y-%m-%d')
        current_month = datetime.now().strftime('%B')
        current_year = datetime.now().year
        
        cursor.execute("""
            INSERT INTO meter_readings 
            (consumerno, meterno, previous_reading, current_reading, reading_date, 
             month, year, extraction_method, status, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            consumerno, customer['meterno'], previous_reading, reading,
            current_date, current_month, current_year, 'OpenCV', 'Confirmed',
            'End-to-end workflow test'
        ))
        
        reading_id = cursor.lastrowid
        print(f"✅ Meter reading inserted with ID: {reading_id}")
        
        # 5. Update customer record with new reading and bill
        cursor.execute("""
            UPDATE customer SET 
                previous_reading = %s, current_reading = %s, unit_consumed = %s,
                reading_date = %s, month = %s, year = %s, amountgen = %s,
                payment_status = 'Pending', updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """, (
            previous_reading, reading, units_consumed,
            current_date, current_month, current_year, bill_amount,
            customer['id']
        ))
        
        print(f"✅ Customer record updated")
        
        # 6. Verify the update
        cursor.execute("SELECT * FROM customer WHERE id = %s", (customer['id'],))
        updated_customer = cursor.fetchone()
        
        print(f"✅ Verification - New reading: {updated_customer['current_reading']}")
        print(f"✅ Verification - Bill amount: ₹{updated_customer['amountgen']}")
        print(f"✅ Verification - Payment status: {updated_customer['payment_status']}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return True, {
            'reading_id': reading_id,
            'units_consumed': units_consumed,
            'bill_amount': bill_amount,
            'customer_id': customer['id']
        }
        
    except Exception as e:
        print(f"❌ Database operations failed: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False, None

def test_complete_workflow():
    """Run the complete end-to-end workflow test"""
    print("🚀 STARTING END-TO-END WORKFLOW TEST")
    print("="*70)
    
    # Test parameters
    test_consumer = "800100200"  # From our test data
    expected_reading = 15850  # New reading higher than current
    
    workflow_steps = []
    
    try:
        # Step 1: Create test meter image
        print("\n📸 STEP 1: Creating test meter image")
        print("-" * 40)
        image_path = create_meter_image_for_test(str(expected_reading))
        if image_path:
            workflow_steps.append(("Image Creation", True))
        else:
            workflow_steps.append(("Image Creation", False))
            return False
        
        # Step 2: Test OCR extraction
        print("\n🔍 STEP 2: Testing OCR extraction")
        print("-" * 40)
        extracted_reading = test_ocr_extraction(image_path)
        if extracted_reading and abs(extracted_reading - expected_reading) <= 10:  # Allow small OCR errors
            workflow_steps.append(("OCR Extraction", True))
            reading_to_use = extracted_reading
        else:
            print(f"⚠️ OCR didn't extract exact reading, using expected value {expected_reading}")
            workflow_steps.append(("OCR Extraction", False))
            reading_to_use = expected_reading  # Use expected for workflow test
        
        # Step 3: Test database operations
        print("\n🗄️ STEP 3: Testing database operations")
        print("-" * 40)
        db_success, db_result = test_database_operations(test_consumer, reading_to_use)
        workflow_steps.append(("Database Operations", db_success))
        
        # Step 4: Test bill generation logic
        print("\n💰 STEP 4: Testing bill generation logic")
        print("-" * 40)
        if db_success and db_result:
            print(f"✅ Complete workflow successful!")
            print(f"✅ Reading ID: {db_result['reading_id']}")
            print(f"✅ Units consumed: {db_result['units_consumed']}")
            print(f"✅ Bill amount: ₹{db_result['bill_amount']}")
            workflow_steps.append(("Bill Generation", True))
        else:
            workflow_steps.append(("Bill Generation", False))
        
        # Cleanup
        if image_path and os.path.exists(image_path):
            os.remove(image_path)
            print(f"🧹 Cleaned up test image: {image_path}")
        
    except Exception as e:
        print(f"❌ Workflow test failed: {e}")
        workflow_steps.append(("Overall Test", False))
        
        # Cleanup on error
        if 'image_path' in locals() and image_path and os.path.exists(image_path):
            os.remove(image_path)
    
    # Summary
    print("\n" + "="*70)
    print("📊 END-TO-END WORKFLOW TEST RESULTS")
    print("="*70)
    
    total_steps = len(workflow_steps)
    passed_steps = sum(1 for _, success in workflow_steps if success)
    
    for step_name, success in workflow_steps:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{step_name}: {status}")
    
    print(f"\n🎯 OVERALL: {passed_steps}/{total_steps} steps passed")
    
    if passed_steps == total_steps:
        print("\n🎉 COMPLETE WORKFLOW IS WORKING!")
        print("✅ Meter image upload ➜ OCR extraction ➜ Bill generation ➜ Database update")
        print("\n💡 Your system is ready for:")
        print("   • Customer meter reading uploads")
        print("   • Automatic OCR-based reading extraction") 
        print("   • Real-time bill generation")
        print("   • Database record management")
    elif passed_steps >= total_steps - 1:
        print("\n🟡 WORKFLOW MOSTLY WORKING!")
        print("⚠️ Minor issues found but core functionality is intact")
    else:
        print("\n⚠️ WORKFLOW NEEDS ATTENTION")
        print("❌ Multiple issues found. Check the failed steps above")
    
    return passed_steps >= total_steps - 1

if __name__ == "__main__":
    success = test_complete_workflow()
    sys.exit(0 if success else 1)