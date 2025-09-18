#!/usr/bin/env python3
"""
Fast Smart OCR Engine - Optimized for Web Performance
Reduces processing time from 2+ minutes to under 5 seconds
"""

import cv2
import numpy as np
import pytesseract
import re
import time
import hashlib
import threading
import os
from datetime import datetime, date
from typing import Dict, List, Tuple, Optional, Any
from collections import OrderedDict

class FastSmartOCR:
    """Fast Smart OCR optimized for web performance"""
    
    def __init__(self, cache_size=500):
        # LRU Cache for performance
        self.cache = OrderedDict()
        self.cache_size = cache_size
        self.cache_lock = threading.RLock()
        
        # Pre-compiled regex patterns
        self.patterns = {
            'meter_reading': [
                re.compile(r'\b(\d{4,7})\b'),        # 4-7 digits (primary)
                re.compile(r'\b(\d{3,8})\b'),        # 3-8 digits (secondary)
                re.compile(r'(\d{4})(?=\D|$)'),     # 4 digits at word boundary
                re.compile(r'(\d+)(?=\s*kwh|\s*$)', re.IGNORECASE)  # digits before kwh or end
            ],
            'category': {
                'domestic': re.compile(r'\b(domestic|residential|house|home)\b', re.IGNORECASE),
                'commercial': re.compile(r'\b(commercial|business|shop|office|store)\b', re.IGNORECASE),
                'industrial': re.compile(r'\b(industrial|factory|industry|manufacturing)\b', re.IGNORECASE),
                'agricultural': re.compile(r'\b(agricultural|farm|agriculture|agri)\b', re.IGNORECASE),
            },
            'status': {
                'active': re.compile(r'\b(active|connected|on|working)\b', re.IGNORECASE),
                'suspended': re.compile(r'\b(suspended|temp[^\w]*disconnect|hold)\b', re.IGNORECASE),
                'disconnected': re.compile(r'\b(disconnect|off|inactive|terminated)\b', re.IGNORECASE),
            }
        }
        
        # Fast OCR configs - only essential ones
        self.fast_configs = [
            r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789',  # Numbers only (primary)
            r'--oem 3 --psm 6',  # Full text (secondary)
        ]
        
        print("⚡ Fast Smart OCR Engine initialized")

    def _generate_cache_key(self, image_path: str) -> str:
        """Generate cache key for processed images"""
        try:
            stat = os.stat(image_path)
            key = f"{os.path.basename(image_path)}_{stat.st_size}_{stat.st_mtime}"
            return hashlib.md5(key.encode()).hexdigest()
        except:
            return hashlib.md5(image_path.encode()).hexdigest()

    def _fast_preprocess(self, image: np.ndarray) -> List[np.ndarray]:
        """Fast preprocessing with 2 optimized methods"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        processed_images = []
        
        # Method 1: CLAHE + OTSU (best for most meter readings)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        _, binary1 = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        processed_images.append(binary1)
        
        # Method 2: Adaptive threshold (backup for difficult images)
        binary2 = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        processed_images.append(binary2)
        
        return processed_images

    def _extract_text_fast(self, processed_images: List[np.ndarray]) -> str:
        """Fast text extraction from multiple preprocessed images"""
        all_text = []
        
        # Try both preprocessing methods with both configs
        for img in processed_images:
            for config in self.fast_configs:
                try:
                    text = pytesseract.image_to_string(img, config=config).strip()
                    if text:
                        all_text.append(text)
                except:
                    continue
        
        return ' '.join(all_text)

    def _extract_meter_reading_fast(self, text: str) -> Tuple[Optional[int], int]:
        """Fast meter reading extraction with multiple patterns"""
        candidates = []
        
        for i, pattern in enumerate(self.patterns['meter_reading']):
            matches = pattern.findall(text)
            for match in matches:
                try:
                    number = int(match)
                    if 100 <= number <= 99999999:  # Valid range
                        # Prioritize 4-6 digit readings (most common)
                        confidence = 90 if 1000 <= number <= 999999 else 75
                        # Bonus for primary pattern
                        if i == 0:
                            confidence += 5
                        candidates.append((number, confidence))
                except:
                    continue
        
        if candidates:
            # Sort by confidence, then by number (prefer larger readings if same confidence)
            candidates.sort(key=lambda x: (x[1], x[0]), reverse=True)
            return candidates[0][0], candidates[0][1]
        
        return None, 0

    def _extract_category_fast(self, text: str) -> Tuple[str, int]:
        """Fast category extraction"""
        text_lower = text.lower()
        
        for category, pattern in self.patterns['category'].items():
            if pattern.search(text_lower):
                return category.title(), 80
        
        return 'Domestic', 50  # Default

    def _extract_status_fast(self, text: str) -> Tuple[str, int]:
        """Fast status extraction"""
        text_lower = text.lower()
        
        for status, pattern in self.patterns['status'].items():
            if pattern.search(text_lower):
                return status.title(), 80
        
        return 'Active', 60  # Default

    def _extract_notes_fast(self, text: str) -> Optional[str]:
        """Fast notes extraction"""
        if len(text.strip()) < 20:
            return None
        
        # Simple note extraction
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        meaningful_lines = []
        
        for line in lines[:3]:  # Only first 3 lines for speed
            if len(line) > 10 and not line.isdigit():
                # Clean common OCR artifacts
                cleaned = re.sub(r'[^\w\s.,:-]', '', line)
                if len(cleaned) > 10:
                    meaningful_lines.append(cleaned)
        
        if meaningful_lines:
            return f"Auto-extracted: {' | '.join(meaningful_lines[:2])}"
        
        return None

    def extract_complete_meter_details(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Fast complete meter detail extraction"""
        start_time = time.time()
        
        if debug:
            print(f"⚡ Fast Smart OCR processing: {os.path.basename(image_path)}")
        
        # Check cache first
        cache_key = self._generate_cache_key(image_path)
        with self.cache_lock:
            if cache_key in self.cache:
                result = self.cache[cache_key].copy()
                result['processing_time'] = time.time() - start_time
                result['from_cache'] = True
                if debug:
                    print(f"⚡ Cache hit! ({result['processing_time']*1000:.1f}ms)")
                return result
        
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                return {
                    'success': False,
                    'error': 'Could not load image',
                    'processing_time': time.time() - start_time,
                    'from_cache': False
                }
            
            # Fast preprocessing with 2 methods
            processed_images = self._fast_preprocess(image)
            
            # Fast text extraction from all preprocessed images
            extracted_text = self._extract_text_fast(processed_images)
            
            if not extracted_text:
                return {
                    'success': False,
                    'error': 'No text could be extracted from image',
                    'processing_time': time.time() - start_time,
                    'from_cache': False
                }
            
            # Fast extractions
            meter_reading, reading_confidence = self._extract_meter_reading_fast(extracted_text)
            category, category_confidence = self._extract_category_fast(extracted_text)
            status, status_confidence = self._extract_status_fast(extracted_text)
            notes = self._extract_notes_fast(extracted_text)
            
            processing_time = time.time() - start_time
            
            # Build result
            result = {
                'success': meter_reading is not None,
                'processing_time': processing_time,
                'from_cache': False,
                
                # Core data
                'reading': meter_reading,
                'reading_confidence': reading_confidence,
                'tariff_category': category,
                'category_confidence': category_confidence,
                'connection_status': status,
                'status_confidence': status_confidence,
                'notes': notes,
                
                # Default values for compatibility
                'bill_month': datetime.now().strftime('%B'),
                'bill_year': datetime.now().year,
                'bill_date': datetime.now().strftime('%Y-%m-%d'),
                'previous_reading': None,
                'consumer_number': None,
                'meter_number': None,
                'raw_text_summary': extracted_text[:200] + '...' if len(extracted_text) > 200 else extracted_text,
                'extraction_method': 'fast_smart_ocr'
            }
            
            if not result['success']:
                result['error'] = 'No valid meter reading found'
            
            # Cache successful results
            if result['success']:
                with self.cache_lock:
                    if len(self.cache) >= self.cache_size:
                        self.cache.popitem(last=False)
                    self.cache[cache_key] = result.copy()
            
            if debug and result['success']:
                print(f"⚡ Fast extraction complete:")
                print(f"  Reading: {meter_reading} ({reading_confidence}%)")
                print(f"  Category: {category} ({category_confidence}%)")
                print(f"  Status: {status} ({status_confidence}%)")
                print(f"  Processing time: {processing_time*1000:.0f}ms")
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Fast OCR error: {str(e)}',
                'processing_time': time.time() - start_time,
                'from_cache': False
            }

    def clear_cache(self):
        """Clear the processing cache"""
        with self.cache_lock:
            self.cache.clear()

# Global instance
_fast_smart_ocr = None

def get_fast_smart_ocr() -> FastSmartOCR:
    """Get global Fast Smart OCR instance"""
    global _fast_smart_ocr
    if _fast_smart_ocr is None:
        _fast_smart_ocr = FastSmartOCR()
    return _fast_smart_ocr

def extract_complete_meter_details_fast(image_path: str, debug: bool = False) -> Dict[str, Any]:
    """Main entry point for fast meter detail extraction"""
    engine = get_fast_smart_ocr()
    return engine.extract_complete_meter_details(image_path, debug=debug)

if __name__ == "__main__":
    # Test the fast OCR
    print("⚡ Testing Fast Smart OCR Engine")
    
    test_folders = ['../test_images/priya_sharma', 'test_images/priya_sharma']
    test_images = []
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in os.listdir(folder):
                if file.lower().endswith('.jpg'):
                    test_images.append(os.path.join(folder, file))
                    break
    
    if test_images:
        for image_path in test_images[:2]:
            print(f"\n⚡ Testing: {os.path.basename(image_path)}")
            result = extract_complete_meter_details_fast(image_path, debug=True)
            
            if result['success']:
                print(f"✅ Success: {result['reading']} kWh in {result['processing_time']*1000:.0f}ms")
            else:
                print(f"❌ Failed: {result['error']}")
    else:
        print("No test images found")