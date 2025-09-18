import cv2
import numpy as np
import os
from PIL import Image, ImageDraw, ImageFont
import random

def create_meter_reading_image(reading, image_name, folder_path):
    """Create a realistic meter reading image"""
    
    # Create base image (digital meter display style)
    img_width, img_height = 800, 600
    img = np.ones((img_height, img_width, 3), dtype=np.uint8) * 240  # Light gray background
    
    # Create meter frame
    cv2.rectangle(img, (50, 50), (750, 550), (60, 60, 60), 3)
    cv2.rectangle(img, (100, 150), (700, 350), (20, 20, 20), 2)
    
    # Add meter brand/model text
    cv2.putText(img, 'DIGITAL METER DM-2000', (120, 130), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # Create digital display background
    cv2.rectangle(img, (120, 180), (680, 280), (10, 10, 10), -1)
    cv2.rectangle(img, (125, 185), (675, 275), (0, 100, 0), 3)  # Green LCD frame
    
    # Add the main reading (large digits)
    reading_str = str(reading)
    text_size = cv2.getTextSize(reading_str, cv2.FONT_HERSHEY_SIMPLEX, 3, 3)[0]
    text_x = (img_width - text_size[0]) // 2
    text_y = 240
    
    # Add LCD-style background for digits
    for i, digit in enumerate(reading_str):
        digit_x = text_x + i * 65
        cv2.rectangle(img, (digit_x - 10, 190), (digit_x + 50, 270), (0, 50, 0), -1)
    
    # Draw the reading in bright green (LCD style)
    cv2.putText(img, reading_str, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 3, (0, 255, 0), 3)
    
    # Add "kWh" unit
    cv2.putText(img, 'kWh', (text_x + text_size[0] + 20, text_y), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 200, 0), 2)
    
    # Add some realistic meter details
    cv2.putText(img, 'Consumer No: 800100300', (120, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    cv2.putText(img, 'Meter No: 55503', (120, 340), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    cv2.putText(img, f'Date: {datetime.now().strftime("%Y-%m-%d")}', (450, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    cv2.putText(img, f'Time: {datetime.now().strftime("%H:%M:%S")}', (450, 340), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    
    # Add some LED indicators
    cv2.circle(img, (150, 400), 8, (0, 255, 0), -1)  # Power LED
    cv2.putText(img, 'PWR', (170, 405), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    cv2.circle(img, (250, 400), 8, (255, 0, 0), -1)  # Status LED
    cv2.putText(img, 'STA', (270, 405), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    # Add slight noise for realism
    noise = np.random.normal(0, 5, img.shape).astype(np.uint8)
    img = cv2.add(img, noise)
    
    # Add some slight blur to simulate camera capture
    img = cv2.GaussianBlur(img, (3, 3), 0.5)
    
    # Save the image
    full_path = os.path.join(folder_path, image_name)
    cv2.imwrite(full_path, img)
    print(f"Created: {full_path}")
    
    return full_path

def create_bill_document_image(customer_name, consumer_no, reading, amount, image_name, folder_path):
    """Create a sample bill document image with customer details"""
    
    # Create bill document
    img_width, img_height = 800, 1000
    img = np.ones((img_height, img_width, 3), dtype=np.uint8) * 255  # White background
    
    # Header
    cv2.rectangle(img, (0, 0), (800, 80), (50, 50, 200), -1)
    cv2.putText(img, 'ELECTRICITY BOARD', (200, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
    
    # Customer Details Section
    y_pos = 120
    cv2.putText(img, 'CUSTOMER DETAILS', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    y_pos += 40
    cv2.putText(img, f'Name: {customer_name}', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 1)
    y_pos += 30
    cv2.putText(img, f'Consumer No: {consumer_no}', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 1)
    y_pos += 30
    cv2.putText(img, 'Address: 456 Business Street, Mumbai', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 1)
    
    # Meter Reading Section
    y_pos += 60
    cv2.putText(img, 'METER READING', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    y_pos += 40
    cv2.putText(img, f'Current Reading: {reading} kWh', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    y_pos += 30
    cv2.putText(img, f'Previous Reading: {reading - 50} kWh', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 1)
    y_pos += 30
    cv2.putText(img, f'Units Consumed: 50 kWh', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 1)
    
    # Bill Amount Section
    y_pos += 60
    cv2.rectangle(img, (40, y_pos - 10), (760, y_pos + 50), (200, 200, 200), 2)
    cv2.putText(img, f'TOTAL AMOUNT: Rs. {amount}', (200, y_pos + 25), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 0, 0), 3)
    
    # Date and other details
    y_pos += 100
    from datetime import datetime
    cv2.putText(img, f'Bill Date: {datetime.now().strftime("%Y-%m-%d")}', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    y_pos += 25
    cv2.putText(img, f'Due Date: {datetime.now().strftime("%Y-%m-%d")}', (50, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    
    # Save the image
    full_path = os.path.join(folder_path, image_name)
    cv2.imwrite(full_path, img)
    print(f"Created: {full_path}")
    
    return full_path

# Import datetime at module level
from datetime import datetime

# Generate test images for Priya Sharma
folder_path = "test_images/priya_sharma"
customer_name = "Priya Sharma"
consumer_no = "800100300"

# Her last reading was 16600, so create progressive readings
test_readings = [16650, 16700, 16750]
test_amounts = [350, 370, 395]  # Corresponding bill amounts

print("Generating test images for Priya Sharma...")
print(f"Consumer No: {consumer_no}")
print(f"Latest Reading: 16600")
print(f"Test Readings: {test_readings}")
print()

# Create meter reading images
for i, reading in enumerate(test_readings):
    # Meter reading image
    meter_img = create_meter_reading_image(
        reading, 
        f"meter_reading_{reading}.jpg", 
        folder_path
    )
    
    # Bill document image
    bill_img = create_bill_document_image(
        customer_name,
        consumer_no,
        reading,
        test_amounts[i],
        f"bill_document_{reading}.jpg",
        folder_path
    )

print("\n✅ All test images generated successfully!")
print(f"📁 Location: {folder_path}")
print("\nFiles created:")
for reading in test_readings:
    print(f"  - meter_reading_{reading}.jpg")
    print(f"  - bill_document_{reading}.jpg")