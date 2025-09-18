#!/usr/bin/env python3
"""
Test Fast Smart OCR Integration
"""

from ocr_integration import get_ocr_manager
import os

def test_fast_integration():
    print("🚀 TESTING FAST SMART OCR INTEGRATION")
    print("=" * 50)
    
    # Get the OCR manager
    manager = get_ocr_manager()
    
    # Find a test image
    test_folders = ['test_images/priya_sharma', 'uploads', 'test_images']
    test_image = None
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in sorted(os.listdir(folder)):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    test_image = os.path.join(folder, file)
                    break
            if test_image:
                break
    
    if not test_image:
        print("❌ No test images found!")
        return
    
    print(f"📸 Testing with: {os.path.basename(test_image)}")
    print()
    
    # Test the extraction
    result = manager.extract_meter_reading(test_image, debug=True)
    
    print()
    print("📊 RESULTS:")
    if result['success']:
        print(f"✅ Success: {result.get('reading')} kWh")
        print(f"   OCR Engine: {result.get('ocr_engine', 'Unknown')}")
        print(f"   Processing Time: {result.get('processing_time', 0)*1000:.0f}ms")
        print(f"   Category: {result.get('tariff_category', 'N/A')}")
        print(f"   Status: {result.get('connection_status', 'N/A')}")
        if result.get('notes'):
            print(f"   Notes: {result['notes']}")
    else:
        print(f"❌ Failed: {result.get('error', 'Unknown error')}")
        print(f"   Processing Time: {result.get('processing_time', 0)*1000:.0f}ms")
    
    print()
    print("📈 STATISTICS:")
    manager.print_statistics()

if __name__ == "__main__":
    test_fast_integration()