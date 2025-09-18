#!/usr/bin/env python3
import sys
import os
import cv2
import numpy as np
from PIL import Image

def test_ocr_imports():
    """Test if all OCR-related imports work"""
    try:
        import pytesseract
        print("✅ pytesseract imported successfully")
        
        # Try to get tesseract version to check if it's accessible
        try:
            version = pytesseract.get_tesseract_version()
            print(f"✅ Tesseract version: {version}")
        except Exception as e:
            print(f"⚠️ Tesseract binary not found, but pytesseract is available: {e}")
            # We'll try to use tesseract via pytesseract even if binary isn't in PATH
            
        return True
    except ImportError as e:
        print(f"❌ Failed to import pytesseract: {e}")
        return False

def test_opencv():
    """Test OpenCV functionality"""
    try:
        import cv2
        print(f"✅ OpenCV imported successfully (version: {cv2.__version__})")
        
        # Test basic image operations
        test_img = np.zeros((100, 100, 3), dtype=np.uint8)
        gray = cv2.cvtColor(test_img, cv2.COLOR_BGR2GRAY)
        print("✅ OpenCV basic operations working")
        
        return True
    except Exception as e:
        print(f"❌ OpenCV test failed: {e}")
        return False

def create_test_image():
    """Create a simple test image with numbers"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        
        # Create a white image
        img = Image.new('RGB', (200, 100), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to use default font, fallback to basic if needed
        try:
            font = ImageFont.load_default()
        except:
            font = None
        
        # Draw some numbers
        draw.text((50, 30), "12345", fill='black', font=font)
        
        # Save test image
        test_path = "test_meter_reading.png"
        img.save(test_path)
        print(f"✅ Created test image: {test_path}")
        
        return test_path
    except Exception as e:
        print(f"❌ Failed to create test image: {e}")
        return None

def test_image_extractor():
    """Test the image extractor module"""
    try:
        # Add the image extractor path
        sys.path.append(os.path.join(os.path.dirname(__file__), 'image extraxtor'))
        
        from opencv_text_extractor import extract_text_from_image_opencv
        print("✅ Image extractor module imported successfully")
        
        # Create a test image
        test_image_path = create_test_image()
        if not test_image_path:
            return False
        
        # Test the extraction
        try:
            result = extract_text_from_image_opencv(test_image_path)
            print(f"✅ OCR extraction completed")
            print(f"Success: {result.get('success', False)}")
            print(f"Reading: {result.get('reading', 'None')}")
            print(f"Raw text: {result.get('raw_text', '')}")
            
            # Clean up
            if os.path.exists(test_image_path):
                os.remove(test_image_path)
                
            return result.get('success', False)
            
        except Exception as e:
            print(f"❌ OCR extraction failed: {e}")
            # Clean up
            if os.path.exists(test_image_path):
                os.remove(test_image_path)
            return False
            
    except ImportError as e:
        print(f"❌ Failed to import image extractor: {e}")
        return False

def test_app_integration():
    """Test if the app can import the OCR functionality"""
    try:
        # Test the imports that app.py uses
        sys.path.append(os.path.join(os.path.dirname(__file__), 'image extraxtor'))
        from opencv_text_extractor import extract_text_from_image_opencv
        
        print("✅ App integration test passed")
        return True
    except Exception as e:
        print(f"❌ App integration test failed: {e}")
        return False

def main():
    print("🔍 Testing OCR System Components\n")
    
    tests = [
        ("Import Tests", test_ocr_imports),
        ("OpenCV Test", test_opencv),
        ("Image Extractor Test", test_image_extractor),
        ("App Integration Test", test_app_integration)
    ]
    
    results = {}
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name}...")
        results[test_name] = test_func()
    
    print("\n" + "="*50)
    print("📊 OCR SYSTEM TEST RESULTS")
    print("="*50)
    
    all_passed = True
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    if all_passed:
        print("\n🎉 All OCR tests passed! System is ready.")
    else:
        print("\n⚠️ Some tests failed. Check the issues above.")
    
    return all_passed

if __name__ == "__main__":
    main()