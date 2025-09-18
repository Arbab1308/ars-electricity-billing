import cv2
import pytesseract

# Test the simple meter images (should work best)
test_images = [
    'test_images/priya_sharma/simple_meter_16650.jpg',
    'test_images/priya_sharma/simple_meter_16700.jpg',
    'test_images/priya_sharma/simple_meter_16750.jpg'
]

print('Final OCR Test - Simple Meter Images')
print('=' * 50)

for img_path in test_images:
    print(f'\nTesting: {img_path.split("/")[-1]}')
    
    try:
        img = cv2.imread(img_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Test with different configurations
        configs = [
            ('Default', '--oem 3 --psm 6'),
            ('Digits Only', '--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789'),
            ('Single Line', '--oem 3 --psm 7')
        ]
        
        expected = img_path.split('_')[-1].split('.')[0]
        
        for name, config in configs:
            try:
                text = pytesseract.image_to_string(gray, config=config)
                numbers = ''.join(filter(str.isdigit, text))
                print(f'  {name:12}: "{numbers}"', end='')
                
                if expected in numbers:
                    print(' ✅ FOUND!')
                    break
                else:
                    print('')
            except Exception as e:
                print(f'  {name:12}: Error - {e}')
        
        print(f'  Expected: {expected}')
        
    except Exception as e:
        print(f'  Error loading image: {e}')

print('\n' + '=' * 50)
print('Test completed!')
print('\nNext steps:')
print('1. Start your Flask app: python app.py')
print('2. Login as customer with Consumer No: 800100300')
print('3. Use the Bill Estimator or Upload Reading feature')
print('4. Upload these test images to verify the full OCR pipeline')
print(f'\nAll test images are in: test_images/priya_sharma/')

# List all available test images
import os
test_folder = 'test_images/priya_sharma'
if os.path.exists(test_folder):
    files = [f for f in os.listdir(test_folder) if f.endswith('.jpg')]
    print(f'\nAvailable test images ({len(files)} total):')
    for f in sorted(files):
        print(f'  - {f}')