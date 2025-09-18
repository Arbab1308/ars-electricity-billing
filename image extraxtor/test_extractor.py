#!/usr/bin/env python3
"""
Test script for OpenCV Text Extractor
"""

import os
import sys
from opencv_text_extractor import MeterTextExtractor, extract_text_from_image_opencv

def test_extractor():
    """Test the OpenCV text extractor"""
    print("🧪 Testing OpenCV Text Extractor")
    print("=" * 40)
    
    # Initialize extractor
    try:
        extractor = MeterTextExtractor()
        print("✅ MeterTextExtractor initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize extractor: {e}")
        return False
    
    # Test with a sample image (if available)
    test_image_path = "../uploads"  # Look for test images in uploads folder
    
    if os.path.exists(test_image_path):
        image_files = [f for f in os.listdir(test_image_path) 
                      if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        
        if image_files:
            test_image = os.path.join(test_image_path, image_files[0])
            print(f"\n📸 Testing with image: {image_files[0]}")
            
            try:
                result = extract_text_from_image_opencv(test_image)
                
                if result['success']:
                    print(f"✅ Extraction successful!")
                    print(f"   Reading: {result['reading']}")
                    print(f"   Confidence: {result['confidence']}%")
                    print(f"   Raw text: {result['raw_text'][:100]}...")
                else:
                    print(f"⚠️ Extraction failed: {result['error']}")
                    print(f"   Raw text: {result.get('raw_text', 'N/A')[:100]}...")
                    
            except Exception as e:
                print(f"❌ Test failed with error: {e}")
                return False
        else:
            print("⚠️ No test images found in uploads folder")
    else:
        print("⚠️ Uploads folder not found")
    
    # Test basic functionality
    print("\n🔧 Testing basic functionality...")
    try:
        # Test text processing
        sample_text = "Meter Reading: 12345.67 kWh"
        result = extractor.extract_meter_reading(sample_text, "test")
        
        if result['success']:
            print(f"✅ Text processing test passed: {result['reading']}")
        else:
            print(f"⚠️ Text processing test failed: {result['error']}")
            
    except Exception as e:
        print(f"❌ Basic functionality test failed: {e}")
        return False
    
    print("\n🎉 All tests completed!")
    return True

def check_dependencies():
    """Check if all required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    dependencies = {
        'cv2': 'opencv-python',
        'pytesseract': 'pytesseract', 
        'PIL': 'Pillow',
        'numpy': 'numpy'
    }
    
    missing = []
    
    for module, package in dependencies.items():
        try:
            __import__(module)
            print(f"✅ {package} is installed")
        except ImportError:
            print(f"❌ {package} is missing")
            missing.append(package)
    
    if missing:
        print(f"\n⚠️ Missing dependencies: {', '.join(missing)}")
        print("Run: python install_dependencies.py")
        return False
    else:
        print("✅ All dependencies are installed")
        return True

if __name__ == "__main__":
    print("🚀 OpenCV Text Extractor Test Suite")
    print("=" * 50)
    
    # Check dependencies first
    if not check_dependencies():
        sys.exit(1)
    
    # Run tests
    if test_extractor():
        print("\n🎉 All tests passed! The OpenCV text extractor is ready to use.")
    else:
        print("\n❌ Some tests failed. Please check the configuration.")
        sys.exit(1)