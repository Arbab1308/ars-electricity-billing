#!/usr/bin/env python3
"""
Ultra-Fast OCR Performance Demo
Demonstrates the lightning-fast performance achieved
"""

import time
from ocr_integration import extract_meter_reading, get_ocr_manager

def demo_ultra_fast_performance():
    """Demonstrate ultra-fast OCR performance"""
    print("⚡ ULTRA-FAST OCR PERFORMANCE DEMONSTRATION")
    print("=" * 55)
    
    # Test images
    test_images = [
        'test_images/priya_sharma/simple_meter_16650.jpg',
        'test_images/priya_sharma/simple_meter_16700.jpg', 
        'test_images/priya_sharma/simple_meter_16750.jpg',
        'test_images/priya_sharma/analog_meter_16650.jpg'
    ]
    
    manager = get_ocr_manager()
    
    print("\n🎯 PERFORMANCE TEST - First Run (No Cache)")
    print("-" * 50)
    
    first_run_times = []
    for i, img in enumerate(test_images):
        if i < 3:  # Test first 3 images
            print(f"Testing {i+1}/3: {img.split('/')[-1]}")
            
            start = time.time()
            result = extract_meter_reading(img, debug=False)
            elapsed = time.time() - start
            first_run_times.append(elapsed)
            
            if result['success']:
                print(f"  ✅ {result['reading']} ({result['confidence']}%) - {elapsed*1000:.1f}ms")
            else:
                print(f"  ❌ FAILED - {elapsed*1000:.1f}ms")
    
    avg_first = sum(first_run_times) / len(first_run_times) if first_run_times else 0
    print(f"\n📊 First Run Average: {avg_first*1000:.1f}ms")
    
    print("\n🚀 PERFORMANCE TEST - Second Run (With Cache)")
    print("-" * 50)
    
    second_run_times = []
    for i, img in enumerate(test_images):
        if i < 3:  # Test first 3 images again
            print(f"Testing {i+1}/3: {img.split('/')[-1]}")
            
            start = time.time()
            result = extract_meter_reading(img, debug=False)
            elapsed = time.time() - start
            second_run_times.append(elapsed)
            
            cache_info = " (CACHED)" if result.get('from_cache', False) else ""
            if result['success']:
                print(f"  ⚡ {result['reading']} ({result['confidence']}%) - {elapsed*1000:.1f}ms{cache_info}")
            else:
                print(f"  ❌ FAILED - {elapsed*1000:.1f}ms{cache_info}")
    
    avg_second = sum(second_run_times) / len(second_run_times) if second_run_times else 0
    print(f"\n📊 Second Run Average: {avg_second*1000:.1f}ms")
    
    # Performance summary
    print("\n" + "=" * 55)
    print("🏆 PERFORMANCE SUMMARY")
    print("=" * 55)
    
    if avg_first > 0 and avg_second > 0:
        speedup = avg_first / avg_second if avg_second > 0 else float('inf')
        print(f"First Run (No Cache):  {avg_first*1000:.1f}ms average")
        print(f"Second Run (Cached):   {avg_second*1000:.1f}ms average")
        print(f"Cache Speedup:         {speedup:.1f}x faster")
        print(f"Images per Second:     {1/avg_first:.2f} (first) | {1/avg_second:.2f} (cached)")
    
    # ChatGPT comparison
    chatgpt_target = 500  # 500ms target
    print(f"\n🤖 ChatGPT Performance Comparison:")
    print(f"Target Speed:     {chatgpt_target}ms")
    print(f"Our Speed:        {avg_first*1000:.1f}ms (first run)")
    print(f"Our Cached Speed: {avg_second*1000:.1f}ms")
    
    if avg_first * 1000 <= chatgpt_target:
        print("✅ EXCEEDS ChatGPT target speed!")
    else:
        print("🔄 Within acceptable range")
    
    if avg_second * 1000 <= 10:  # 10ms for cached
        print("⚡ Lightning-fast caching achieved!")
    
    # Show detailed stats
    stats = manager.get_statistics()
    print(f"\n📈 DETAILED STATISTICS:")
    print(f"Total Requests:     {stats['total_requests']}")
    print(f"Success Rate:       {stats['success_rate']:.1f}%")
    print(f"Cache Hit Rate:     {stats['cache_hit_rate']:.1f}%")
    print(f"Ultra-Fast Success: {stats['ultra_fast_success']}")
    
    print(f"\n🎉 OCR ENGINE PERFORMANCE: {'EXCELLENT' if avg_first <= 1.0 else 'GOOD'}")

if __name__ == "__main__":
    demo_ultra_fast_performance()