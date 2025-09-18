#!/usr/bin/env python3
"""
Ultra-Fast OCR Engine - Simplified but Extremely Optimized
Using proven DSA patterns for maximum speed and reliability
"""

import cv2
import numpy as np
import pytesseract
import re
import time
import hashlib
import threading
import os
from typing import Dict, List, Tuple, Optional, Any
from collections import OrderedDict
from functools import lru_cache

class UltraFastOCR:
    """Ultra-fast OCR with proven optimizations"""
    
    def __init__(self, cache_size=1000):
        # LRU Cache (O(1) access)
        self.cache = OrderedDict()
        self.cache_size = cache_size
        self.cache_lock = threading.RLock()
        
        # Pre-compiled regex patterns for speed
        self.digit_patterns = [
            re.compile(r'\b(\d{4,7})\b'),           # 4-7 digits (primary)
            re.compile(r'\b(\d{3,8})\b'),           # 3-8 digits (fallback)
            re.compile(r'(\d{4,7})\.\d{1,2}'),      # With decimals
            re.compile(r'(\d+)'),                   # Any digits (last resort)
        ]
        
        # Optimized Tesseract configs (fastest first)
        self.fast_configs = [
            r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789',  # Fastest
            r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789',  # Second fastest
            r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789',  # Most reliable
        ]
        
        # Pre-computed kernels for morphological operations
        self.kernels = {
            'small': cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)),
            'medium': cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)),
        }
        
        # Performance stats
        self.stats = {
            'total_requests': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'total_time': 0.0
        }
        
        print("⚡ Ultra-Fast OCR Engine initialized")

    def _generate_cache_key(self, image_path: str) -> str:
        """Generate fast cache key"""
        try:
            stat = os.stat(image_path)
            key = f"{os.path.basename(image_path)}_{stat.st_size}_{stat.st_mtime}"
            return hashlib.md5(key.encode()).hexdigest()
        except:
            return hashlib.md5(image_path.encode()).hexdigest()

    @lru_cache(maxsize=50)
    def _get_optimal_threshold(self, hist_tuple: Tuple[int, ...]) -> int:
        """Fast Otsu threshold calculation using binary search"""
        hist = np.array(hist_tuple)
        total = hist.sum()
        
        if total == 0:
            return 127
        
        sum_total = np.dot(np.arange(256), hist)
        sum_background = 0
        weight_background = 0
        max_variance = 0
        threshold = 0
        
        for t in range(256):
            weight_background += hist[t]
            if weight_background == 0:
                continue
                
            weight_foreground = total - weight_background
            if weight_foreground == 0:
                break
                
            sum_background += t * hist[t]
            mean_background = sum_background / weight_background
            mean_foreground = (sum_total - sum_background) / weight_foreground
            
            # Calculate between-class variance
            variance = weight_background * weight_foreground * (mean_background - mean_foreground) ** 2
            
            if variance > max_variance:
                max_variance = variance
                threshold = t
        
        return threshold

    def _fast_preprocess(self, image: np.ndarray) -> List[Tuple[str, np.ndarray]]:
        """Ultra-fast preprocessing with minimal operations"""
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        results = []
        
        # Method 1: Direct thresholding (fastest)
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).flatten()
        optimal_thresh = self._get_optimal_threshold(tuple(hist.astype(int)))
        _, binary1 = cv2.threshold(gray, optimal_thresh, 255, cv2.THRESH_BINARY)
        results.append(('direct_threshold', binary1))
        
        # Method 2: Adaptive threshold (most reliable)
        binary2 = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        results.append(('adaptive', binary2))
        
        # Method 3: Otsu + morphological (for difficult images)
        _, binary3 = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        cleaned = cv2.morphologyEx(binary3, cv2.MORPH_CLOSE, self.kernels['small'])
        results.append(('otsu_morph', cleaned))
        
        return results

    def _extract_with_config(self, image: np.ndarray, config: str) -> Tuple[str, int]:
        """Extract text using specific Tesseract config"""
        try:
            text = pytesseract.image_to_string(image, config=config).strip()
            
            # Fast confidence estimation based on text characteristics
            confidence = 60
            if text and text.isdigit() and 3 <= len(text) <= 8:
                confidence = 85
            elif text and len(re.findall(r'\d', text)) >= 3:
                confidence = 75
            
            return text, confidence
        except:
            return "", 0

    def _find_best_number(self, text: str) -> Tuple[Optional[int], int]:
        """Find best number using pre-compiled regex patterns"""
        if not text:
            return None, 0
        
        # Try patterns in order of preference
        for pattern in self.digit_patterns:
            matches = pattern.findall(text)
            for match in matches:
                try:
                    if isinstance(match, tuple):
                        number_str = match[0]
                    else:
                        number_str = match
                    
                    number = int(number_str)
                    
                    # Validate range (typical meter readings)
                    if 100 <= number <= 99999999:
                        # Higher confidence for typical meter reading lengths
                        confidence = 85
                        if 1000 <= number <= 999999:
                            confidence = 90
                        return number, confidence
                except:
                    continue
        
        return None, 0

    def extract_meter_reading(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Ultra-fast meter reading extraction"""
        start_time = time.time()
        self.stats['total_requests'] += 1
        
        if debug:
            print(f"⚡ Ultra-Fast OCR processing: {os.path.basename(image_path)}")
        
        # Check cache first
        cache_key = self._generate_cache_key(image_path)
        with self.cache_lock:
            if cache_key in self.cache:
                result = self.cache[cache_key].copy()
                # Move to end (LRU)
                del self.cache[cache_key]
                self.cache[cache_key] = result
                
                result['processing_time'] = time.time() - start_time
                result['from_cache'] = True
                self.stats['cache_hits'] += 1
                
                if debug:
                    print(f"⚡ Cache hit! ({result['processing_time']*1000:.1f}ms)")
                
                return result
        
        self.stats['cache_misses'] += 1
        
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
            
            # Fast preprocessing
            preprocessed_images = self._fast_preprocess(image)
            
            best_number = None
            best_confidence = 0
            best_method = ""
            
            # Try each preprocessing method with each config
            for prep_name, prep_image in preprocessed_images:
                for i, config in enumerate(self.fast_configs):
                    try:
                        text, confidence = self._extract_with_config(prep_image, config)
                        
                        if text:
                            number, num_confidence = self._find_best_number(text)
                            
                            if number is not None:
                                # Combine confidences
                                final_confidence = int((confidence + num_confidence) / 2)
                                
                                if final_confidence > best_confidence:
                                    best_number = number
                                    best_confidence = final_confidence
                                    best_method = f"{prep_name}_config{i}"
                                    
                                    if debug:
                                        print(f"⚡ Found: {number} (confidence: {final_confidence}%, method: {best_method})")
                                    
                                    # Early exit for very confident results
                                    if final_confidence >= 85:
                                        break
                        
                    except Exception as e:
                        if debug:
                            print(f"  Config {i} failed: {e}")
                        continue
                
                # Early exit if we found a good result
                if best_confidence >= 85:
                    break
            
            processing_time = time.time() - start_time
            
            if best_number is not None:
                result = {
                    'success': True,
                    'reading': best_number,
                    'confidence': best_confidence,
                    'processing_time': processing_time,
                    'from_cache': False,
                    'method': best_method
                }
                
                # Cache the result
                with self.cache_lock:
                    if len(self.cache) >= self.cache_size:
                        self.cache.popitem(last=False)  # Remove oldest
                    self.cache[cache_key] = result.copy()
                
                if debug:
                    print(f"⚡ Success: {best_number} (confidence: {best_confidence}%) in {processing_time*1000:.1f}ms")
                
                return result
            else:
                return {
                    'success': False,
                    'error': 'No valid meter reading found',
                    'processing_time': processing_time,
                    'from_cache': False
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'Ultra-Fast OCR error: {str(e)}',
                'processing_time': time.time() - start_time,
                'from_cache': False
            }

    def get_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        total = self.stats['total_requests']
        hit_rate = (self.stats['cache_hits'] / max(1, total)) * 100
        avg_time = self.stats['total_time'] / max(1, total)
        
        return {
            'total_requests': total,
            'cache_hits': self.stats['cache_hits'],
            'cache_misses': self.stats['cache_misses'],
            'cache_hit_rate': hit_rate,
            'average_time': avg_time,
            'cache_size': len(self.cache)
        }

    def clear_cache(self):
        """Clear the cache"""
        with self.cache_lock:
            self.cache.clear()

# Global instance
_ultra_fast_ocr = None

def get_ultra_fast_ocr() -> UltraFastOCR:
    """Get global instance"""
    global _ultra_fast_ocr
    if _ultra_fast_ocr is None:
        _ultra_fast_ocr = UltraFastOCR()
    return _ultra_fast_ocr

def extract_reading_ultra_fast(image_path: str, debug: bool = False) -> Dict[str, Any]:
    """Main entry point for ultra-fast OCR"""
    engine = get_ultra_fast_ocr()
    return engine.extract_meter_reading(image_path, debug=debug)

if __name__ == "__main__":
    # Test the engine
    print("⚡ Testing Ultra-Fast OCR Engine")
    
    test_folders = ['../test_images/priya_sharma', 'test_images/priya_sharma']
    test_images = []
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in os.listdir(folder):
                if file.lower().endswith('.jpg'):
                    test_images.append(os.path.join(folder, file))
                    if len(test_images) >= 3:
                        break
            if test_images:
                break
    
    if test_images:
        print(f"Found {len(test_images)} test images")
        
        for test_image in test_images:
            print(f"\nTesting: {os.path.basename(test_image)}")
            
            # Test 3 runs to show caching
            times = []
            for i in range(3):
                start = time.time()
                result = extract_reading_ultra_fast(test_image, debug=(i == 0))
                elapsed = time.time() - start
                times.append(elapsed)
                
                if result['success']:
                    cache_info = " (cached)" if result.get('from_cache', False) else ""
                    print(f"  Run {i+1}: {result['reading']} ({result['confidence']}%) - {elapsed*1000:.1f}ms{cache_info}")
                else:
                    print(f"  Run {i+1}: FAILED - {result['error']} - {elapsed*1000:.1f}ms")
            
            print(f"  Average: {np.mean(times)*1000:.1f}ms, Best: {min(times)*1000:.1f}ms")
        
        # Show stats
        engine = get_ultra_fast_ocr()
        stats = engine.get_stats()
        print(f"\n📊 Performance Stats:")
        print(f"  Total Requests: {stats['total_requests']}")
        print(f"  Cache Hit Rate: {stats['cache_hit_rate']:.1f}%")
        print(f"  Cache Size: {stats['cache_size']}")
    else:
        print("No test images found")