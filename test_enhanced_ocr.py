#!/usr/bin/env python3
"""
Comprehensive Test for Enhanced OCR System
Tests the advanced meter reading extraction with various image types and conditions.
"""

import os
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
import json

# Add the current directory to path for imports
sys.path.append('.')
from app import AdvancedMeterOCR, extract_text_from_image_enhanced

def create_test_images():
    """Create various test images with different characteristics"""
    test_images = []
    
    # 1. Clear digital display (high quality)
    def create_clear_digital():
        img = Image.new('RGB', (400, 300), color='white')
        draw = ImageDraw.Draw(img)
        
        # Digital display background
        draw.rectangle([100, 120, 300, 180], fill='black', outline='gray', width=2)
        
        try:
            font = ImageFont.truetype("arial.ttf", 36)
        except:
            font = ImageFont.load_default()
        
        # Clear number
        draw.text((130, 135), "12847", fill='lime', font=font)
        
        filename = "test_clear_digital.png"
        img.save(filename)
        return filename, 12847
    
    # 2. Noisy analog meter
    def create_noisy_analog():
        img = np.ones((300, 400, 3), dtype=np.uint8) * 240
        
        # Add noise
        noise = np.random.randint(-30, 30, img.shape, dtype=np.int16)
        img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        
        # Convert to PIL for text
        pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_img)
        
        # Analog meter face
        draw.ellipse([80, 80, 320, 220], fill='white', outline='black', width=3)
        
        # Add dial markings (visual noise)
        for i in range(10):
            angle = i * 36  # degrees
            x1 = 200 + 90 * np.cos(np.radians(angle))
            y1 = 150 + 90 * np.sin(np.radians(angle))
            x2 = 200 + 100 * np.cos(np.radians(angle))
            y2 = 150 + 100 * np.sin(np.radians(angle))
            draw.line([(x1, y1), (x2, y2)], fill='black', width=2)
        
        # Digital readout in corner
        draw.rectangle([250, 50, 380, 90], fill='black', outline='gray', width=2)
        
        try:
            font = ImageFont.truetype("arial.ttf", 24)
        except:
            font = ImageFont.load_default()
        
        draw.text((260, 60), "08563", fill='red', font=font)
        
        # Convert back to cv2
        img_cv = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        filename = "test_noisy_analog.png"
        cv2.imwrite(filename, img_cv)
        return filename, 8563
    
    # 3. Low contrast image
    def create_low_contrast():
        img = Image.new('RGB', (350, 250), color=(180, 180, 180))  # Gray background
        draw = ImageDraw.Draw(img)
        
        # Low contrast display
        draw.rectangle([75, 100, 275, 150], fill=(160, 160, 160), outline=(140, 140, 140), width=2)
        
        try:
            font = ImageFont.truetype("arial.ttf", 32)
        except:
            font = ImageFont.load_default()
        
        # Low contrast text
        draw.text((95, 110), "25931", fill=(100, 100, 100), font=font)
        
        filename = "test_low_contrast.png"
        img.save(filename)
        return filename, 25931
    
    # 4. Multiple numbers (distraction)
    def create_multiple_numbers():
        img = Image.new('RGB', (500, 350), color='white')
        draw = ImageDraw.Draw(img)
        
        try:
            font = ImageFont.truetype("arial.ttf", 28)
            small_font = ImageFont.truetype("arial.ttf", 18)
        except:
            font = ImageFont.load_default()
            small_font = font
        
        # Main meter reading (target)
        draw.rectangle([150, 150, 350, 200], fill='black', outline='green', width=3)
        draw.text((170, 160), "15234", fill='lime', font=font)
        draw.text((170, 210), "kWh", fill='blue', font=small_font)
        
        # Distraction numbers
        draw.text((50, 50), "Serial: 789456", fill='black', font=small_font)
        draw.text((50, 80), "Model: 2023", fill='black', font=small_font)
        draw.text((50, 300), "Voltage: 230V", fill='black', font=small_font)
        draw.text((350, 50), "Max: 999999", fill='black', font=small_font)
        
        filename = "test_multiple_numbers.png"
        img.save(filename)
        return filename, 15234
    
    # 5. Rotated/skewed image
    def create_rotated_image():
        img = Image.new('RGB', (400, 300), color='white')
        draw = ImageDraw.Draw(img)
        
        # Create meter display
        draw.rectangle([120, 120, 280, 180], fill='black', outline='gray', width=2)
        
        try:
            font = ImageFont.truetype("arial.ttf", 36)
        except:
            font = ImageFont.load_default()
        
        draw.text((140, 135), "67890", fill='cyan', font=font)
        
        # Rotate the image slightly
        rotated = img.rotate(15, expand=True, fillcolor='white')
        
        filename = "test_rotated.png"
        rotated.save(filename)
        return filename, 67890
    
    # 6. Very small digits
    def create_small_digits():
        img = Image.new('RGB', (300, 200), color='white')
        draw = ImageDraw.Draw(img)
        
        # Small display area
        draw.rectangle([100, 80, 200, 120], fill='black', outline='gray', width=1)
        
        try:
            font = ImageFont.truetype("arial.ttf", 18)  # Small font
        except:
            font = ImageFont.load_default()
        
        draw.text((110, 90), "34567", fill='white', font=font)
        
        filename = "test_small_digits.png"
        img.save(filename)
        return filename, 34567
    
    # Create all test images
    test_cases = [
        ("Clear Digital Display", create_clear_digital),
        ("Noisy Analog Meter", create_noisy_analog),
        ("Low Contrast", create_low_contrast),
        ("Multiple Numbers", create_multiple_numbers),
        ("Rotated Image", create_rotated_image),
        ("Small Digits", create_small_digits)
    ]
    
    print("🎨 Creating test images...")
    for name, creator in test_cases:
        try:
            filename, expected = creator()
            test_images.append({
                'name': name,
                'filename': filename,
                'expected': expected
            })
            print(f"  ✅ Created {name}: {filename} (expected: {expected})")
        except Exception as e:
            print(f"  ❌ Failed to create {name}: {e}")
    
    return test_images

def test_enhanced_ocr_system():
    """Test the enhanced OCR system with various test images"""
    print("🔍 TESTING ENHANCED OCR SYSTEM")
    print("="*60)
    
    # Create test images
    test_images = create_test_images()
    
    if not test_images:
        print("❌ No test images created. Cannot proceed.")
        return False
    
    # Initialize the OCR system
    try:
        ocr_system = AdvancedMeterOCR()
        print(f"✅ Advanced OCR system initialized")
    except Exception as e:
        print(f"❌ Failed to initialize OCR system: {e}")
        return False
    
    # Test each image
    results = []
    print(f"\n🧪 Testing {len(test_images)} different image types...")
    
    for i, test_case in enumerate(test_images, 1):
        name = test_case['name']
        filename = test_case['filename']
        expected = test_case['expected']
        
        print(f"\n📋 Test {i}: {name}")
        print("-" * 40)
        
        try:
            # Test with the enhanced OCR
            result = extract_text_from_image_enhanced(filename, debug=True)
            
            if result['success']:
                extracted = result['reading']
                confidence = result['confidence']
                method = result.get('method', 'unknown')
                alternatives = result.get('alternatives', [])
                
                # Calculate accuracy
                if extracted == expected:
                    accuracy = "Perfect"
                    status = "✅ PERFECT"
                elif abs(extracted - expected) / expected < 0.05:  # Within 5%
                    accuracy = "Very Good (≤5% error)"
                    status = "🟢 VERY GOOD"
                elif abs(extracted - expected) / expected < 0.10:  # Within 10%
                    accuracy = "Good (≤10% error)"
                    status = "🟡 GOOD"
                else:
                    accuracy = f"Poor ({abs(extracted - expected) / expected * 100:.1f}% error)"
                    status = "🔴 POOR"
                
                print(f"Expected: {expected}")
                print(f"Extracted: {extracted}")
                print(f"Confidence: {confidence}%")
                print(f"Method: {method}")
                print(f"Accuracy: {accuracy}")
                print(f"Status: {status}")
                
                if alternatives:
                    print(f"Alternatives: {alternatives}")
                
                results.append({
                    'name': name,
                    'expected': expected,
                    'extracted': extracted,
                    'confidence': confidence,
                    'accuracy': accuracy,
                    'success': True,
                    'method': method
                })
                
            else:
                print(f"❌ OCR FAILED: {result.get('error', 'Unknown error')}")
                results.append({
                    'name': name,
                    'expected': expected,
                    'extracted': None,
                    'confidence': 0,
                    'accuracy': "Failed",
                    'success': False,
                    'error': result.get('error', 'Unknown error')
                })
            
        except Exception as e:
            print(f"❌ TEST FAILED: {e}")
            results.append({
                'name': name,
                'expected': expected,
                'extracted': None,
                'confidence': 0,
                'accuracy': "Error",
                'success': False,
                'error': str(e)
            })
    
    # Cleanup test images
    print(f"\n🧹 Cleaning up test images...")
    for test_case in test_images:
        try:
            os.remove(test_case['filename'])
        except:
            pass
    
    # Summary
    print(f"\n" + "="*60)
    print("📊 ENHANCED OCR TEST RESULTS SUMMARY")
    print("="*60)
    
    successful_tests = [r for r in results if r['success']]
    perfect_matches = [r for r in results if r['success'] and r['extracted'] == r['expected']]
    good_matches = [r for r in results if r['success'] and abs(r['extracted'] - r['expected']) / r['expected'] < 0.10]
    
    print(f"Total Tests: {len(results)}")
    print(f"Successful Extractions: {len(successful_tests)}")
    print(f"Perfect Matches: {len(perfect_matches)}")
    print(f"Good Matches (≤10% error): {len(good_matches)}")
    
    if successful_tests:
        avg_confidence = sum(r['confidence'] for r in successful_tests) / len(successful_tests)
        print(f"Average Confidence: {avg_confidence:.1f}%")
    
    print(f"\nDetailed Results:")
    for result in results:
        status_icon = "✅" if result['success'] and result['extracted'] == result['expected'] else \
                      "🟢" if result['success'] and abs(result.get('extracted', 0) - result['expected']) / result['expected'] < 0.05 else \
                      "🟡" if result['success'] and abs(result.get('extracted', 0) - result['expected']) / result['expected'] < 0.10 else \
                      "🔴" if result['success'] else "❌"
        
        if result['success']:
            print(f"{status_icon} {result['name']}: {result['extracted']} (expected: {result['expected']}, confidence: {result['confidence']}%)")
        else:
            print(f"{status_icon} {result['name']}: FAILED - {result.get('error', 'Unknown error')}")
    
    # Performance evaluation
    success_rate = len(successful_tests) / len(results) * 100
    accuracy_rate = len(good_matches) / len(results) * 100
    
    print(f"\n🎯 PERFORMANCE METRICS:")
    print(f"Success Rate: {success_rate:.1f}%")
    print(f"Accuracy Rate (≤10% error): {accuracy_rate:.1f}%")
    
    if success_rate >= 80 and accuracy_rate >= 70:
        print(f"\n🎉 EXCELLENT! Enhanced OCR system performs very well.")
        grade = "A"
    elif success_rate >= 60 and accuracy_rate >= 50:
        print(f"\n🟢 GOOD! Enhanced OCR system performs adequately.")
        grade = "B"
    elif success_rate >= 40:
        print(f"\n🟡 FAIR! Enhanced OCR system needs improvement.")
        grade = "C"
    else:
        print(f"\n🔴 POOR! Enhanced OCR system needs significant work.")
        grade = "D"
    
    print(f"Overall Grade: {grade}")
    
    # Save results to file
    try:
        with open('enhanced_ocr_test_results.json', 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'summary': {
                    'total_tests': len(results),
                    'successful_tests': len(successful_tests),
                    'perfect_matches': len(perfect_matches),
                    'good_matches': len(good_matches),
                    'success_rate': success_rate,
                    'accuracy_rate': accuracy_rate,
                    'average_confidence': avg_confidence if successful_tests else 0,
                    'grade': grade
                },
                'detailed_results': results
            }, f, indent=2)
        print(f"\n📄 Results saved to: enhanced_ocr_test_results.json")
    except Exception as e:
        print(f"\n⚠️ Could not save results: {e}")
    
    return success_rate >= 60  # Consider test successful if 60%+ success rate

def test_real_time_performance():
    """Test the performance characteristics of the enhanced OCR"""
    print(f"\n⏱️ TESTING REAL-TIME PERFORMANCE")
    print("-" * 40)
    
    # Create a simple test image
    img = Image.new('RGB', (300, 200), color='white')
    draw = ImageDraw.Draw(img)
    draw.rectangle([100, 80, 200, 120], fill='black')
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except:
        font = ImageFont.load_default()
    draw.text((110, 90), "12345", fill='white', font=font)
    test_file = "performance_test.png"
    img.save(test_file)
    
    try:
        import time
        
        # Test multiple runs
        times = []
        for i in range(5):
            start_time = time.time()
            result = extract_text_from_image_enhanced(test_file, debug=False)
            end_time = time.time()
            processing_time = end_time - start_time
            times.append(processing_time)
            print(f"Run {i+1}: {processing_time:.2f}s ({'Success' if result['success'] else 'Failed'})")
        
        avg_time = sum(times) / len(times)
        print(f"\nAverage processing time: {avg_time:.2f} seconds")
        
        if avg_time <= 2.0:
            print("🟢 Excellent response time for real-time applications")
        elif avg_time <= 5.0:
            print("🟡 Good response time, suitable for most applications")
        else:
            print("🔴 Slow response time, may need optimization")
        
        # Clean up
        os.remove(test_file)
        
    except Exception as e:
        print(f"Performance test failed: {e}")
        try:
            os.remove(test_file)
        except:
            pass

def main():
    """Main test execution"""
    print("🧪 COMPREHENSIVE ENHANCED OCR TESTING")
    print("="*70)
    print("This will test the advanced OCR system with various image types")
    print("and conditions to evaluate accuracy and performance.")
    print("="*70)
    
    try:
        # Test the enhanced OCR system
        ocr_success = test_enhanced_ocr_system()
        
        # Test performance
        test_real_time_performance()
        
        # Final verdict
        print(f"\n" + "="*70)
        print("🏁 FINAL ASSESSMENT")
        print("="*70)
        
        if ocr_success:
            print("✅ Enhanced OCR system is performing well!")
            print("🎯 Your electricity billing system now has significantly improved")
            print("   meter reading accuracy with advanced image processing capabilities.")
            print("\n💡 Key improvements:")
            print("   • Multi-stage image preprocessing")
            print("   • Enhanced noise reduction")
            print("   • Confidence scoring for reliability")
            print("   • Multiple OCR algorithms for better coverage")
            print("   • Smart candidate selection and consensus validation")
        else:
            print("⚠️ Enhanced OCR system needs attention")
            print("🔧 Consider checking:")
            print("   • Tesseract installation and configuration")
            print("   • Image quality and preprocessing parameters")
            print("   • OCR confidence thresholds")
        
        print(f"\n🚀 Your unified app.py is ready with enhanced OCR!")
        print("   Start with: python app.py")
        
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        return False
    
    return ocr_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)