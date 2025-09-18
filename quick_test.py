import cv2
import pytesseract
import os

# Test with basic OCR (faster than advanced)
test_images = [
    'test_images/priya_sharma/meter_reading_16650.jpg',
    'test_images/priya_sharma/meter_reading_16700.jpg',
    'test_images/priya_sharma/meter_reading_16750.jpg'
]

print('Quick OCR Test Results:')
print('='*40)

for img_path in test_images:
    print(f'\nTesting: {os.path.basename(img_path)}')
    try:
        # Load image and convert to grayscale
        img = cv2.imread(img_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Basic OCR with digits only
        text = pytesseract.image_to_string(gray, config='--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789')
        numbers = ''.join(filter(str.isdigit, text))
        
        print(f'  Raw OCR text: "{text.strip()}"')
        print(f'  Extracted numbers: "{numbers}"')
        
        # Check if we can find the expected reading
        expected = img_path.split('_')[-1].split('.')[0]  # Extract number from filename
        if expected in numbers:
            print(f'  ✅ Found expected reading: {expected}')
        else:
            print(f'  ⚠️  Expected {expected}, got: {numbers}')
            
    except Exception as e:
        print(f'  ❌ Error: {e}')

print('\n' + '='*40)
print('Basic OCR testing completed!')