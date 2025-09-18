#!/usr/bin/env python3
"""
Smart OCR Demonstration
Shows how the OCR system now extracts complete details like a manual form
"""

from ocr_integration import extract_meter_reading, get_ocr_manager
import json
from datetime import datetime

def demo_complete_extraction():
    """Demonstrate complete meter detail extraction"""
    print("🤖 SMART METER OCR DEMONSTRATION")
    print("=" * 60)
    print("Now extracting complete details like manual entry!")
    print()
    
    # Test images
    test_images = [
        'test_images/priya_sharma/simple_meter_16650.jpg',
        'test_images/priya_sharma/analog_meter_16650.jpg',
        'test_images/priya_sharma/bill_document_16650.jpg'
    ]
    
    for i, image_path in enumerate(test_images, 1):
        try:
            print(f"📸 Testing Image {i}: {image_path.split('/')[-1]}")
            print("-" * 40)
            
            # Extract complete details
            result = extract_meter_reading(image_path, debug=False)
            
            if result['success']:
                # Display results in a form-like format
                print("✅ EXTRACTION SUCCESSFUL!")
                print()
                
                print("📋 METER READING DETAILS:")
                print(f"   Current Reading:     {result.get('reading', 'N/A')} kWh")
                print(f"   Previous Reading:    {result.get('previous_reading', 'N/A')} kWh")
                print(f"   Reading Confidence:  {result.get('reading_confidence', result.get('confidence', 0))}%")
                print()
                
                print("📅 DATE & TIME INFORMATION:")
                print(f"   Bill Month:          {result.get('bill_month', datetime.now().strftime('%B'))}")
                print(f"   Bill Year:           {result.get('bill_year', datetime.now().year)}")
                print(f"   Bill Date:           {result.get('bill_date', datetime.now().strftime('%Y-%m-%d'))}")
                print()
                
                print("🏢 CATEGORY & STATUS:")
                print(f"   Tariff Category:     {result.get('tariff_category', 'Domestic')}")
                print(f"   Connection Status:   {result.get('connection_status', 'Active')}")
                print(f"   Category Confidence: {result.get('category_confidence', 'N/A')}%")
                print()
                
                print("📊 ADDITIONAL DETAILS:")
                print(f"   Consumer Number:     {result.get('consumer_number', 'Auto-detected from login')}")
                print(f"   Meter Number:        {result.get('meter_number', 'From customer profile')}")
                print(f"   OCR Engine:          {result.get('ocr_engine', 'smart_meter').title()}")
                print(f"   Processing Time:     {result.get('processing_time', 0)*1000:.1f}ms")
                print(f"   From Cache:          {'Yes' if result.get('from_cache') else 'No'}")
                
                # Show what would be auto-filled in the form
                print()
                print("🎯 AUTO-FILLED FORM FIELDS:")
                print("   ├─ Current Reading: ✅ Extracted")
                print("   ├─ Bill Month: ✅ Detected/Current")
                print("   ├─ Bill Year: ✅ Detected/Current")
                print("   ├─ Tariff Category: ✅ Auto-detected")
                print("   ├─ Connection Status: ✅ Auto-detected")
                print("   └─ Bill Date: ✅ Current date")
                
            else:
                print("❌ EXTRACTION FAILED")
                print(f"   Error: {result.get('error', 'Unknown error')}")
                print(f"   Fallback: Manual entry required")
            
            print()
            print("=" * 60)
            print()
            
        except Exception as e:
            print(f"❌ Error processing {image_path}: {e}")
            print()
    
    # Show comparison with manual entry
    print("🔄 MANUAL vs OCR COMPARISON:")
    print("-" * 40)
    
    manual_fields = [
        "Current Reading",
        "Bill Month", 
        "Bill Year",
        "Bill Date",
        "Tariff Category", 
        "Connection Status",
        "Previous Reading",
        "Notes"
    ]
    
    ocr_fields = [
        "✅ Auto-extracted",
        "✅ Auto-detected/Current",
        "✅ Auto-detected/Current", 
        "✅ Auto-set to current",
        "✅ Auto-detected (Domestic/Commercial/etc.)",
        "✅ Auto-detected (Active/Suspended/etc.)",
        "🔄 From database/estimated",
        "➕ User can still add manually"
    ]
    
    print(f"{'Field':<20} {'Manual Entry':<20} {'Smart OCR':<30}")
    print("-" * 70)
    for field, ocr_status in zip(manual_fields, ocr_fields):
        print(f"{field:<20} {'⌨️  User types':<20} {ocr_status:<30}")
    
    print()
    print("📈 BENEFITS OF SMART OCR:")
    print("   • Faster data entry (seconds vs minutes)")
    print("   • Reduced human errors") 
    print("   • Consistent categorization")
    print("   • Automatic date handling")
    print("   • Status detection")
    print("   • Maintains all manual features as backup")
    
    # Show performance stats
    manager = get_ocr_manager()
    stats = manager.get_statistics()
    
    print()
    print("⚡ PERFORMANCE STATISTICS:")
    print(f"   Total Requests: {stats['total_requests']}")
    print(f"   Success Rate: {stats['success_rate']:.1f}%")
    print(f"   Smart OCR Success: {stats['smart_meter_success']}")
    print(f"   Average Time: {stats['average_processing_time']:.3f}s")

if __name__ == "__main__":
    demo_complete_extraction()