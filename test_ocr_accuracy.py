#!/usr/bin/env python3
"""
Test OCR accuracy against known test images
"""

from ultra_light_ocr import extract_reading_ultra_light
import os
import sys

def test_ocr_accuracy():
    """Test OCR accuracy against known test images"""
    
    test_images = [
        'test_images/priya_sharma/simple_meter_16650.jpg',
        'test_images/priya_sharma/simple_meter_16700.jpg', 
        'test_images/priya_sharma/simple_meter_16750.jpg',
        'test_images/priya_sharma/analog_meter_16650.jpg',
        'test_images/priya_sharma/analog_meter_16700.jpg',
        'test_images/priya_sharma/analog_meter_16750.jpg',
        'test_images/priya_sharma/meter_reading_16650.jpg',
        'test_images/priya_sharma/meter_reading_16700.jpg',
        'test_images/priya_sharma/meter_reading_16750.jpg'
    ]

    print('🧪 TESTING CURRENT OCR ACCURACY')
    print('=' * 60)
    print(f"{'Image File':<30} | {'Expected':>8} | {'Extracted':>8} | {'Status'}")
    print('-' * 60)

    correct = 0
    total = 0

    for img_path in test_images:
        if os.path.exists(img_path):
            # Extract expected number from filename
            expected = img_path.split('_')[-1].split('.')[0]
            
            try:
                result = extract_reading_ultra_light(img_path)
                
                if result['success']:
                    extracted = result['reading']
                    confidence = result.get('reading_confidence', 0)
                    
                    # Check if extracted number matches expected (allow some tolerance)
                    is_correct = str(extracted) == expected
                    if is_correct:
                        correct += 1
                    
                    status = '✅ CORRECT' if is_correct else '❌ WRONG'
                    print(f"{os.path.basename(img_path):<30} | {expected:>8} | {extracted:>8} | {status}")
                else:
                    print(f"{os.path.basename(img_path):<30} | {expected:>8} | {'FAILED':>8} | ❌ ERROR")
                
                total += 1
                
            except Exception as e:
                print(f"{os.path.basename(img_path):<30} | {expected:>8} | {'ERROR':>8} | ❌ {str(e)[:20]}")
                total += 1
        else:
            print(f'File not found: {img_path}')

    print('-' * 60)
    if total > 0:
        accuracy = (correct / total) * 100
        print(f"ACCURACY: {correct}/{total} = {accuracy:.1f}%")
        
        if accuracy < 70:
            print("❌ POOR ACCURACY - OCR needs improvement!")
            return False
        elif accuracy < 90:
            print("⚠️ MODERATE ACCURACY - OCR could be better")
            return True
        else:
            print("✅ EXCELLENT ACCURACY!")
            return True
    else:
        print("❌ No test images found!")
        return False

if __name__ == "__main__":
    success = test_ocr_accuracy()
    sys.exit(0 if success else 1)
