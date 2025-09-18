#!/usr/bin/env python3
"""
Performance comparison between original and enhanced OCR systems
Tests speed, accuracy, and caching effectiveness
"""

import time
import os
import sys
import json
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import statistics

# Import both OCR systems
sys.path.append('image extraxtor')
from opencv_text_extractor import extract_text_from_image_opencv
from enhanced_ocr_engine import extract_reading_cached, extract_reading_fast, get_global_ocr_engine

class EnhancedPerformanceTester:
    def __init__(self):
        self.test_images = []
        self.results = {}
        
    def find_test_images(self, max_images=8):
        """Find test images for benchmarking"""
        test_folders = [
            'test_images/priya_sharma',
            'uploads',
            'test_images'
        ]
        
        for folder in test_folders:
            if os.path.exists(folder):
                for file in sorted(os.listdir(folder)):
                    if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                        self.test_images.append(os.path.join(folder, file))
                        if len(self.test_images) >= max_images:
                            break
                if self.test_images:
                    break
        
        print(f"Found {len(self.test_images)} test images for benchmarking")
        return len(self.test_images) > 0
    
    def test_original_ocr(self, image_path):
        """Test original OCR system"""
        start_time = time.time()
        try:
            result = extract_text_from_image_opencv(image_path, debug=False)
            processing_time = time.time() - start_time
            
            return {
                'success': result.get('success', False),
                'reading': result.get('reading', None),
                'confidence': result.get('confidence', 0),
                'processing_time': processing_time,
                'error': result.get('error', None),
                'method': 'original'
            }
        except Exception as e:
            return {
                'success': False,
                'reading': None,
                'confidence': 0,
                'processing_time': time.time() - start_time,
                'error': str(e),
                'method': 'original'
            }
    
    def test_enhanced_ocr(self, image_path, use_cache=True):
        """Test enhanced OCR system"""
        start_time = time.time()
        try:
            if use_cache:
                result = extract_reading_cached(image_path, debug=False)
            else:
                result = extract_reading_fast(image_path, debug=False)
                
            processing_time = time.time() - start_time
            
            return {
                'success': result.get('success', False),
                'reading': result.get('reading', None),
                'confidence': result.get('confidence', 0),
                'processing_time': processing_time,
                'from_cache': result.get('from_cache', False),
                'error': result.get('error', None),
                'method': 'enhanced_cached' if use_cache else 'enhanced_fresh',
                'alternatives': result.get('alternatives', [])
            }
        except Exception as e:
            return {
                'success': False,
                'reading': None,
                'confidence': 0,
                'processing_time': time.time() - start_time,
                'from_cache': False,
                'error': str(e),
                'method': 'enhanced_cached' if use_cache else 'enhanced_fresh',
                'alternatives': []
            }
    
    def run_comparative_test(self):
        """Run comprehensive comparison between systems"""
        if not self.find_test_images():
            print("❌ No test images found!")
            return
        
        print("🚀 RUNNING COMPREHENSIVE OCR PERFORMANCE COMPARISON")
        print("=" * 65)
        
        # Test configurations
        test_configs = [
            ('original', self.test_original_ocr),
            ('enhanced_fresh', lambda img: self.test_enhanced_ocr(img, use_cache=False)),
            ('enhanced_cached_1st', lambda img: self.test_enhanced_ocr(img, use_cache=True)),
            ('enhanced_cached_2nd', lambda img: self.test_enhanced_ocr(img, use_cache=True)),  # Second run to test cache
        ]
        
        all_results = {}
        
        for config_name, test_func in test_configs:
            print(f"\\n🔍 Testing {config_name.upper()}...")
            results = []
            
            # Clear cache before fresh tests
            if 'fresh' in config_name or config_name.endswith('_1st'):
                try:
                    get_global_ocr_engine().clear_cache()
                    print("   Cache cleared")
                except:
                    pass
            
            total_start = time.time()
            
            for i, image_path in enumerate(self.test_images):
                print(f"   Processing {i+1}/{len(self.test_images)}: {os.path.basename(image_path)}", end=" ")
                
                result = test_func(image_path)
                results.append(result)
                
                status = "✅" if result['success'] else "❌"
                cache_indicator = " (cached)" if result.get('from_cache', False) else ""
                print(f"{status} {result['processing_time']:.3f}s{cache_indicator}")
            
            total_time = time.time() - total_start
            
            all_results[config_name] = {
                'results': results,
                'total_time': total_time,
                'average_time': total_time / len(results)
            }
        
        # Analyze and compare results
        self.analyze_comparative_results(all_results)
        
        return all_results
    
    def analyze_comparative_results(self, all_results):
        """Analyze and display comprehensive comparison results"""
        print("\\n" + "=" * 80)
        print("📊 COMPREHENSIVE PERFORMANCE ANALYSIS")
        print("=" * 80)
        
        # Summary statistics
        summary_data = []
        for method, data in all_results.items():
            results = data['results']
            
            # Calculate metrics
            success_count = sum(1 for r in results if r['success'])
            success_rate = success_count / len(results) * 100
            
            processing_times = [r['processing_time'] for r in results]
            avg_time = statistics.mean(processing_times)
            median_time = statistics.median(processing_times)
            min_time = min(processing_times)
            max_time = max(processing_times)
            std_time = statistics.stdev(processing_times) if len(processing_times) > 1 else 0
            
            # Count cached results
            cached_count = sum(1 for r in results if r.get('from_cache', False))
            
            # Reading accuracy (simple validation)
            valid_readings = [r['reading'] for r in results if r['success'] and r['reading'] is not None]
            avg_confidence = statistics.mean([r['confidence'] for r in results if r['success']]) if success_count > 0 else 0
            
            summary_data.append({
                'method': method,
                'success_rate': success_rate,
                'success_count': success_count,
                'avg_time': avg_time,
                'median_time': median_time,
                'min_time': min_time,
                'max_time': max_time,
                'std_time': std_time,
                'cached_count': cached_count,
                'avg_confidence': avg_confidence,
                'valid_readings_count': len(valid_readings),
                'images_per_second': 1 / avg_time if avg_time > 0 else 0
            })
        
        # Display results table
        print(f"\\n{'Method':<20} {'Success%':<8} {'Avg Time':<10} {'Min Time':<10} {'Max Time':<10} {'Cache Hits':<11} {'Conf%':<6}")
        print("-" * 80)
        
        for data in summary_data:
            cached_info = f"{data['cached_count']}/{len(all_results[data['method']]['results'])}" if 'cached' in data['method'] else "N/A"
            print(f"{data['method']:<20} {data['success_rate']:<7.1f}% {data['avg_time']:<9.3f}s {data['min_time']:<9.3f}s {data['max_time']:<9.3f}s {cached_info:<11} {data['avg_confidence']:<5.1f}%")
        
        # Performance comparisons
        print("\\n🎯 PERFORMANCE COMPARISONS:")
        
        # Find best performers
        best_speed = min(summary_data, key=lambda x: x['avg_time'])
        best_success = max(summary_data, key=lambda x: x['success_rate'])
        most_consistent = min(summary_data, key=lambda x: x['std_time'])
        
        print(f"   🏆 Fastest Average: {best_speed['method']} ({best_speed['avg_time']:.3f}s)")
        print(f"   🎯 Highest Success Rate: {best_success['method']} ({best_success['success_rate']:.1f}%)")
        print(f"   📐 Most Consistent: {most_consistent['method']} (±{most_consistent['std_time']:.3f}s)")
        
        # Speed improvements
        original_data = next((d for d in summary_data if d['method'] == 'original'), None)
        enhanced_data = next((d for d in summary_data if 'enhanced' in d['method']), None)
        
        if original_data and enhanced_data:
            speed_improvement = original_data['avg_time'] / enhanced_data['avg_time']
            print(f"   ⚡ Speed Improvement: {speed_improvement:.1f}x faster than original")
        
        # Cache effectiveness
        cached_first = next((d for d in summary_data if d['method'] == 'enhanced_cached_1st'), None)
        cached_second = next((d for d in summary_data if d['method'] == 'enhanced_cached_2nd'), None)
        
        if cached_first and cached_second:
            cache_speedup = cached_first['avg_time'] / cached_second['avg_time']
            cache_hit_rate = cached_second['cached_count'] / len(all_results['enhanced_cached_2nd']['results']) * 100
            print(f"   💾 Cache Hit Rate: {cache_hit_rate:.1f}% (2nd run)")
            print(f"   💾 Cache Speedup: {cache_speedup:.1f}x faster when cached")
        
        # ChatGPT comparison
        print("\\n🤖 CHATGPT PERFORMANCE COMPARISON:")
        chatgpt_target = 0.5  # 0.5 seconds target
        
        for data in summary_data:
            if data['avg_time'] <= chatgpt_target:
                status = "✅ EXCEEDS ChatGPT target"
            elif data['avg_time'] <= chatgpt_target * 1.5:
                status = "🟡 Near ChatGPT target"
            else:
                status = "🔴 Below ChatGPT target"
            
            print(f"   {data['method']:<20}: {data['avg_time']:.3f}s - {status}")
        
        # Detailed error analysis
        print("\\n🔍 ERROR ANALYSIS:")
        for method, data in all_results.items():
            errors = [r for r in data['results'] if not r['success']]
            if errors:
                print(f"   {method}: {len(errors)} failures")
                for error in errors[:3]:  # Show first 3 errors
                    print(f"      - {error.get('error', 'Unknown error')}")
        
        # Recommendations
        print("\\n💡 OPTIMIZATION RECOMMENDATIONS:")
        
        best_avg_time = min(d['avg_time'] for d in summary_data)
        if best_avg_time < 0.3:
            print("   ✅ Excellent performance achieved!")
        elif best_avg_time < 0.5:
            print("   🟢 Good performance, minor optimizations possible")
        else:
            print("   🔧 Performance improvements recommended:")
            print("      - Consider image preprocessing optimizations")
            print("      - Implement more aggressive caching")
            print("      - Profile for additional bottlenecks")
        
        # Final verdict
        print(f"\\n🏆 FINAL VERDICT:")
        if best_avg_time <= 0.5 and best_success['success_rate'] >= 80:
            print("   🎉 OCR system meets ChatGPT-level performance targets!")
        else:
            print("   🔧 OCR system needs further optimization to reach ChatGPT-level performance.")

def main():
    """Main function to run enhanced performance testing"""
    tester = EnhancedPerformanceTester()
    
    try:
        print("🚀 ENHANCED OCR PERFORMANCE TESTING SUITE")
        print("Testing both original and enhanced OCR systems...")
        print()
        
        results = tester.run_comparative_test()
        
        # Save detailed results
        filename = 'enhanced_ocr_comparison.json'
        with open(filename, 'w') as f:
            # Convert results to JSON-serializable format
            json_results = {}
            for method, data in results.items():
                json_results[method] = {
                    'total_time': data['total_time'],
                    'average_time': data['average_time'],
                    'results': [{k: v for k, v in r.items() if k != 'alternatives'} for r in data['results']]
                }
            json.dump(json_results, f, indent=2)
        
        print(f"\\n💾 Detailed results saved to '{filename}'")
        print("\\n✨ Performance testing completed!")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    main()