#!/usr/bin/env python3
import sys
import os
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import cv2

def create_better_test_image():
    """Create a better test image with clear numbers that look like a meter reading"""
    try:
        # Create a larger image with better contrast
        img = Image.new('RGB', (400, 200), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to use a larger font
        try:
            # Try to load a better font if available
            font = ImageFont.truetype("arial.ttf", 36)
        except:
            try:
                font = ImageFont.load_default()
            except:
                font = None
        
        # Draw a meter reading-style number
        meter_reading = "12345"
        
        # Add some visual styling to make it look more like a real meter
        # Background box
        draw.rectangle([80, 70, 320, 130], fill='lightgray', outline='black', width=2)
        
        # Draw the number in the center
        text_bbox = draw.textbbox((0, 0), meter_reading, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        x = (400 - text_width) // 2
        y = (200 - text_height) // 2 - 10
        
        draw.text((x, y), meter_reading, fill='black', font=font)
        
        # Add some additional numbers around (like in real meters)
        draw.text((x - 80, y + 40), "kWh", fill='blue', font=font)
        
        # Save test image
        test_path = "test_meter_reading_better.png"
        img.save(test_path)
        print(f"✅ Created better test image: {test_path}")
        
        return test_path
    except Exception as e:
        print(f"❌ Failed to create better test image: {e}")
        return None

def test_ocr_with_debug():
    """Test OCR with debug mode enabled"""
    try:
        # Add the image extractor path
        sys.path.append(os.path.join(os.path.dirname(__file__), 'image extraxtor'))
        
        from opencv_text_extractor import extract_text_from_image_opencv
        
        # Create a better test image
        test_image_path = create_better_test_image()
        if not test_image_path:
            return False
        
        print("\n" + "="*60)
        print("🔍 TESTING OCR WITH DEBUG MODE")
        print("="*60)
        
        # Test the extraction with debug mode
        result = extract_text_from_image_opencv(test_image_path, debug=True)
        
        print("\n" + "-"*40)
        print("📊 FINAL RESULT:")
        print("-"*40)
        print(f"Success: {result.get('success', False)}")
        print(f"Reading: {result.get('reading', 'None')}")
        print(f"Raw text: '{result.get('raw_text', '')}'")
        print(f"Error: {result.get('error', 'None')}")
        
        # Clean up
        if os.path.exists(test_image_path):
            os.remove(test_image_path)
            
        return result.get('success', False)
        
    except Exception as e:
        print(f"❌ OCR debug test failed: {e}")
        return False

def test_with_real_meter_like_image():
    """Create and test with a more realistic meter image"""
    try:
        # Create an image that looks more like a real digital meter
        img = np.ones((300, 500, 3), dtype=np.uint8) * 240  # Light gray background
        
        # Add some noise and texture to simulate real world conditions
        noise = np.random.randint(-20, 20, img.shape, dtype=np.int16)
        img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        
        # Convert to PIL for text drawing
        pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_img)
        
        # Create a digital display area
        display_x, display_y = 100, 120
        display_w, display_h = 300, 80
        draw.rectangle([display_x, display_y, display_x + display_w, display_y + display_h], 
                      fill='black', outline='gray', width=3)
        
        # Add LCD-style numbers
        try:
            font = ImageFont.truetype("consola.ttf", 48)  # Try console font
        except:
            try:
                font = ImageFont.truetype("arial.ttf", 48)
            except:
                font = ImageFont.load_default()
        
        # Draw the meter reading
        reading_text = "12678"
        
        # Center the text in the display
        text_bbox = draw.textbbox((0, 0), reading_text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        text_x = display_x + (display_w - text_width) // 2
        text_y = display_y + (display_h - text_height) // 2
        
        draw.text((text_x, text_y), reading_text, fill='lime', font=font)
        
        # Convert back to OpenCV format and save
        img_cv = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        test_path = "test_realistic_meter.png"
        cv2.imwrite(test_path, img_cv)
        print(f"✅ Created realistic meter test image: {test_path}")
        
        # Test OCR
        sys.path.append(os.path.join(os.path.dirname(__file__), 'image extraxtor'))
        from opencv_text_extractor import extract_text_from_image_opencv
        
        print("\n" + "="*60)
        print("🔍 TESTING WITH REALISTIC METER IMAGE")
        print("="*60)
        
        result = extract_text_from_image_opencv(test_path, debug=True)
        
        print("\n" + "-"*40)
        print("📊 REALISTIC METER TEST RESULT:")
        print("-"*40)
        print(f"Success: {result.get('success', False)}")
        print(f"Reading: {result.get('reading', 'None')}")
        print(f"Expected: 12678")
        print(f"Raw text: '{result.get('raw_text', '')}'")
        
        # Clean up
        if os.path.exists(test_path):
            os.remove(test_path)
        
        return result.get('success', False)
        
    except Exception as e:
        print(f"❌ Realistic meter test failed: {e}")
        return False

def main():
    print("🔧 OCR DEBUG TESTING\n")
    
    tests = [
        ("Simple Test with Debug", test_ocr_with_debug),
        ("Realistic Meter Test", test_with_real_meter_like_image)
    ]
    
    results = {}
    for test_name, test_func in tests:
        print(f"\n🧪 Running {test_name}...")
        results[test_name] = test_func()
    
    print("\n" + "="*60)
    print("📋 OCR DEBUG TEST SUMMARY")
    print("="*60)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
    
    any_passed = any(results.values())
    if any_passed:
        print("\n🎉 OCR system is functional!")
    else:
        print("\n⚠️ OCR system needs attention.")
    
    return any_passed

if __name__ == "__main__":
    main()