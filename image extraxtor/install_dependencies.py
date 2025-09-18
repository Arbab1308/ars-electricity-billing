#!/usr/bin/env python3
"""
Installation script for OpenCV Text Extractor dependencies
"""

import subprocess
import sys
import os

def install_package(package):
    """Install a package using pip"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✅ Successfully installed {package}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install {package}: {e}")
        return False

def main():
    print("🚀 Installing OpenCV Text Extractor dependencies...")
    print("=" * 50)
    
    # Required packages
    packages = [
        "opencv-python==4.8.1.78",
        "pytesseract==0.3.10", 
        "Pillow==10.0.1",
        "numpy==1.24.3"
    ]
    
    success_count = 0
    
    for package in packages:
        print(f"\n📦 Installing {package}...")
        if install_package(package):
            success_count += 1
    
    print("\n" + "=" * 50)
    print(f"Installation complete: {success_count}/{len(packages)} packages installed successfully")
    
    if success_count == len(packages):
        print("✅ All dependencies installed successfully!")
        print("\n📋 Next steps:")
        print("1. Install Tesseract OCR on your system:")
        print("   - Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki")
        print("   - Linux: sudo apt-get install tesseract-ocr")
        print("   - macOS: brew install tesseract")
        print("2. Update the tesseract path in opencv_text_extractor.py if needed")
        print("3. Test the integration by uploading a meter image")
    else:
        print("⚠️ Some packages failed to install. Please install them manually.")

if __name__ == "__main__":
    main()