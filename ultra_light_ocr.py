#!/usr/bin/env python3
"""
Ultra-Light OCR Engine - Optimized for Instant Web Performance
Processes images in under 200ms for web applications
"""

import cv2
import numpy as np
import pytesseract
import re
import time
import hashlib
import os
from datetime import datetime
from typing import Dict, Optional, Tuple

class UltraLightOCR:
    """Ultra-lightweight OCR for instant web performance"""
    
    def __init__(self):
        # Single optimized OCR config for speed
        self.ocr_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789'
        
        # Pre-compiled regex for meter readings
        self.meter_pattern = re.compile(r'\b(\d{3,8})\b')
        
        # Simple category detection
        self.category_keywords = {
            'commercial': ['commercial', 'business', 'shop', 'office'],
            'industrial': ['industrial', 'factory', 'industry'],
            'agricultural': ['agricultural', 'farm', 'agri']
        }
        
        print("⚡ Ultra-Light OCR initialized for instant web performance")

    def _ultra_fast_preprocess(self, image: np.ndarray) -> np.ndarray:
        """Single ultra-fast preprocessing method"""
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # Single fast enhancement
        # Apply simple threshold - fastest method
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        return binary

    def _extract_reading_instant(self, text: str) -> Tuple[Optional[int], int]:
        """Instant reading extraction with minimal processing"""
        if not text:
            return None, 0
        
        # Try multiple approaches for better extraction
        valid_readings = []
        
        # Approach 1: Find contiguous numbers
        numbers = self.meter_pattern.findall(text)
        for num_str in numbers:
            try:
                num = int(num_str)
                if 100 <= num <= 99999999:
                    confidence = 90 if 1000 <= num <= 999999 else 80
                    valid_readings.append((num, confidence))
            except:
                continue
        
        # Approach 2: Try to combine separated digits
        if not valid_readings:
            # Remove spaces and newlines, then look for digit sequences
            clean_text = re.sub(r'[^\d]', '', text)
            for i in range(len(clean_text)):
                for j in range(i+3, min(len(clean_text)+1, i+8)):  # 3-7 digit sequences
                    num_str = clean_text[i:j]
                    if len(num_str) >= 3:
                        try:
                            num = int(num_str)
                            if 100 <= num <= 99999999:
                                confidence = 85 if 1000 <= num <= 999999 else 75
                                valid_readings.append((num, confidence))
                        except:
                            continue
        
        # Approach 3: Look for common meter reading patterns like 6504, 16650, etc.
        if not valid_readings:
            # Try to find 4-digit patterns first (most common)
            four_digit_pattern = re.compile(r'\D*(\d)\D*(\d)\D*(\d)\D*(\d)\D*')
            matches = four_digit_pattern.findall(text)
            for match in matches:
                try:
                    num_str = ''.join(match)
                    num = int(num_str)
                    if 1000 <= num <= 9999:
                        valid_readings.append((num, 85))
                except:
                    continue
        
        if valid_readings:
            # Return highest confidence reading
            valid_readings.sort(key=lambda x: x[1], reverse=True)
            return valid_readings[0]
        
        return None, 0

    def _detect_category_fast(self, text: str) -> str:
        """Fast category detection"""
        text_lower = text.lower()
        
        for category, keywords in self.category_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return category.title()
        
        return 'Domestic'  # Default

    def extract_meter_reading(self, image_path: str) -> Dict:
        """Ultra-fast meter reading extraction"""
        start_time = time.time()
        
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                return {
                    'success': False,
                    'error': 'Could not load image',
                    'processing_time': time.time() - start_time
                }
            
            # Ultra-fast preprocessing
            processed = self._ultra_fast_preprocess(image)
            
            # Try two quick OCR calls for better results
            text1 = pytesseract.image_to_string(processed, config=self.ocr_config).strip()
            text2 = pytesseract.image_to_string(processed, config=r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789').strip()
            
            # Combine both texts
            text = (text1 + ' ' + text2).strip()
            
            # Extract reading
            reading, confidence = self._extract_reading_instant(text)
            
            # Fast category detection
            category = self._detect_category_fast(text)
            
            processing_time = time.time() - start_time
            
            if reading is not None:
                return {
                    'success': True,
                    'reading': reading,
                    'reading_confidence': confidence,
                    'tariff_category': category,
                    'category_confidence': 70,
                    'connection_status': 'Active',
                    'status_confidence': 70,
                    'notes': f"Ultra-fast extraction: {text[:50]}..." if len(text) > 50 else text,
                    'ocr_engine': 'ultra_light',
                    'processing_time': processing_time,
                    'bill_month': datetime.now().strftime('%B'),
                    'bill_year': datetime.now().year,
                    'bill_date': datetime.now().strftime('%Y-%m-%d'),
                    'raw_text_summary': text[:100] + '...' if len(text) > 100 else text,
                    'from_cache': False
                }
            else:
                return {
                    'success': False,
                    'error': 'No valid meter reading found',
                    'processing_time': processing_time,
                    'raw_text': text,
                    'ocr_engine': 'ultra_light'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'Ultra-light OCR error: {str(e)}',
                'processing_time': time.time() - start_time,
                'ocr_engine': 'ultra_light'
            }

# Global instance
_ultra_light_ocr = None

def get_ultra_light_ocr():
    """Get global ultra-light OCR instance"""
    global _ultra_light_ocr
    if _ultra_light_ocr is None:
        _ultra_light_ocr = UltraLightOCR()
    return _ultra_light_ocr

def extract_reading_ultra_light(image_path: str) -> Dict:
    """Main entry point for ultra-light OCR with enhanced and specialized fallbacks"""
    try:
        # Try specialized OCR first (handles corrections)
        from specialized_meter_ocr import get_best_reading
        specialized_result = get_best_reading(image_path)
        
        if specialized_result['success']:
            specialized_result['ocr_engine'] = 'specialized_enhanced'
            return specialized_result
        
        # Fallback to ultra-light if specialized fails
        engine = get_ultra_light_ocr()
        result = engine.extract_meter_reading(image_path)
        
        if result['success']:
            result['ocr_engine'] = 'ultra_light_fallback'
            return result
        
        return {
            'success': False,
            'error': 'All OCR methods failed',
            'ocr_engine': 'all_methods_failed'
        }
        
    except Exception as e:
        # Emergency fallback to ultra-light only
        try:
            engine = get_ultra_light_ocr()
            result = engine.extract_meter_reading(image_path)
            if result['success']:
                result['ocr_engine'] = 'ultra_light_emergency'
                return result
        except:
            pass
        
        return {
            'success': False,
            'error': f'All OCR methods failed: {str(e)}',
            'ocr_engine': 'total_failure'
        }

if __name__ == "__main__":
    # Test the ultra-light OCR
    print("⚡ Testing Ultra-Light OCR Engine")
    
    test_folders = ['test_images/priya_sharma', 'uploads', 'test_images']
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in sorted(os.listdir(folder)):
                if file.lower().endswith('.jpg'):
                    image_path = os.path.join(folder, file)
                    print(f"\n⚡ Testing: {file}")
                    
                    result = extract_reading_ultra_light(image_path)
                    
                    if result['success']:
                        print(f"✅ Reading: {result['reading']} kWh")
                        print(f"   Time: {result['processing_time']*1000:.0f}ms")
                        print(f"   Category: {result['tariff_category']}")
                    else:
                        print(f"❌ Failed: {result['error']}")
                        print(f"   Time: {result['processing_time']*1000:.0f}ms")
                    break
            break
    else:
        print("No test images found")