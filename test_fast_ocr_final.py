#!/usr/bin/env python3
"""
Final Test for Fast Smart OCR Integration
"""

import os
import time
from ocr_integration import get_ocr_manager

def test_fast_ocr_performance():
    print("🚀 FINAL FAST SMART OCR PERFORMANCE TEST")
    print("=" * 60)
    
    # Find test images
    test_folders = ['test_images/priya_sharma', 'uploads', 'test_images']
    test_images = []
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in sorted(os.listdir(folder)):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    test_images.append(os.path.join(folder, file))
                    if len(test_images) >= 3:
                        break
            if test_images:
                break
    
    if not test_images:
        print("❌ No test images found!")
        return
    
    # Get the OCR manager
    manager = get_ocr_manager()
    print()
    
    # Test multiple images for performance
    total_time = 0
    successful_extractions = 0
    
    for i, image_path in enumerate(test_images):
        print(f"📸 Test {i+1}: {os.path.basename(image_path)}")
        
        start_time = time.time()
        result = manager.extract_meter_reading(image_path, debug=False)
        end_time = time.time()
        
        processing_time = end_time - start_time
        total_time += processing_time
        
        if result['success']:
            successful_extractions += 1
            print(f"   ✅ Reading: {result['reading']} kWh")
            print(f"   🎯 Category: {result.get('tariff_category', 'N/A')}")
            print(f"   📊 Confidence: {result.get('reading_confidence', 0)}%")
            print(f"   ⚡ Engine: {result.get('ocr_engine', 'Unknown')}")
            print(f"   ⏱️  Time: {processing_time*1000:.0f}ms")
        else:
            print(f"   ❌ Failed: {result.get('error', 'Unknown error')}")
            print(f"   ⏱️  Time: {processing_time*1000:.0f}ms")
        
        print()
    
    # Performance summary
    avg_time = total_time / len(test_images)
    success_rate = (successful_extractions / len(test_images)) * 100
    
    print("📊 PERFORMANCE SUMMARY:")
    print("-" * 40)
    print(f"🎯 Success Rate: {success_rate:.1f}% ({successful_extractions}/{len(test_images)})")
    print(f"⚡ Average Time: {avg_time*1000:.0f}ms per image")
    print(f"🚀 Speed: {1/avg_time:.1f} images per second")
    
    # Performance rating
    if avg_time < 0.5:
        rating = "🔥 EXCELLENT (Web-ready)"
    elif avg_time < 1.0:
        rating = "✅ GOOD (Acceptable)"
    elif avg_time < 2.0:
        rating = "⚠️ MODERATE (Could be improved)"
    else:
        rating = "❌ SLOW (Needs optimization)"
    
    print(f"📈 Rating: {rating}")
    print()
    
    # Detailed statistics
    print("📈 DETAILED STATISTICS:")
    manager.print_statistics()
    
    # Web readiness assessment
    print("\n🌐 WEB READINESS ASSESSMENT:")
    print("-" * 40)
    if avg_time < 1.0 and success_rate >= 80:
        print("✅ READY FOR PRODUCTION")
        print("   - Fast processing time")
        print("   - High success rate")
        print("   - Good user experience expected")
    elif avg_time < 2.0 and success_rate >= 70:
        print("⚠️ READY WITH MONITORING")
        print("   - Acceptable processing time")
        print("   - Good success rate")
        print("   - Monitor for user complaints")
    else:
        print("❌ NEEDS OPTIMIZATION")
        print("   - Slow processing or low success rate")
        print("   - Users may experience delays")
        print("   - Consider further optimization")

if __name__ == "__main__":
    test_fast_ocr_performance()