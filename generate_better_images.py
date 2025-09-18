import cv2
import numpy as np
import os
from datetime import datetime

def create_simple_meter_image(reading, image_name, folder_path):
    """Create a simple, OCR-friendly meter reading image"""
    
    # Create base image - white background for better OCR
    img_width, img_height = 800, 400
    img = np.ones((img_height, img_width, 3), dtype=np.uint8) * 255
    
    # Draw simple meter frame
    cv2.rectangle(img, (50, 50), (750, 350), (0, 0, 0), 3)
    
    # Title
    cv2.putText(img, 'ELECTRIC METER', (250, 90), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2)
    
    # Create simple display area
    cv2.rectangle(img, (150, 120), (650, 220), (0, 0, 0), 2)
    cv2.rectangle(img, (155, 125), (645, 215), (255, 255, 255), -1)
    
    # Add the reading in large, clear black text
    reading_str = str(reading)
    text_size = cv2.getTextSize(reading_str, cv2.FONT_HERSHEY_SIMPLEX, 2.5, 3)[0]
    text_x = (img_width - text_size[0]) // 2
    text_y = 180
    
    # Draw reading in bold black
    cv2.putText(img, reading_str, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 2.5, (0, 0, 0), 3)
    
    # Add kWh label
    cv2.putText(img, 'kWh', (text_x + text_size[0] + 20, text_y), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # Add customer details
    cv2.putText(img, 'Consumer: 800100300 - Priya Sharma', (60, 270), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 1)
    cv2.putText(img, f'Date: {datetime.now().strftime("%Y-%m-%d %H:%M")}', (60, 300), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 1)
    
    # Save the image
    full_path = os.path.join(folder_path, image_name)
    cv2.imwrite(full_path, img)
    print(f"Created: {full_path}")
    
    return full_path

def create_realistic_analog_meter(reading, image_name, folder_path):
    """Create a realistic analog meter image"""
    
    # Create base image
    img_width, img_height = 600, 600
    img = np.ones((img_height, img_width, 3), dtype=np.uint8) * 240
    
    # Draw meter housing
    cv2.rectangle(img, (50, 50), (550, 550), (60, 60, 60), 3)
    
    # Draw circular meter face
    center = (300, 300)
    radius = 200
    cv2.circle(img, center, radius, (255, 255, 255), -1)
    cv2.circle(img, center, radius, (0, 0, 0), 3)
    
    # Add scale markings
    for i in range(10):
        angle = i * 36 - 90  # -90 to start from top
        x1 = int(center[0] + (radius - 30) * np.cos(np.radians(angle)))
        y1 = int(center[1] + (radius - 30) * np.sin(np.radians(angle)))
        x2 = int(center[0] + (radius - 10) * np.cos(np.radians(angle)))
        y2 = int(center[1] + (radius - 10) * np.sin(np.radians(angle)))
        cv2.line(img, (x1, y1), (x2, y2), (0, 0, 0), 2)
        
        # Add numbers
        x_num = int(center[0] + (radius - 45) * np.cos(np.radians(angle)))
        y_num = int(center[1] + (radius - 45) * np.sin(np.radians(angle)))
        cv2.putText(img, str(i), (x_num - 10, y_num + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Digital display area
    cv2.rectangle(img, (200, 400), (400, 450), (0, 0, 0), 2)
    cv2.rectangle(img, (205, 405), (395, 445), (0, 0, 0), -1)
    
    # Display reading in green LCD style
    reading_str = str(reading)
    cv2.putText(img, reading_str, (210, 435), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    
    # Brand and model
    cv2.putText(img, 'METER-PRO', (220, 480), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    cv2.putText(img, 'Model: MP-2000', (200, 500), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    # Consumer details
    cv2.putText(img, 'Consumer: 800100300', (60, 580), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    # Save the image
    full_path = os.path.join(folder_path, image_name)
    cv2.imwrite(full_path, img)
    print(f"Created: {full_path}")
    
    return full_path

# Generate improved test images
folder_path = "test_images/priya_sharma"
test_readings = [16650, 16700, 16750]

print("Generating improved OCR-friendly test images...")
print(f"Test readings: {test_readings}")
print()

for reading in test_readings:
    # Simple meter (best for OCR)
    create_simple_meter_image(
        reading,
        f"simple_meter_{reading}.jpg",
        folder_path
    )
    
    # Realistic analog meter
    create_realistic_analog_meter(
        reading,
        f"analog_meter_{reading}.jpg",
        folder_path
    )

print("\n✅ Improved test images generated!")
print("\nNew files created:")
for reading in test_readings:
    print(f"  - simple_meter_{reading}.jpg (Best for OCR)")
    print(f"  - analog_meter_{reading}.jpg (More realistic)")

print(f"\n📁 All images in: {folder_path}")
print("\nThese images should work much better with OCR systems!")