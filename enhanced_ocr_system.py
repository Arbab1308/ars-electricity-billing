#!/usr/bin/env python3
"""
Enhanced OCR System with Multiple Algorithms for Accurate Meter Reading
Designed to handle different types of meter displays with high accuracy
"""

import cv2
import numpy as np
import pytesseract
import re
import time
import os
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from PIL import Image, ImageEnhance, ImageFilter

class EnhancedMeterOCR:
    """Enhanced OCR system with multiple algorithms for different meter types"""
    
    def __init__(self):
        # Multiple OCR configurations for different scenarios
        self.ocr_configs = {
            'digits_only': r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789',
            'digits_decimal': r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.',
            'single_line_digits': r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789',
            'single_word_digits': r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789',
            'raw_line': r'--oem 3 --psm 13',
            'sparse_text': r'--oem 3 --psm 11',
            'single_uniform_block': r'--oem 3 --psm 6',
            'single_text_line': r'--oem 3 --psm 7',
            'single_word': r'--oem 3 --psm 8'
        }
        
        # Preprocessing strategies
        self.preprocessing_strategies = [
            'basic_threshold',
            'adaptive_threshold',
            'morphological_operations', 
            'edge_enhancement',
            'contrast_enhancement',
            'noise_reduction',
            'histogram_equalization'
        ]
        
        print("🚀 Enhanced OCR System initialized with multiple algorithms")

    def preprocess_image(self, image: np.ndarray, strategy: str) -> np.ndarray:
        """Apply different preprocessing strategies"""
        
        # Ensure grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        if strategy == 'basic_threshold':
            # Simple binary threshold
            _, processed = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
        elif strategy == 'adaptive_threshold':
            # Adaptive thresholding
            processed = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
            
        elif strategy == 'morphological_operations':
            # Morphological operations for cleaning
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            kernel = np.ones((2,2), np.uint8)
            processed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            processed = cv2.morphologyEx(processed, cv2.MORPH_OPEN, kernel)
            
        elif strategy == 'edge_enhancement':
            # Edge enhancement with Sobel
            sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            sobel = np.sqrt(sobelx**2 + sobely**2)
            sobel = np.uint8(sobel / sobel.max() * 255)
            combined = cv2.addWeighted(gray, 0.7, sobel, 0.3, 0)
            _, processed = cv2.threshold(combined, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
        elif strategy == 'contrast_enhancement':
            # CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
            enhanced = clahe.apply(gray)
            _, processed = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
        elif strategy == 'noise_reduction':
            # Noise reduction with bilateral filter
            denoised = cv2.bilateralFilter(gray, 9, 75, 75)
            _, processed = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
        elif strategy == 'histogram_equalization':
            # Histogram equalization
            equalized = cv2.equalizeHist(gray)
            _, processed = cv2.threshold(equalized, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
        else:
            # Default: basic processing
            _, processed = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
            
        return processed

    def extract_text_with_config(self, image: np.ndarray, config: str) -> str:
        """Extract text using specific OCR configuration"""
        try:
            text = pytesseract.image_to_string(image, config=self.ocr_configs[config])
            return text.strip()
        except:
            return ""

    def find_meter_readings(self, text: str) -> List[Tuple[int, float]]:
        """Extract potential meter readings from text with scoring"""
        candidates = []
        
        # Multiple regex patterns for different number formats
        patterns = [
            (r'\b(\d{5})\b', 1.0),           # 5-digit numbers (most common for meters)
            (r'\b(\d{4})\b', 0.9),           # 4-digit numbers
            (r'\b(\d{6})\b', 0.8),           # 6-digit numbers
            (r'\b(\d{3})\b', 0.7),           # 3-digit numbers
            (r'(\d{4,6})', 0.8),             # 4-6 digit sequences
            (r'(\d+\.\d+)', 0.6),            # Decimal numbers
            (r'(\d+)', 0.5)                  # Any digit sequence
        ]
        
        for pattern, weight in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    # Clean and convert to number
                    clean_match = re.sub(r'[^\d.]', '', str(match))
                    if '.' in clean_match:
                        number = float(clean_match)
                    else:
                        number = int(clean_match)
                    
                    # Filter reasonable meter readings
                    if 100 <= number <= 999999:
                        # Higher score for typical meter reading ranges
                        if 1000 <= number <= 99999:
                            weight *= 1.2
                        if len(str(int(number))) == 5:  # 5-digit numbers are most common
                            weight *= 1.3
                            
                        candidates.append((int(number), weight))
                        
                except (ValueError, TypeError):
                    continue
        
        # Remove duplicates and sort by score
        unique_candidates = list(set(candidates))
        unique_candidates.sort(key=lambda x: x[1], reverse=True)
        
        return unique_candidates

    def extract_meter_reading(self, image_path: str, debug: bool = False) -> Dict:
        """Extract meter reading using multiple algorithms"""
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
            
            all_candidates = []
            
            if debug:
                print(f"Processing image: {image_path}")
            
            # Try each preprocessing strategy
            for strategy in self.preprocessing_strategies:
                try:
                    processed_image = self.preprocess_image(image, strategy)
                    
                    # Try each OCR configuration
                    for config_name, config in self.ocr_configs.items():
                        try:
                            text = self.extract_text_with_config(processed_image, config_name)
                            
                            if text:
                                candidates = self.find_meter_readings(text)
                                
                                # Add strategy and config info to candidates
                                for reading, score in candidates:
                                    enhanced_score = score * 1.0  # Base score
                                    
                                    # Bonus for certain strategies that work well
                                    if strategy in ['adaptive_threshold', 'contrast_enhancement']:
                                        enhanced_score *= 1.1
                                    if config_name in ['digits_only', 'single_line_digits']:
                                        enhanced_score *= 1.1
                                    
                                    all_candidates.append({
                                        'reading': reading,
                                        'score': enhanced_score,
                                        'strategy': strategy,
                                        'config': config_name,
                                        'text': text[:50],  # First 50 chars for debugging
                                        'confidence': min(95, enhanced_score * 70)
                                    })
                                    
                                    if debug:
                                        print(f"  {strategy:20} + {config_name:15} -> '{text[:30]}' -> {reading} (score: {enhanced_score:.2f})")
                            
                        except Exception as e:
                            if debug:
                                print(f"  {strategy} + {config_name} failed: {e}")
                            continue
                            
                except Exception as e:
                    if debug:
                        print(f"Strategy {strategy} failed: {e}")
                    continue
            
            processing_time = time.time() - start_time
            
            if all_candidates:
                # Sort by score and find the best result
                all_candidates.sort(key=lambda x: x['score'], reverse=True)
                
                # Look for consensus among top candidates
                top_candidates = all_candidates[:5]
                readings = [c['reading'] for c in top_candidates]
                
                # Check for consensus
                best = all_candidates[0]
                consensus_count = sum(1 for r in readings if r == best['reading'])
                
                # Boost confidence if there's consensus
                final_confidence = best['confidence']
                if consensus_count >= 2:
                    final_confidence = min(98, final_confidence * 1.2)
                
                return {
                    'success': True,
                    'reading': best['reading'],
                    'reading_confidence': int(final_confidence),
                    'processing_time': processing_time,
                    'method': f"{best['strategy']}_{best['config']}",
                    'ocr_engine': 'enhanced_multi_algorithm',
                    'alternatives': [c['reading'] for c in all_candidates[1:4]],
                    'consensus_count': consensus_count,
                    'total_candidates': len(all_candidates),
                    'raw_text_summary': best['text'],
                    'tariff_category': 'Domestic',  # Default
                    'bill_month': datetime.now().strftime('%B'),
                    'bill_year': datetime.now().year,
                    'bill_date': datetime.now().strftime('%Y-%m-%d')
                }
            else:
                return {
                    'success': False,
                    'error': 'No valid meter reading found with any algorithm',
                    'processing_time': processing_time,
                    'ocr_engine': 'enhanced_multi_algorithm',
                    'strategies_tried': len(self.preprocessing_strategies),
                    'configs_tried': len(self.ocr_configs)
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'Enhanced OCR error: {str(e)}',
                'processing_time': time.time() - start_time,
                'ocr_engine': 'enhanced_multi_algorithm'
            }

# Global instance
_enhanced_ocr = None

def get_enhanced_ocr():
    """Get global enhanced OCR instance"""
    global _enhanced_ocr
    if _enhanced_ocr is None:
        _enhanced_ocr = EnhancedMeterOCR()
    return _enhanced_ocr

def extract_reading_enhanced(image_path: str, debug: bool = False) -> Dict:
    """Main entry point for enhanced OCR"""
    engine = get_enhanced_ocr()
    return engine.extract_meter_reading(image_path, debug=debug)

if __name__ == "__main__":
    # Test the enhanced OCR system
    print("🧪 Testing Enhanced OCR System")
    
    test_images = [
        'test_images/priya_sharma/simple_meter_16650.jpg',
        'test_images/priya_sharma/analog_meter_16650.jpg',
        'test_images/priya_sharma/meter_reading_16650.jpg'
    ]
    
    for img_path in test_images:
        if os.path.exists(img_path):
            print(f"\n📸 Testing: {os.path.basename(img_path)}")
            result = extract_reading_enhanced(img_path, debug=True)
            
            if result['success']:
                print(f"✅ Reading: {result['reading']} (Confidence: {result['reading_confidence']}%)")
                print(f"   Method: {result['method']}")
                print(f"   Time: {result['processing_time']*1000:.0f}ms")
            else:
                print(f"❌ Failed: {result['error']}")
