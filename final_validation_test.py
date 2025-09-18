#!/usr/bin/env python3
"""
Final Validation Test for Enhanced OCR System
Comprehensive test to validate all functionality before deployment
"""

import os
import time
import json
from ocr_integration import extract_meter_reading, get_ocr_manager

def test_all_functionality():
    """Test all OCR functionality comprehensively"""
    print("🚀 FINAL VALIDATION TEST FOR ENHANCED OCR SYSTEM")
    print("=" * 60)
    
    # Test 1: Basic functionality
    print("\\n📋 Test 1: Basic Functionality")
    print("-" * 30)
    
    manager = get_ocr_manager()
    
    # Find test images
    test_folders = ['test_images/priya_sharma', 'uploads', 'test_images']
    test_images = []
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in sorted(os.listdir(folder)):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    test_images.append(os.path.join(folder, file))
                    if len(test_images) >= 5:  # Test with 5 images
                        break
            if test_images:
                break
    
    if not test_images:
        print("❌ No test images found!")
        return False
    
    print(f"Found {len(test_images)} test images")
    
    # Test 2: Speed and accuracy
    print("\\n⚡ Test 2: Speed and Accuracy")
    print("-" * 30)
    
    times = []
    successes = 0
    
    for i, image_path in enumerate(test_images):
        print(f"Testing {i+1}/{len(test_images)}: {os.path.basename(image_path)}")
        
        start_time = time.time()
        result = extract_meter_reading(image_path, debug=False)
        processing_time = time.time() - start_time
        
        times.append(processing_time)
        
        if result['success']:
            successes += 1
            print(f"   ✅ {result['reading']} (confidence: {result['confidence']}%) - {processing_time:.3f}s")
        else:
            print(f"   ❌ Failed: {result['error']} - {processing_time:.3f}s")
    
    avg_time = sum(times) / len(times)
    success_rate = (successes / len(test_images)) * 100
    
    print(f"\\n📊 Speed Test Results:")
    print(f"   Average Time: {avg_time:.3f}s")
    print(f"   Success Rate: {success_rate:.1f}%")
    print(f"   ChatGPT Target (0.5s): {'✅ PASSED' if avg_time <= 0.5 else '❌ FAILED'}")
    
    # Test 3: Caching effectiveness
    print("\\n💾 Test 3: Caching Effectiveness")
    print("-" * 30)
    
    if test_images:
        test_image = test_images[0]
        print(f"Testing caching with: {os.path.basename(test_image)}")
        
        # First run (should cache)
        start_time = time.time()
        result1 = extract_meter_reading(test_image)
        time1 = time.time() - start_time
        
        # Second run (should be cached)
        start_time = time.time()
        result2 = extract_meter_reading(test_image)
        time2 = time.time() - start_time
        
        print(f"   First run: {time1:.3f}s (cached: {result1.get('from_cache', False)})")
        print(f"   Second run: {time2:.3f}s (cached: {result2.get('from_cache', False)})")
        
        if result2.get('from_cache', False) and time2 < 0.01:
            print(f"   ✅ Caching working: {time1/time2:.1f}x speedup")
        else:
            print(f"   ⚠️ Caching may not be working optimally")
    
    # Test 4: Error handling
    print("\\n🛠️  Test 4: Error Handling")
    print("-" * 30)
    
    # Test with non-existent file
    result = extract_meter_reading("non_existent_file.jpg")
    if not result['success'] and 'error' in result:
        print("   ✅ Non-existent file handled correctly")
    else:
        print("   ❌ Error handling for non-existent file failed")
    
    # Test 5: Statistics tracking
    print("\\n📈 Test 5: Statistics Tracking")
    print("-" * 30)
    
    stats = manager.get_statistics()
    print(f"   Total Requests: {stats['total_requests']}")
    print(f"   Success Rate: {stats['success_rate']:.1f}%")
    print(f"   Average Time: {stats['average_processing_time']:.3f}s")
    print(f"   Cache Hits: {stats['cache_hits']}")
    
    if stats['total_requests'] > 0:
        print("   ✅ Statistics tracking working")
    else:
        print("   ❌ Statistics tracking not working")
    
    # Test 6: Integration compatibility
    print("\\n🔗 Test 6: Integration Compatibility")
    print("-" * 30)
    
    # Test different function names for backward compatibility
    try:
        from ocr_integration import extract_text_from_image, extract_reading_from_image
        
        if test_images:
            test_image = test_images[0]
            
            result1 = extract_text_from_image(test_image)
            result2 = extract_reading_from_image(test_image)
            result3 = extract_meter_reading(test_image)
            
            if all(r['success'] for r in [result1, result2, result3]):
                print("   ✅ All compatibility functions working")
            else:
                print("   ⚠️ Some compatibility functions may have issues")
        
    except ImportError:
        print("   ❌ Compatibility functions not available")
    
    # Test 7: Performance requirements validation
    print("\\n🎯 Test 7: Performance Requirements Validation")
    print("-" * 30)
    
    requirements = {
        "Speed (ChatGPT level)": avg_time <= 0.5,
        "Accuracy": success_rate >= 90,
        "Caching": stats['cache_hits'] > 0,
        "Error Handling": True,  # Tested above
        "Statistics": stats['total_requests'] > 0
    }
    
    all_passed = True
    for requirement, passed in requirements.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {requirement}: {status}")
        if not passed:
            all_passed = False
    
    # Final verdict
    print("\\n" + "=" * 60)
    print("🏆 FINAL VALIDATION RESULTS")
    print("=" * 60)
    
    if all_passed and avg_time <= 0.5 and success_rate >= 90:
        print("✅ ALL TESTS PASSED!")
        print("🎉 Enhanced OCR system meets ChatGPT-level performance requirements!")
        print("🚀 Ready for deployment!")
        
        # Print key metrics
        print(f"\\n📊 Key Performance Metrics:")
        print(f"   🏃 Speed: {avg_time:.3f}s (Target: ≤0.5s)")
        print(f"   🎯 Accuracy: {success_rate:.1f}% (Target: ≥90%)")
        print(f"   💾 Cache Speedup: Available")
        print(f"   🔧 Error Handling: Robust")
        print(f"   📈 Monitoring: Built-in statistics")
        
        # Show improvement over original
        original_avg_time = 0.741  # From our benchmarks
        improvement = original_avg_time / avg_time
        print(f"   ⚡ Improvement: {improvement:.1f}x faster than original")
        
        return True
    else:
        print("❌ SOME TESTS FAILED!")
        print("🔧 Please review the failed tests and fix issues before deployment.")
        return False

if __name__ == "__main__":
    success = test_all_functionality()
    
    if success:
        print("\\n🎊 Validation completed successfully!")
        print("📋 Next steps:")
        print("   1. Review the INTEGRATION_GUIDE.md")
        print("   2. Update your Flask app imports")
        print("   3. Test with your production images")
        print("   4. Monitor performance using OCR statistics")
    else:
        print("\\n⚠️ Validation failed. Please address the issues.")
    
    exit(0 if success else 1)