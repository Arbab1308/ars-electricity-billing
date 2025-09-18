#!/usr/bin/env python3
"""
Smart OCR Selective Demo - Shows Selective Auto-Fill Functionality
Demonstrates which fields are auto-filled and which remain manual
"""

import os
import sys
import json
from datetime import datetime

# Add the OCR path
sys.path.append('image extraxtor')

try:
    from ocr_integration import get_ocr_manager
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

def test_selective_auto_fill():
    """Test the selective auto-fill functionality"""
    print("🎯 SMART OCR SELECTIVE AUTO-FILL DEMONSTRATION")
    print("=" * 70)
    print("Testing which fields get auto-filled vs manual entry")
    print()
    
    if not OCR_AVAILABLE:
        print("❌ OCR system not available!")
        return
    
    # Find test images
    test_folders = ['test_images/priya_sharma', 'uploads', 'test_images']
    test_images = []
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in sorted(os.listdir(folder)):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    test_images.append(os.path.join(folder, file))
                    if len(test_images) >= 2:
                        break
            if test_images:
                break
    
    if not test_images:
        print("❌ No test images found!")
        return
    
    # Test each image
    manager = get_ocr_manager()
    
    for i, image_path in enumerate(test_images):
        print(f"📸 Testing Image {i+1}: {os.path.basename(image_path)}")
        print("-" * 50)
        
        # Extract using Smart OCR
        result = manager.extract_meter_reading(image_path, debug=False)
        
        if result['success']:
            print("✅ SMART OCR EXTRACTION SUCCESSFUL!")
            print()
            
            # Show what WILL be auto-filled
            print("🤖 AUTO-FILLED FIELDS (from OCR):")
            auto_filled = []
            
            if result.get('reading'):
                print(f"   ✅ Current Reading: {result['reading']} kWh (Confidence: {result.get('reading_confidence', 0)}%)")
                auto_filled.append('Current Reading')
            
            if result.get('previous_reading'):
                print(f"   ✅ Previous Reading: {result['previous_reading']} kWh")
                auto_filled.append('Previous Reading')
            else:
                print(f"   📊 Previous Reading: (from database)")
            
            if result.get('tariff_category'):
                print(f"   ✅ Tariff Category: {result['tariff_category']} (Confidence: {result.get('category_confidence', 0)}%)")
                auto_filled.append('Tariff Category')
            
            if result.get('connection_status'):
                print(f"   ✅ Connection Status: {result['connection_status']}")
                auto_filled.append('Connection Status')
            
            if result.get('notes'):
                print(f"   ✅ Notes/Comments: {result['notes']}")
                auto_filled.append('Notes')
            elif result.get('raw_text_summary'):
                print(f"   ✅ Auto-extracted Text: {result['raw_text_summary'][:100]}...")
                auto_filled.append('Text Summary')
            
            print()
            
            # Show what remains MANUAL
            print("📝 MANUAL ENTRY REQUIRED (user must fill):")
            manual_fields = ['Bill Month', 'Bill Year', 'Bill Date']
            for field in manual_fields:
                print(f"   📋 {field}: (User enters for accuracy)")
            print()
            
            # Show form simulation
            print("💻 FORM AUTO-FILL SIMULATION:")
            print("   Current form state after OCR acceptance:")
            print(f"   ┌─ Current Reading: '{result.get('reading', 'N/A')}' [AUTO-FILLED] ✨")
            print(f"   ├─ Previous Reading: '{result.get('previous_reading', '(from DB)')}' [AUTO-FILLED] ✨")
            print(f"   ├─ Bill Month: '[EMPTY - USER ENTERS]' [MANUAL] 📝")
            print(f"   ├─ Bill Year: '[EMPTY - USER ENTERS]' [MANUAL] 📝")
            print(f"   ├─ Bill Date: '[EMPTY - USER ENTERS]' [MANUAL] 📝")
            print(f"   ├─ Tariff Category: '{result.get('tariff_category', 'Domestic')}' [AUTO-FILLED] ✨")
            print(f"   ├─ Connection Status: '{result.get('connection_status', 'Active')}' [AUTO-FILLED] ✨")
            
            if result.get('notes'):
                notes_preview = result['notes'][:50] + '...' if len(result.get('notes', '')) > 50 else result.get('notes', '')
                print(f"   └─ Notes: '{notes_preview}' [AUTO-FILLED] ✨")
            else:
                print(f"   └─ Notes: '[EMPTY - OCR EXTRACTED IF AVAILABLE]' [OPTIONAL] 📝")
            
            print()
            
            # Calculate units if possible
            if result.get('reading') and result.get('previous_reading'):
                units = result['reading'] - result['previous_reading']
                print(f"⚡ CALCULATED UNITS: {units} kWh (Auto-calculated from readings)")
                print()
            
            # Processing details
            print(f"🔧 PROCESSING DETAILS:")
            print(f"   Engine: {result.get('ocr_engine', 'Unknown')}")
            print(f"   Time: {result.get('processing_time', 0)*1000:.0f}ms")
            print(f"   Cache: {'Yes' if result.get('from_cache') else 'No'}")
        
        else:
            print(f"❌ EXTRACTION FAILED: {result.get('error', 'Unknown error')}")
        
        print("=" * 70)
        print()
    
    # Summary
    print("📋 SELECTIVE AUTO-FILL SUMMARY:")
    print("=" * 70)
    print("✅ AUTO-FILLED BY OCR:")
    print("   • Current Reading (from meter/bill image)")
    print("   • Previous Reading (if found in image)")
    print("   • Tariff Category (Domestic/Commercial/Industrial/Agricultural)")
    print("   • Connection Status (Active/Suspended/Disconnected)")
    print("   • Notes/Comments (extracted text observations)")
    print()
    print("📝 MANUAL ENTRY (User Required):")
    print("   • Bill Month (for billing accuracy)")
    print("   • Bill Year (for billing accuracy)")
    print("   • Bill Date (for billing accuracy)")
    print()
    print("⚡ AUTO-CALCULATED:")
    print("   • Units Consumed (Current - Previous Reading)")
    print("   • Bill Amount (based on tariff and units)")
    print()
    print("🎯 BENEFITS:")
    print("   • Reduces data entry errors for readings")
    print("   • Maintains billing date accuracy (manual)")
    print("   • Extracts helpful notes from images")
    print("   • Smart categorization of connections")
    print("   • Fast and reliable meter reading extraction")

if __name__ == "__main__":
    test_selective_auto_fill()