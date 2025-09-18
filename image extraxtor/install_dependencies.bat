@echo off
echo Installing OpenCV Text Extractor Dependencies...
echo ================================================

echo.
echo Installing Python packages...
pip install opencv-python==4.8.1.78
pip install pytesseract==0.3.10
pip install Pillow==10.0.1
pip install numpy==1.24.3

echo.
echo ================================================
echo Installation complete!
echo.
echo IMPORTANT: You still need to install Tesseract OCR:
echo 1. Download from: https://github.com/UB-Mannheim/tesseract/wiki
echo 2. Install Tesseract OCR
echo 3. Add Tesseract to your system PATH
echo 4. Test the installation by running: python test_extractor.py
echo.
pause