#!/usr/bin/env python3
"""
OCR Performance Benchmarking Tool
Tests current OCR system performance and identifies bottlenecks
"""

import time
import os
import sys
import json
import cv2
import numpy as np
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import multiprocessing as mp

# Import the current OCR systems
sys.path.append('image extraxtor')
from opencv_text_extractor import MeterTextExtractor, extract_text_from_image_opencv

class OCRPerformanceTester:
    def __init__(self):
        self.test_images = []
        self.results = []
        
    def find_test_images(self):
        """Find all available test images"""
        test_folders = [
            'test_images/priya_sharma',
            'uploads',
            'test_images'
        ]
        
        for folder in test_folders:
            if os.path.exists(folder):
                for file in os.listdir(folder):
                    if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                        self.test_images.append(os.path.join(folder, file))
        
        print(f"Found {len(self.test_images)} test images")
        return len(self.test_images) > 0
    
    def benchmark_single_image(self, image_path, method='opencv', debug=False):
        """Benchmark OCR extraction on a single image"""
        start_time = time.time()
        
        try:
            if method == 'opencv':
                result = extract_text_from_image_opencv(image_path, debug=debug)
            else:
                # Fallback to basic method
                result = {'success': False, 'error': 'Unknown method'}
            
            processing_time = time.time() - start_time
            
            return {
                'image': os.path.basename(image_path),
                'method': method,
                'success': result.get('success', False),
                'processing_time': processing_time,
                'reading': result.get('reading', None),
                'confidence': result.get('confidence', 0),
                'error': result.get('error', None)
            }
            
        except Exception as e:
            processing_time = time.time() - start_time
            return {
                'image': os.path.basename(image_path),
                'method': method,
                'success': False,
                'processing_time': processing_time,
                'reading': None,
                'confidence': 0,
                'error': str(e)
            }
    
    def benchmark_sequential(self, images=None):
        """Run sequential benchmark on all images"""
        test_images = images or self.test_images[:5]  # Limit to 5 for testing
        results = []
        
        print(f"🔄 Running sequential benchmark on {len(test_images)} images...")
        total_start = time.time()
        
        for i, image_path in enumerate(test_images):
            print(f"  Processing {i+1}/{len(test_images)}: {os.path.basename(image_path)}")
            result = self.benchmark_single_image(image_path)
            results.append(result)
            print(f"    Time: {result['processing_time']:.2f}s, Success: {result['success']}")
        
        total_time = time.time() - total_start
        avg_time = total_time / len(test_images)
        
        return {
            'method': 'sequential',
            'total_time': total_time,
            'average_time': avg_time,
            'results': results
        }
    
    def benchmark_threaded(self, images=None, max_workers=4):
        """Run threaded benchmark"""
        test_images = images or self.test_images[:5]
        results = []
        
        print(f"🧵 Running threaded benchmark on {len(test_images)} images with {max_workers} workers...")
        total_start = time.time()
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.benchmark_single_image, img): img for img in test_images}
            
            for i, future in enumerate(futures):
                result = future.result()
                results.append(result)
                print(f"  Completed {i+1}/{len(test_images)}: {result['image']} - {result['processing_time']:.2f}s")
        
        total_time = time.time() - total_start
        avg_time = total_time / len(test_images)
        
        return {
            'method': f'threaded_{max_workers}',
            'total_time': total_time,
            'average_time': avg_time,
            'results': results
        }
    
    def run_comprehensive_benchmark(self):
        """Run comprehensive performance benchmarks"""
        if not self.find_test_images():
            print("❌ No test images found!")
            return
        
        # Limit test images for benchmarking
        test_subset = self.test_images[:5] if len(self.test_images) > 5 else self.test_images
        
        benchmarks = {}
        
        # 1. Sequential benchmark
        benchmarks['sequential'] = self.benchmark_sequential(test_subset)
        
        # 2. Threaded benchmarks with different worker counts
        for workers in [2, 4]:
            if workers <= len(test_subset):
                benchmarks[f'threaded_{workers}'] = self.benchmark_threaded(test_subset, workers)
        
        # 3. Analysis
        self.analyze_results(benchmarks)
        
        return benchmarks
    
    def analyze_results(self, benchmarks):
        """Analyze benchmark results and provide recommendations"""
        print("\n" + "="*60)
        print("📊 PERFORMANCE ANALYSIS RESULTS")
        print("="*60)
        
        for method, data in benchmarks.items():
            success_rate = sum(1 for r in data['results'] if r['success']) / len(data['results']) * 100
            avg_processing_time = data['average_time']
            total_time = data['total_time']
            
            print(f"\n🔍 Method: {method.upper()}")
            print(f"   Total Time: {total_time:.2f}s")
            print(f"   Average Time per Image: {avg_processing_time:.2f}s")
            print(f"   Success Rate: {success_rate:.1f}%")
            print(f"   Images per Second: {1/avg_processing_time:.2f}")
        
        # Find fastest method
        fastest = min(benchmarks.items(), key=lambda x: x[1]['average_time'])
        print(f"\n🏆 Fastest Method: {fastest[0]} ({fastest[1]['average_time']:.2f}s avg)")
        
        # Performance targets and recommendations
        print(f"\n🎯 PERFORMANCE TARGETS:")
        print(f"   Current Best: {fastest[1]['average_time']:.2f}s per image")
        print(f"   ChatGPT Target: ~0.5-1.0s per image")
        print(f"   Speed Improvement Needed: {fastest[1]['average_time']/0.75:.1f}x faster")
        
        # Recommendations
        print(f"\n💡 OPTIMIZATION RECOMMENDATIONS:")
        if fastest[1]['average_time'] > 2.0:
            print("   ⚡ HIGH PRIORITY: Implement image preprocessing caching")
            print("   ⚡ HIGH PRIORITY: Optimize Tesseract configurations")
            print("   ⚡ HIGH PRIORITY: Add parallel processing")
        elif fastest[1]['average_time'] > 1.0:
            print("   🔧 MEDIUM PRIORITY: Fine-tune preprocessing pipeline")
            print("   🔧 MEDIUM PRIORITY: Implement result caching")
        else:
            print("   ✅ Performance is already good!")
        
        # Identify bottlenecks
        print(f"\n🔍 BOTTLENECK ANALYSIS:")
        processing_times = [r['processing_time'] for r in fastest[1]['results']]
        if processing_times:
            min_time = min(processing_times)
            max_time = max(processing_times)
            print(f"   Fastest Image: {min_time:.2f}s")
            print(f"   Slowest Image: {max_time:.2f}s")
            print(f"   Variance: {max_time/min_time:.1f}x difference")
            
            if max_time/min_time > 2:
                print("   ⚠️  High variance suggests inconsistent image complexity")

def main():
    """Main function to run OCR performance tests"""
    print("🚀 OCR PERFORMANCE TESTING SUITE")
    print("="*50)
    
    tester = OCRPerformanceTester()
    
    try:
        # Run comprehensive benchmarks
        results = tester.run_comprehensive_benchmark()
        
        # Save results
        with open('ocr_performance_results.json', 'w') as f:
            # Convert numpy types to regular Python types for JSON serialization
            json_results = json.loads(json.dumps(results, default=str))
            json.dump(json_results, f, indent=2)
        
        print(f"\n💾 Results saved to 'ocr_performance_results.json'")
        
    except Exception as e:
        print(f"❌ Error during benchmarking: {e}")
        return False
    
    return True

if __name__ == "__main__":
    main()