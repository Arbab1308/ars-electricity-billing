#!/usr/bin/env python3
"""
Enhanced OCR Engine with ChatGPT-level performance
Optimizations:
- Smart preprocessing pipeline
- Parallel processing
- Result caching
- Fast preprocessing techniques
- Optimized Tesseract configurations
- Error handling and retries
"""

import cv2
import numpy as np
import pytesseract
import re
import time
import hashlib
import json
import os
from PIL import Image, ImageEnhance, ImageFilter
from concurrent.futures import ThreadPoolExecutor
import threading
from functools import lru_cache
from typing import Dict, List, Tuple, Optional, Any

class FastMeterOCR:
    """Lightning-fast OCR engine optimized for meter readings"""
    
    def __init__(self, cache_size=100, enable_parallel=True):
        """Initialize the enhanced OCR engine"""
        self.cache_size = cache_size
        self.enable_parallel = enable_parallel
        self.processing_cache = {}
        self.cache_lock = threading.Lock()
        
        # Optimized Tesseract configurations (sorted by speed)
        self.fast_configs = [
            # Fastest configs first
            ('digits_fast', r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789'),
            ('digits_decimal_fast', r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.'),
            ('single_word_fast', r'--oem 3 --psm 8'),
            # Fallback configs
            ('digits_block', r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789'),
            ('default_fast', r'--oem 3 --psm 6'),
        ]
        
        # Smart preprocessing pipeline (minimal but effective)
        self.preprocessing_pipeline = [
            self._fast_preprocess,
            self._contrast_enhance,
            self._noise_reduce,
        ]
        
        # Validation parameters
        self.validation_params = {
            'min_reading': 10,
            'max_reading': 99999999,
            'min_digits': 3,
            'max_digits': 8
        }
        
        print(f"🚀 Enhanced OCR Engine initialized (cache_size={cache_size}, parallel={enable_parallel})")
    
    def _generate_cache_key(self, image_path: str, preprocessing_method: str) -> str:
        """Generate cache key for processed images"""
        # Use file modification time and size for cache invalidation
        try:
            stat = os.stat(image_path)
            file_info = f"{stat.st_size}_{stat.st_mtime}"
            return hashlib.md5(f"{image_path}_{preprocessing_method}_{file_info}".encode()).hexdigest()
        except:
            # Fallback to simple hash
            return hashlib.md5(f"{image_path}_{preprocessing_method}".encode()).hexdigest()
    
    def _fast_preprocess(self, image: np.ndarray) -> np.ndarray:
        """Ultra-fast preprocessing for most cases"""
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Simple bilateral filter for noise reduction (faster than Gaussian)
        denoised = cv2.bilateralFilter(gray, 5, 50, 50)
        
        # Adaptive threshold (usually works best for meter readings)
        thresh = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        return thresh
    
    def _contrast_enhance(self, image: np.ndarray) -> np.ndarray:
        """Fast contrast enhancement"""
        # Convert to PIL for faster enhancement
        if len(image.shape) == 3:
            pil_img = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        else:
            pil_img = Image.fromarray(image)
        
        # Quick contrast boost
        enhancer = ImageEnhance.Contrast(pil_img)
        enhanced = enhancer.enhance(1.5)
        
        # Convert back to numpy
        result = np.array(enhanced)
        if len(result.shape) == 3:
            result = cv2.cvtColor(result, cv2.COLOR_RGB2GRAY)
        
        # Fast threshold
        _, thresh = cv2.threshold(result, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return thresh
    
    def _noise_reduce(self, image: np.ndarray) -> np.ndarray:
        """Fast noise reduction"""
        # Ensure grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Fast median filter
        denoised = cv2.medianBlur(gray, 3)
        
        # Quick morphological operation
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        cleaned = cv2.morphologyEx(denoised, cv2.MORPH_CLOSE, kernel)
        
        # OTSU threshold
        _, thresh = cv2.threshold(cleaned, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return thresh
    
    @lru_cache(maxsize=50)
    def _cached_region_extraction(self, image_hash: str, image_shape: Tuple[int, int]) -> List[Tuple[int, int, int, int]]:
        """Cache text region detection results"""
        # This is a placeholder - actual implementation would use the image
        # For now, return common meter reading regions
        h, w = image_shape
        regions = [
            (0, 0, w, h),  # Full image
            (int(w*0.1), int(h*0.3), int(w*0.8), int(h*0.4)),  # Center horizontal strip
            (int(w*0.2), int(h*0.4), int(w*0.6), int(h*0.3)),  # Center region
        ]
        return regions
    
    def _extract_text_regions(self, image: np.ndarray) -> List[np.ndarray]:
        """Fast text region extraction"""
        regions = []
        
        # Use cached regions if available
        image_hash = hashlib.md5(image.tobytes()).hexdigest()[:16]
        cached_regions = self._cached_region_extraction(image_hash, image.shape[:2])
        
        for x, y, w, h in cached_regions:
            try:
                x2 = min(image.shape[1], x + w)
                y2 = min(image.shape[0], y + h)
                region = image[y:y2, x:x2]
                if region.size > 100:  # Skip tiny regions
                    regions.append(region)
            except:
                continue
        
        return regions if regions else [image]  # Fallback to full image
    
    def _parallel_ocr_extraction(self, regions: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Run OCR on multiple regions in parallel"""
        results = []
        
        def process_region(region_data):
            region, region_idx = region_data
            region_results = []
            
            for config_name, config in self.fast_configs:
                try:
                    # Quick OCR extraction
                    text = pytesseract.image_to_string(region, config=config).strip()
                    
                    if text:
                        # Fast confidence estimation (skip slow confidence API for speed)
                        confidence = self._estimate_confidence(text, config_name)
                        
                        region_results.append({
                            'text': text,
                            'confidence': confidence,
                            'config': config_name,
                            'region': region_idx
                        })
                        
                        # Early exit for very confident results
                        if confidence > 85 and len(text) >= 3:
                            break
                            
                except Exception:
                    continue
            
            return region_results
        
        if self.enable_parallel and len(regions) > 1:
            # Parallel processing
            with ThreadPoolExecutor(max_workers=min(4, len(regions))) as executor:
                region_data = [(region, i) for i, region in enumerate(regions)]
                futures = [executor.submit(process_region, rd) for rd in region_data]
                for future in futures:
                    try:
                        results.extend(future.result(timeout=2.0))  # 2s timeout per region
                    except Exception:
                        continue
        else:
            # Sequential processing for single region or when parallel is disabled
            for i, region in enumerate(regions):
                try:
                    results.extend(process_region((region, i)))
                except Exception:
                    continue
        
        return results
    
    def _estimate_confidence(self, text: str, config_name: str) -> float:
        """Fast confidence estimation based on text characteristics"""
        base_confidence = 60
        
        # Length-based confidence
        if len(text) >= 4:
            base_confidence += 10
        if len(text) >= 5:
            base_confidence += 10
        
        # Digit ratio
        digits = sum(1 for c in text if c.isdigit())
        if digits > 0:
            digit_ratio = digits / len(text)
            base_confidence += digit_ratio * 20
        
        # Configuration-based confidence
        config_bonuses = {
            'digits_fast': 15,
            'digits_decimal_fast': 10,
            'single_word_fast': 5,
            'digits_block': 8,
            'default_fast': 0
        }
        base_confidence += config_bonuses.get(config_name, 0)
        
        return min(95, base_confidence)
    
    def _parse_meter_reading(self, ocr_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Fast meter reading parsing with smart validation"""
        candidates = []
        
        # Enhanced patterns optimized for speed
        patterns = [
            (r'\b(\d{4,7})\b', 1.0),           # High priority: 4-7 digits
            (r'(\d{4,7})\.\d{1,2}', 0.9),      # Decimals
            (r'\b(\d{3,8})\b', 0.8),           # 3-8 digits
            (r'(\d+)(?=\D|$)', 0.7),           # Any digits at word boundary
        ]
        
        for result in ocr_results:
            text = result['text']
            confidence = result['confidence']
            
            # Skip low confidence results early
            if confidence < 40:
                continue
            
            for pattern, weight in patterns:
                try:
                    matches = re.findall(pattern, text)
                    for match in matches:
                        # Clean and validate
                        number_str = re.sub(r'[^\d.]', '', str(match))
                        if not number_str or number_str == '.':
                            continue
                        
                        try:
                            number = float(number_str) if '.' in number_str else int(number_str)
                            
                            # Fast validation
                            if (self.validation_params['min_reading'] <= number <= 
                                self.validation_params['max_reading']):
                                
                                # Calculate score
                                score = confidence * weight / 100.0
                                
                                # Bonus for typical meter readings
                                if 1000 <= number <= 999999:
                                    score *= 1.1
                                
                                candidates.append({
                                    'reading': number,
                                    'score': score,
                                    'confidence': confidence,
                                    'text': text
                                })
                                
                        except ValueError:
                            continue
                            
                except Exception:
                    continue
        
        if not candidates:
            return {
                'success': False,
                'reading': None,
                'confidence': 0,
                'error': 'No valid reading found'
            }
        
        # Sort by score and return best
        candidates.sort(key=lambda x: x['score'], reverse=True)
        best = candidates[0]
        
        return {
            'success': True,
            'reading': best['reading'],
            'confidence': min(100, int(best['confidence'])),
            'raw_text': best['text'],
            'alternatives': [c['reading'] for c in candidates[1:3]]
        }
    
    def extract_meter_reading(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Main method: Extract meter reading with maximum speed"""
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
            
            # Check cache first
            cache_key = self._generate_cache_key(image_path, 'enhanced')
            with self.cache_lock:
                if cache_key in self.processing_cache:
                    cached_result = self.processing_cache[cache_key].copy()
                    cached_result['processing_time'] = time.time() - start_time
                    cached_result['from_cache'] = True
                    if debug:
                        print(f"✅ Cache hit for {os.path.basename(image_path)}")
                    return cached_result
            
            best_result = None
            best_confidence = 0
            
            # Try preprocessing methods in order of speed
            for i, preprocess_func in enumerate(self.preprocessing_pipeline):
                if debug:
                    print(f"Trying preprocessing method {i+1}/{len(self.preprocessing_pipeline)}")
                
                try:
                    # Preprocess image
                    processed_image = preprocess_func(image)
                    
                    # Extract text regions
                    regions = self._extract_text_regions(processed_image)
                    
                    # Run OCR (parallel if multiple regions)
                    ocr_results = self._parallel_ocr_extraction(regions)
                    
                    if not ocr_results:
                        continue
                    
                    # Parse results
                    result = self._parse_meter_reading(ocr_results)
                    
                    if result['success'] and result['confidence'] > best_confidence:
                        best_result = result
                        best_confidence = result['confidence']
                        
                        # Early exit for very confident results
                        if best_confidence >= 85:
                            if debug:
                                print(f"Early exit with confidence {best_confidence}")
                            break
                
                except Exception as e:
                    if debug:
                        print(f"Preprocessing method {i+1} failed: {e}")
                    continue
            
            # Finalize result
            processing_time = time.time() - start_time
            
            if best_result:
                best_result['processing_time'] = processing_time
                best_result['from_cache'] = False
                
                # Cache successful results
                if best_result['confidence'] >= 60:  # Only cache decent results
                    with self.cache_lock:
                        if len(self.processing_cache) >= self.cache_size:
                            # Remove oldest entry (simple FIFO)
                            oldest_key = next(iter(self.processing_cache))
                            del self.processing_cache[oldest_key]
                        self.processing_cache[cache_key] = best_result.copy()
                
                return best_result
            else:
                return {
                    'success': False,
                    'error': 'No reading could be extracted',
                    'processing_time': processing_time,
                    'from_cache': False
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'OCR processing failed: {str(e)}',
                'processing_time': time.time() - start_time,
                'from_cache': False
            }
    
    def clear_cache(self):
        """Clear the processing cache"""
        with self.cache_lock:
            self.processing_cache.clear()
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self.cache_lock:
            return {
                'cache_size': len(self.processing_cache),
                'max_cache_size': self.cache_size,
                'cache_keys': list(self.processing_cache.keys())
            }

# Convenience function for easy integration
def extract_reading_fast(image_path: str, debug: bool = False) -> Dict[str, Any]:
    """Fast meter reading extraction - main entry point"""
    ocr_engine = FastMeterOCR()
    return ocr_engine.extract_meter_reading(image_path, debug=debug)

# Global instance for reuse (maintains cache)
_global_ocr_engine = None

def get_global_ocr_engine() -> FastMeterOCR:
    """Get or create global OCR engine instance"""
    global _global_ocr_engine
    if _global_ocr_engine is None:
        _global_ocr_engine = FastMeterOCR(cache_size=200, enable_parallel=True)
    return _global_ocr_engine

def extract_reading_cached(image_path: str, debug: bool = False) -> Dict[str, Any]:
    """Extract reading using global cached engine"""
    engine = get_global_ocr_engine()
    return engine.extract_meter_reading(image_path, debug=debug)

if __name__ == "__main__":
    # Test the enhanced engine
    print("🚀 Testing Enhanced OCR Engine")
    
    # Find test images
    test_folders = ['../test_images/priya_sharma', 'test_images/priya_sharma', '../uploads']
    test_images = []
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in os.listdir(folder):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    test_images.append(os.path.join(folder, file))
                    break  # Just test one image
            break
    
    if test_images:
        test_image = test_images[0]
        print(f"Testing with: {os.path.basename(test_image)}")
        
        # Test multiple times to check caching
        for i in range(3):
            result = extract_reading_cached(test_image, debug=True)
            print(f"\\nRun {i+1}:")
            print(f"  Success: {result['success']}")
            print(f"  Reading: {result.get('reading', 'N/A')}")
            print(f"  Confidence: {result.get('confidence', 0)}%")
            print(f"  Time: {result.get('processing_time', 0):.3f}s")
            print(f"  Cached: {result.get('from_cache', False)}")
    else:
        print("No test images found")