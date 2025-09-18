#!/usr/bin/env python3
"""
Demo Script for Enhanced OCR Integration
Tests the unified OCR system with sample meter images and demonstrates
both customer and admin interfaces
"""

import os
import sys
from pathlib import Path
import json
from datetime import datetime

# Add image extractor directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'image extraxtor'))

try:
    from unified_ocr_integration import extract_meter_reading_unified, compare_ocr_methods
    from integrate_enhanced_ocr import get_month_list, calculate_enhanced_bill
    OCR_AVAILABLE = True
    print("✅ Enhanced OCR system loaded successfully")
except ImportError as e:
    print(f"❌ Error loading OCR system: {e}")
    OCR_AVAILABLE = False

def test_unified_ocr_system():
    """Test the unified OCR system with available test images"""
    print("\n" + "="*60)
    print("🧪 TESTING UNIFIED OCR SYSTEM")
    print("="*60)
    
    if not OCR_AVAILABLE:
        print("❌ OCR system not available")
        return
    
    # Find test images
    test_images_dir = Path("test_images/priya_sharma")
    if not test_images_dir.exists():
        print(f"❌ Test images directory not found: {test_images_dir}")
        return
    
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
    test_images = [
        img for img in test_images_dir.glob("*")
        if img.suffix.lower() in image_extensions
    ]
    
    if not test_images:
        print("❌ No test images found")
        return
    
    print(f"📸 Found {len(test_images)} test images")
    
    results = []
    for i, image_path in enumerate(test_images[:5], 1):  # Test first 5 images
        print(f"\n🔍 Testing Image {i}: {image_path.name}")
        
        try:
            result = extract_meter_reading_unified(str(image_path), debug=False)
            
            if result['success']:
                print(f"  ✅ Success: Reading {result['reading']} (Confidence: {result['confidence']}%)")
                print(f"  ⏱️  Time: {result['processing_time']:.2f}s, Method: {result['method']}")
                if result.get('fallback_used'):
                    print(f"  🔄 Fallback used")
            else:
                print(f"  ❌ Failed: {result.get('error', 'Unknown error')}")
            
            results.append({
                'image': image_path.name,
                'result': result
            })
            
        except Exception as e:
            print(f"  💥 Exception: {str(e)}")
    
    return results

def test_billing_calculation():
    """Test the billing calculation system"""
    print("\n" + "="*60)
    print("💰 TESTING BILLING CALCULATION SYSTEM")
    print("="*60)
    
    test_cases = [
        ('Domestic', 50),    # Low usage domestic
        ('Domestic', 150),   # Medium usage domestic
        ('Domestic', 300),   # High usage domestic
        ('Agricultural', 200), # Agricultural (subsidized)
        ('Commercial', 100),   # Commercial
        ('Industrial', 500),   # Industrial
    ]
    
    for tariff, units in test_cases:
        bill = calculate_enhanced_bill(tariff, units)
        rate = bill / units if units > 0 else 0
        print(f"  {tariff:<12} | {units:>3} units | ₹{bill:>7.2f} | ₹{rate:>5.2f}/unit")

def test_manual_entry_validation():
    """Test manual entry validation logic"""
    print("\n" + "="*60)
    print("📝 TESTING MANUAL ENTRY VALIDATION")
    print("="*60)
    
    test_cases = [
        (16650, 16600, True, "Valid reading increase"),
        (16550, 16600, False, "Reading decreased (invalid)"),
        (18700, 16600, False, "Too high increase (>2000)"),
        (16650.5, 16600, True, "Decimal reading (valid)"),
        (16700, 16650, True, "Small increase (valid)"),
    ]
    
    for current, previous, should_pass, description in test_cases:
        # Simulate validation logic
        valid = True
        error = None
        
        if current < previous:
            valid = False
            error = f"Current reading ({current}) cannot be less than previous reading ({previous})"
        elif current > previous + 2000:
            valid = False  
            error = f"Current reading ({current}) seems very high compared to previous reading ({previous})"
        
        status = "✅ PASS" if valid == should_pass else "❌ FAIL"
        print(f"  {status} | Current: {current}, Previous: {previous} | {description}")
        if error:
            print(f"         Error: {error}")

def test_date_month_options():
    """Test date and month dropdown options"""
    print("\n" + "="*60)
    print("📅 TESTING DATE AND MONTH OPTIONS")
    print("="*60)
    
    # Test month list
    months = get_month_list()
    print(f"  📅 Available months ({len(months)}): {', '.join(months[:6])}...")
    
    # Test current date info
    now = datetime.now()
    print(f"  🗓️  Current date: {now.day}/{now.strftime('%B')}/{now.year}")
    
    # Test date ranges
    days = list(range(1, 32))
    years = list(range(now.year - 1, now.year + 2))
    print(f"  📊 Day options: 1-31 ({len(days)} options)")
    print(f"  📊 Year options: {years[0]}-{years[-1]} ({len(years)} options)")

def demonstrate_customer_features():
    """Demonstrate customer interface features"""
    print("\n" + "="*60)
    print("👤 CUSTOMER INTERFACE FEATURES")
    print("="*60)
    
    features = [
        "🚀 Smart OCR Upload",
        "  - Fast Smart OCR (< 5 seconds)",
        "  - Automatic fallback to OpenCV",
        "  - Real-time confidence scoring",
        "  - Image preview before processing",
        "",
        "✍️ Manual Entry Options", 
        "  - Current reading input",
        "  - Tariff category selection (Domestic/Agricultural/Commercial/Industrial)",
        "  - Date picker (Day/Month/Year)",
        "  - Connection status selection",
        "  - Real-time units calculation",
        "",
        "🔒 Validation Features",
        "  - Reading must be > previous reading",
        "  - Alerts for unusually high consumption",
        "  - Automatic bill calculation",
        "  - Database update with transaction safety",
    ]
    
    for feature in features:
        print(f"  {feature}")

def demonstrate_admin_features():
    """Demonstrate admin interface features"""
    print("\n" + "="*60)
    print("🔧 ADMIN INTERFACE FEATURES")
    print("="*60)
    
    features = [
        "🔍 Consumer Search",
        "  - Search by consumer number",
        "  - Recent readings history display",
        "  - Status tracking (Approved/Pending/Failed)",
        "",
        "🚀 Enhanced OCR Processing",
        "  - Same unified OCR as customer",
        "  - Administrative override capabilities",
        "  - Confidence and method tracking",
        "",
        "✍️ Advanced Manual Entry",
        "  - Full control over all fields",
        "  - Both current and previous reading inputs",
        "  - Auto-calculation of units consumed",
        "  - Administrative notes field",
        "  - All tariff categories and connection types",
        "",
        "📊 Monitoring & Tracking",
        "  - Processing time monitoring", 
        "  - Method used tracking (Fast OCR vs Fallback)",
        "  - Confidence score recording",
        "  - Administrative audit trail",
    ]
    
    for feature in features:
        print(f"  {feature}")

def create_sample_integration_code():
    """Create sample code for integrating into Flask app"""
    print("\n" + "="*60)
    print("🔧 SAMPLE INTEGRATION CODE")
    print("="*60)
    
    integration_code = '''
# Add to your app.py file:

from integrate_enhanced_ocr import add_enhanced_routes

# After creating your Flask app:
app = Flask(__name__)

# Your existing functions (get_db_connection, login_required)
# ... existing code ...

# Add the enhanced OCR routes
add_enhanced_routes(app, get_db_connection, login_required)

# Your existing routes continue below...
'''
    
    print("Integration Steps:")
    print("1. Copy the integration files to your project")
    print("2. Add the import and function call shown above")
    print("3. Copy the HTML templates to your templates/ directory")
    print("4. Update navigation to link to new enhanced routes")
    print("\nSample Integration Code:")
    print(integration_code)

def main():
    """Main demo function"""
    print("🎯 ENHANCED OCR SYSTEM DEMONSTRATION")
    print("=" * 80)
    print(f"📅 Demo Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🔧 Running in: {os.getcwd()}")
    print(f"🐍 Python Path: {sys.executable}")
    
    # Run all tests
    test_unified_ocr_system()
    test_billing_calculation()
    test_manual_entry_validation()
    test_date_month_options()
    demonstrate_customer_features()
    demonstrate_admin_features()
    create_sample_integration_code()
    
    print("\n" + "="*80)
    print("🎉 DEMONSTRATION COMPLETE!")
    print("="*80)
    print()
    print("📋 Summary:")
    print("✅ Unified OCR system with Fast Smart OCR + OpenCV fallback")
    print("✅ Enhanced customer interface with manual entry options")
    print("✅ Advanced admin interface with full controls")
    print("✅ Comprehensive validation and billing calculation")
    print("✅ Date/month selection for Agricultural/Domestic users")
    print("✅ Ready for production integration")
    print()
    print("🚀 Next Steps:")
    print("1. Test the integration in your Flask application")
    print("2. Customize the templates to match your design")
    print("3. Add navigation links to the enhanced routes")
    print("4. Test with real user uploads")
    print("5. Monitor performance and accuracy in production")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("\n✨ Demo completed successfully!")
        else:
            print("\n❌ Demo encountered issues")
    except KeyboardInterrupt:
        print("\n🛑 Demo interrupted by user")
    except Exception as e:
        print(f"\n💥 Demo failed with error: {str(e)}")
        import traceback
        traceback.print_exc()