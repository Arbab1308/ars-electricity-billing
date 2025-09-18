#!/usr/bin/env python3
"""
Test Ultra-Light OCR Performance for Flask Integration
"""

import time
import os
from ultra_light_ocr import extract_reading_ultra_light

def test_ultra_light_performance():
    print("⚡ TESTING ULTRA-LIGHT OCR FOR FLASK INTEGRATION")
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
    
    print(f"Found {len(test_images)} test images")
    print()
    
    # Test performance
    total_time = 0
    successful_extractions = 0
    
    for i, image_path in enumerate(test_images):
        print(f"📸 Test {i+1}: {os.path.basename(image_path)}")
        
        start_time = time.time()
        result = extract_reading_ultra_light(image_path)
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
            
            # Check if notes are extracted
            if result.get('notes'):
                print(f"   📝 Notes: {result['notes'][:50]}...")
        else:
            print(f"   ❌ Failed: {result.get('error', 'Unknown error')}")
            print(f"   ⏱️  Time: {processing_time*1000:.0f}ms")
        
        print()
    
    # Performance summary
    avg_time = total_time / len(test_images)
    success_rate = (successful_extractions / len(test_images)) * 100
    
    print("📊 FLASK INTEGRATION PERFORMANCE:")
    print("-" * 50)
    print(f"🎯 Success Rate: {success_rate:.1f}% ({successful_extractions}/{len(test_images)})")
    print(f"⚡ Average Time: {avg_time*1000:.0f}ms per image")
    print(f"🚀 Speed: {1/avg_time:.1f} images per second")
    
    # Web readiness assessment
    if avg_time < 0.3:
        rating = "🔥 BLAZING FAST (Sub-300ms)"
        status = "✅ PERFECT FOR WEB"
    elif avg_time < 0.5:
        rating = "⚡ VERY FAST (Sub-500ms)" 
        status = "✅ EXCELLENT FOR WEB"
    elif avg_time < 1.0:
        rating = "🚀 FAST (Sub-1s)"
        status = "✅ GOOD FOR WEB"
    else:
        rating = "⚠️ SLOW (1s+)"
        status = "❌ NEEDS OPTIMIZATION"
    
    print(f"📈 Rating: {rating}")
    print(f"🌐 Status: {status}")
    print()
    
    # User experience prediction
    print("👤 USER EXPERIENCE PREDICTION:")
    print("-" * 40)
    if avg_time < 0.5:
        print("✅ INSTANT RESPONSE")
        print("   - Users will perceive as instantaneous")
        print("   - No loading indicators needed")
        print("   - Excellent user satisfaction expected")
    elif avg_time < 1.0:
        print("✅ FAST RESPONSE")
        print("   - Users will find it responsive")
        print("   - Brief loading spinner acceptable")
        print("   - Good user satisfaction expected")
    elif avg_time < 2.0:
        print("⚠️ MODERATE RESPONSE")
        print("   - Users may notice slight delay")
        print("   - Loading indicator recommended")
        print("   - Acceptable but not ideal")
    else:
        print("❌ SLOW RESPONSE")
        print("   - Users will experience noticeable delay")
        print("   - May cause frustration")
        print("   - Needs optimization")

if __name__ == "__main__":
    test_ultra_light_performance()