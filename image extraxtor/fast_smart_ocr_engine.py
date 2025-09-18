import cv2
import numpy as np
import pytesseract
import re
from PIL import Image
import time
import os

class FastSmartOCREngine:
    """
    Fast Smart OCR Engine - Optimized for speed while maintaining accuracy
    
    Key optimizations:
    1. Minimal preprocessing (CLAHE + Otsu thresholding)
    2. Only 2 essential Tesseract configurations
    3. Enhanced regex patterns for meter reading detection
    4. Under 5-second processing time
    """
    
    def __init__(self):
        # Configure Tesseract path if needed (Windows)
        # pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        
        # Essential OCR configurations (reduced from 15 to 2)
        self.ocr_configs = [
            r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.,',  # Numbers only
            r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789.,'   # Single word numbers
        ]
        
        # Enhanced regex patterns for better meter reading detection
        self.meter_patterns = [
            r'\b\d{4,6}\.\d{1,3}\b',      # 4-6 digits with 1-3 decimal places
            r'\b\d{4,6}\b',               # 4-6 digit whole numbers
            r'\b\d{3,7}\b',               # 3-7 digit numbers (broader)
            r'\d+\.\d+',                  # Any decimal number
            r'\d{3,}',                    # Any 3+ digit sequence
        ]
    
    def fast_preprocess(self, image_path):
        """
        Fast preprocessing with only essential operations:
        1. Convert to grayscale
        2. CLAHE (Contrast Limited Adaptive Histogram Equalization)
        3. Otsu thresholding
        """
        try:
            # Read image
            img = cv2.imread(image_path)
            if img is None:
                raise ValueError(f"Could not read image from {image_path}")
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply CLAHE for better contrast
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            enhanced = clahe.apply(gray)
            
            # Otsu thresholding for binarization
            _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            return binary
            
        except Exception as e:
            raise Exception(f"Preprocessing failed: {str(e)}")
    
    def extract_text_fast(self, processed_image):
        """
        Extract text using only 2 essential OCR configurations
        """
        all_text = ""
        
        for config in self.ocr_configs:
            try:
                text = pytesseract.image_to_string(processed_image, config=config).strip()
                if text:
                    all_text += " " + text
            except Exception:
                continue  # Skip failed configs
        
        return all_text.strip()
    
    def extract_meter_reading_enhanced(self, text, debug=False):
        """
        Enhanced meter reading extraction with better pattern matching
        """
        if debug:
            print(f"Fast OCR: Analyzing text: '{text}'")
        
        candidates = []
        
        # Try each pattern in order of preference
        for i, pattern in enumerate(self.meter_patterns):
            matches = re.findall(pattern, text)
            if debug:
                print(f"Fast OCR: Pattern {i+1} ({pattern}) found: {matches}")
            
            for match in matches:
                try:
                    value = float(match) if '.' in match else int(match)
                    
                    # Expanded range for meter readings (50-999999)
                    if 50 <= value <= 999999:
                        # Prioritize based on pattern quality
                        score = self.calculate_reading_score(value, i)
                        candidates.append((value, score))
                        if debug:
                            print(f"Fast OCR: Added candidate {value} with score {score}")
                    elif debug:
                        print(f"Fast OCR: Rejected {value} (out of range)")
                        
                except ValueError:
                    if debug:
                        print(f"Fast OCR: Could not convert '{match}' to number")
                    continue
        
        if candidates:
            # Sort by score (higher is better), then by value length
            candidates.sort(key=lambda x: (x[1], len(str(int(x[0])))), reverse=True)
            best_reading = candidates[0][0]
            
            return {
                'success': True,
                'reading': best_reading,
                'confidence': 90,  # High confidence for fast OCR
                'method': 'fast_smart_ocr',
                'candidates': [c[0] for c in candidates],
                'raw_text': text
            }
        
        return {
            'success': False,
            'error': 'No valid meter reading detected',
            'reading': None,
            'confidence': 0,
            'method': 'fast_smart_ocr',
            'raw_text': text
        }
    
    def calculate_reading_score(self, value, pattern_index):
        """
        Calculate a score for a potential meter reading
        Lower pattern_index = higher priority pattern = higher score
        """
        base_score = 100 - (pattern_index * 10)  # Prefer earlier patterns
        
        # Bonus for typical meter reading ranges
        if 1000 <= value <= 99999:
            base_score += 20
        elif 100 <= value <= 999999:
            base_score += 10
        
        # Bonus for decimal readings (often more precise)
        if isinstance(value, float):
            base_score += 5
        
        return base_score
    
    def process_image(self, image_path, debug=False):
        """
        Main method to process an image and extract meter reading
        Optimized for speed (~5 seconds)
        """
        start_time = time.time()
        
        try:
            if debug:
                print(f"Fast OCR: Starting processing of {image_path}")
            
            # Step 1: Fast preprocessing
            processed_img = self.fast_preprocess(image_path)
            
            if debug:
                preprocess_time = time.time() - start_time
                print(f"Fast OCR: Preprocessing completed in {preprocess_time:.2f}s")
            
            # Step 2: Extract text with minimal OCR calls
            extracted_text = self.extract_text_fast(processed_img)
            
            if debug:
                ocr_time = time.time() - start_time
                print(f"Fast OCR: Text extraction completed in {ocr_time:.2f}s")
                print(f"Fast OCR: Extracted text: '{extracted_text}'")
            
            # Step 3: Enhanced reading detection
            result = self.extract_meter_reading_enhanced(extracted_text, debug=debug)
            
            # Add timing information
            total_time = time.time() - start_time
            result['processing_time'] = round(total_time, 2)
            
            if debug:
                print(f"Fast OCR: Total processing time: {total_time:.2f}s")
                print(f"Fast OCR: Result: {result}")
            
            return result
            
        except Exception as e:
            error_msg = f"Fast OCR processing failed: {str(e)}"
            if debug:
                print(f"Fast OCR Error: {error_msg}")
            
            return {
                'success': False,
                'error': error_msg,
                'reading': None,
                'confidence': 0,
                'method': 'fast_smart_ocr',
                'processing_time': time.time() - start_time,
                'raw_text': ''
            }

# Convenience function for easy integration
def extract_reading_fast_smart(image_path, debug=False):
    """
    Main function to extract meter reading using Fast Smart OCR
    Returns standardized result format
    """
    engine = FastSmartOCREngine()
    return engine.process_image(image_path, debug=debug)

# Test function
if __name__ == "__main__":
    # Example usage
    engine = FastSmartOCREngine()
    
    # Test with a sample image (replace with actual path)
    test_image = "test_images/sample_meter.jpg"  # Replace with actual test image
    
    if os.path.exists(test_image):
        print("Testing Fast Smart OCR Engine...")
        result = engine.process_image(test_image, debug=True)
        print(f"\nFinal Result: {result}")
    else:
        print("Test image not found. Please provide a valid image path to test.")
        print("Example usage:")
        print("result = extract_reading_fast_smart('path/to/meter/image.jpg', debug=True)")