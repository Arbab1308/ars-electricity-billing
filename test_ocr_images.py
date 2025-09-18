from app import extract_text_from_image_enhanced
import os

# Test each generated image
test_folder = 'test_images/priya_sharma'
test_readings = [16650, 16700, 16750]

print('Testing OCR with generated images for Priya Sharma...')
print('='*60)

for reading in test_readings:
    meter_image = f'{test_folder}/meter_reading_{reading}.jpg'
    bill_image = f'{test_folder}/bill_document_{reading}.jpg'
    
    print(f'\nTesting Reading: {reading}')
    print('-' * 40)
    
    # Test meter reading image
    if os.path.exists(meter_image):
        print(f'📷 Testing: {meter_image}')
        try:
            result = extract_text_from_image_enhanced(meter_image, debug=False)
            if result['success']:
                print(f'✅ OCR Success: {result["reading"]} (confidence: {result["confidence"]}%)')
                if result['reading'] == reading:
                    print('✅ Exact match with expected reading!')
                else:
                    print(f'⚠️  Reading mismatch. Expected: {reading}, Got: {result["reading"]}')
            else:
                print(f'❌ OCR Failed: {result.get("error", "Unknown error")}')
        except Exception as e:
            print(f'❌ Exception: {e}')
    else:
        print(f'❌ Image not found: {meter_image}')
    
    # Test bill document image
    if os.path.exists(bill_image):
        print(f'📄 Testing: {bill_image}')
        try:
            result = extract_text_from_image_enhanced(bill_image, debug=False)
            if result['success']:
                print(f'✅ OCR Success: {result["reading"]} (confidence: {result["confidence"]}%)')
                if result['reading'] == reading:
                    print('✅ Exact match with expected reading!')
                else:
                    print(f'⚠️  Reading mismatch. Expected: {reading}, Got: {result["reading"]}')
            else:
                print(f'❌ OCR Failed: {result.get("error", "Unknown error")}')
        except Exception as e:
            print(f'❌ Exception: {e}')
    else:
        print(f'❌ Image not found: {bill_image}')

print('\n' + '='*60)
print('✅ OCR testing completed!')
print(f'📁 Test images location: {test_folder}')
print('\nYou can now test these images in your web application:')
print('1. Start the Flask app: python app.py')
print('2. Navigate to customer login')
print('3. Login as Priya Sharma (Consumer No: 800100300)')
print('4. Go to Bill Estimator or Upload Reading section')
print('5. Upload any of these test images to verify OCR functionality')