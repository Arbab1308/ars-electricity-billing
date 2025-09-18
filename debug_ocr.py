import cv2
import pytesseract
import numpy as np

# Test one image in detail
img_path = 'test_images/priya_sharma/meter_reading_16650.jpg'
print(f'Debugging: {img_path}')

# Load and examine image
img = cv2.imread(img_path)
if img is None:
    print("❌ Could not load image!")
    exit()

print(f'Image shape: {img.shape}')
print(f'Image type: {img.dtype}')

# Convert to grayscale
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# Try different OCR configurations
configs = [
    ('Default', '--oem 3 --psm 6'),
    ('Digits Only', '--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789'),
    ('Single Line', '--oem 3 --psm 7'),
    ('Single Block', '--oem 3 --psm 6'),
    ('Raw Line', '--oem 3 --psm 13')
]

print('\nOCR Results with different configurations:')
print('-' * 50)

for name, config in configs:
    try:
        text = pytesseract.image_to_string(gray, config=config)
        cleaned_text = text.strip().replace('\n', ' ')
        numbers = ''.join(filter(str.isdigit, text))
        
        print(f'{name:15}: "{cleaned_text[:50]}"')
        print(f'{"Numbers only":15}: "{numbers}"')
        print()
        
    except Exception as e:
        print(f'{name:15}: Error - {e}')

# Try preprocessing
print('Trying image preprocessing:')
print('-' * 30)

# Threshold
_, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
text = pytesseract.image_to_string(thresh, config='--oem 3 --psm 6')
numbers = ''.join(filter(str.isdigit, text))
print(f'After threshold: "{numbers}"')

# Resize
resized = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
text = pytesseract.image_to_string(resized, config='--oem 3 --psm 6')
numbers = ''.join(filter(str.isdigit, text))
print(f'After resize 2x: "{numbers}"')

# Focus on the central region (where the reading should be)
h, w = gray.shape
center_region = gray[int(h*0.3):int(h*0.7), int(w*0.1):int(w*0.9)]
text = pytesseract.image_to_string(center_region, config='--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789')
numbers = ''.join(filter(str.isdigit, text))
print(f'Center region: "{numbers}"')

print('\nDebug completed!')
print('If OCR is still not working, the advanced OCR in the Flask app should handle it better.')