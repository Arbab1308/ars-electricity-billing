import cv2
import numpy as np
import pytesseract
import re
from PIL import Image
import os

class MeterTextExtractor:
    def __init__(self):
        # Configure Tesseract path if needed (Windows)
        # pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        pass
    
    def preprocess_image(self, image_path):
        """
        Preprocess the image for better OCR results
        """
        # Read the image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image from {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Morphological operations to clean up the image
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
        
        return cleaned
    
    def extract_numbers_from_image(self, image_path, debug=False):
        """
        Extract numeric readings from meter image using OpenCV and Tesseract
        """
        try:
            # Preprocess the image
            processed_img = self.preprocess_image(image_path)
            
            if debug:
                print(f"Debug: Processing image {image_path}")
                print(f"Debug: Processed image shape: {processed_img.shape}")
            
            # Try multiple extraction approaches
            all_text = ""
            
            # Approach 1: Use Tesseract to extract text with specific config for numbers
            configs = [
                r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.,',
                r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789.,',
                r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.,',
                r'--oem 3 --psm 13 -c tessedit_char_whitelist=0123456789.,',
                r'--oem 3 --psm 6',  # Fallback without whitelist
                r'--oem 3 --psm 8',  # Fallback without whitelist
            ]
            
            for i, config in enumerate(configs):
                try:
                    text = pytesseract.image_to_string(processed_img, config=config).strip()
                    if text:
                        all_text += " " + text
                        if debug:
                            print(f"Debug: Config {i+1} extracted: '{text}'")
                except Exception as e:
                    if debug:
                        print(f"Debug: Config {i+1} failed: {e}")
                    continue
            
            # Approach 2: Try with original image if processed didn't work well
            if not all_text.strip():
                try:
                    original_img = cv2.imread(image_path)
                    if original_img is not None:
                        text = pytesseract.image_to_string(original_img, config=r'--oem 3 --psm 6')
                        all_text += " " + text
                        if debug:
                            print(f"Debug: Original image extracted: '{text}'")
                except:
                    pass
            
            if debug:
                print(f"Debug: Combined text: '{all_text.strip()}'")
            
            return self.extract_meter_reading(all_text, image_path, debug=debug)
            
        except Exception as e:
            error_msg = f"OCR processing failed: {str(e)}"
            if debug:
                print(f"Debug: {error_msg}")
            return {
                'success': False,
                'error': error_msg,
                'reading': None,
                'confidence': 0,
                'raw_text': ''
            }
    
    def extract_meter_reading(self, text, image_path, debug=False):
        """
        Extract the most likely meter reading from OCR text
        """
        if debug:
            print(f"Debug: Extracting reading from text: '{text}'")
        
        # Find all numeric patterns (including decimals)
        patterns = [
            r'\b\d{4,6}\.\d{1,2}\b',  # 4-6 digits with 1-2 decimal places
            r'\b\d{4,6}\b',           # 4-6 digits (typical meter readings)
            r'\b\d{3,7}\b',           # 3-7 digits (broader range)
            r'\d{3,}',                # Any sequence of 3+ digits (fallback)
        ]
        
        candidates = []
        
        for i, pattern in enumerate(patterns):
            matches = re.findall(pattern, text)
            if debug:
                print(f"Debug: Pattern {i+1} ({pattern}) found matches: {matches}")
            for match in matches:
                try:
                    value = float(match) if '.' in match else int(match)
                    # Filter reasonable meter readings (typically 100-999999)
                    if 100 <= value <= 999999:
                        candidates.append(value)
                        if debug:
                            print(f"Debug: Added candidate: {value}")
                    elif debug:
                        print(f"Debug: Rejected value {value} (out of range 100-999999)")
                except ValueError:
                    if debug:
                        print(f"Debug: Could not convert '{match}' to number")
                    continue
        
        if not candidates:
            # Fallback: try to find any sequence of 3+ digits
            fallback_matches = re.findall(r'\d{3,}', text)
            for match in fallback_matches:
                try:
                    value = int(match)
                    if 100 <= value <= 999999:
                        candidates.append(value)
                except ValueError:
                    continue
        
        if candidates:
            # Return the most likely reading (longest number or most common)
            best_reading = max(candidates, key=lambda x: len(str(int(x))))
            
            return {
                'success': True,
                'reading': best_reading,
                'confidence': 85,  # Estimated confidence
                'all_candidates': candidates,
                'raw_text': text.strip()
            }
        else:
            return {
                'success': False,
                'error': "No valid meter reading found in image",
                'reading': None,
                'confidence': 0,
                'raw_text': text.strip()
            }
    
    def enhance_image_for_display(self, image_path, output_path=None):
        """
        Create an enhanced version of the image for display purposes
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None
            
            # Resize if too large
            height, width = img.shape[:2]
            if width > 800:
                scale = 800 / width
                new_width = int(width * scale)
                new_height = int(height * scale)
                img = cv2.resize(img, (new_width, new_height))
            
            # Enhance contrast and brightness
            enhanced = cv2.convertScaleAbs(img, alpha=1.2, beta=10)
            
            if output_path:
                cv2.imwrite(output_path, enhanced)
                return output_path
            else:
                return enhanced
                
        except Exception as e:
            print(f"Error enhancing image: {e}")
            return None

# Convenience function for easy integration
def extract_text_from_image_opencv(image_path, debug=False):
    """
    Main function to extract text from meter image using OpenCV
    Returns the extracted reading or error message
    """
    extractor = MeterTextExtractor()
    result = extractor.extract_numbers_from_image(image_path, debug=debug)
    
    if result['success']:
        return {
            'reading': result['reading'],
            'confidence': result['confidence'],
            'raw_text': result.get('raw_text', ''),
            'success': True
        }
    else:
        return {
            'error': result['error'],
            'raw_text': result.get('raw_text', ''),
            'success': False
        }
