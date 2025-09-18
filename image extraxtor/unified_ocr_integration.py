import os
import sys
import time
from pathlib import Path

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Import both OCR engines
from fast_smart_ocr_engine import FastSmartOCREngine, extract_reading_fast_smart
from opencv_text_extractor import MeterTextExtractor, extract_text_from_image_opencv

class UnifiedOCRProcessor:
    """
    Unified OCR Processor that combines:
    1. Fast Smart OCR Engine (primary - optimized for speed)
    2. OpenCV Text Extractor (fallback - comprehensive processing)
    
    Processing Strategy:
    - Try Fast Smart OCR first (target: <5 seconds)
    - If Fast Smart OCR fails or confidence is low, fallback to OpenCV extractor
    - Return the best result with timing and method information
    """
    
    def __init__(self, fast_ocr_confidence_threshold=80):
        """
        Initialize the unified OCR processor
        
        Args:
            fast_ocr_confidence_threshold (int): Minimum confidence to accept fast OCR result
        """
        self.fast_engine = FastSmartOCREngine()
        self.opencv_engine = MeterTextExtractor()
        self.confidence_threshold = fast_ocr_confidence_threshold
        
    def process_image(self, image_path, debug=False, force_method=None):
        """
        Process an image using the unified OCR approach
        
        Args:
            image_path (str): Path to the image file
            debug (bool): Enable debug output
            force_method (str): Force specific method ('fast', 'opencv', or None for auto)
            
        Returns:
            dict: Standardized result with reading, confidence, method, timing
        """
        start_time = time.time()
        
        if debug:
            print(f"Unified OCR: Processing {image_path}")
            print(f"Unified OCR: Confidence threshold: {self.confidence_threshold}")
        
        # Validate image exists
        if not os.path.exists(image_path):
            return {
                'success': False,
                'error': f'Image file not found: {image_path}',
                'reading': None,
                'confidence': 0,
                'method': 'none',
                'processing_time': 0,
                'fallback_used': False
            }
        
        # Force specific method if requested
        if force_method == 'opencv':
            return self._process_with_opencv(image_path, debug, start_time)
        elif force_method == 'fast':
            return self._process_with_fast_ocr(image_path, debug, start_time, no_fallback=True)
        
        # Default: Try fast OCR first, then fallback
        return self._process_with_auto_fallback(image_path, debug, start_time)
    
    def _process_with_auto_fallback(self, image_path, debug, start_time):
        """
        Process with Fast Smart OCR first, then fallback to OpenCV if needed
        """
        if debug:
            print("Unified OCR: Using auto-fallback strategy")
        
        # Step 1: Try Fast Smart OCR
        fast_result = self._process_with_fast_ocr(image_path, debug, start_time)
        
        # Check if Fast Smart OCR was successful
        if (fast_result['success'] and 
            fast_result['confidence'] >= self.confidence_threshold):
            
            if debug:
                print(f"Unified OCR: Fast OCR successful with confidence {fast_result['confidence']}")
            
            fast_result['fallback_used'] = False
            return fast_result
        
        # Step 2: Fallback to OpenCV extractor
        if debug:
            print(f"Unified OCR: Fast OCR failed or low confidence ({fast_result.get('confidence', 0)})")
            print("Unified OCR: Falling back to OpenCV extractor...")
        
        opencv_result = self._process_with_opencv(image_path, debug, start_time)
        opencv_result['fallback_used'] = True
        opencv_result['fast_ocr_result'] = fast_result
        
        return opencv_result
    
    def _process_with_fast_ocr(self, image_path, debug, start_time, no_fallback=False):
        """
        Process image using Fast Smart OCR only
        """
        try:
            if debug:
                print("Unified OCR: Using Fast Smart OCR engine...")
            
            result = self.fast_engine.process_image(image_path, debug=debug)
            
            # Standardize result format
            standardized_result = {
                'success': result['success'],
                'reading': result.get('reading'),
                'confidence': result.get('confidence', 0),
                'method': 'fast_smart_ocr',
                'processing_time': result.get('processing_time', time.time() - start_time),
                'raw_text': result.get('raw_text', ''),
                'candidates': result.get('candidates', []),
                'fallback_used': False
            }
            
            if not result['success']:
                standardized_result['error'] = result.get('error', 'Fast OCR failed')
            
            return standardized_result
            
        except Exception as e:
            error_msg = f"Fast Smart OCR error: {str(e)}"
            if debug:
                print(f"Unified OCR Error: {error_msg}")
            
            return {
                'success': False,
                'error': error_msg,
                'reading': None,
                'confidence': 0,
                'method': 'fast_smart_ocr',
                'processing_time': time.time() - start_time,
                'fallback_used': False
            }
    
    def _process_with_opencv(self, image_path, debug, start_time):
        """
        Process image using OpenCV Text Extractor
        """
        try:
            if debug:
                print("Unified OCR: Using OpenCV text extractor...")
            
            result = self.opencv_engine.extract_numbers_from_image(image_path, debug=debug)
            
            # Standardize result format
            standardized_result = {
                'success': result['success'],
                'reading': result.get('reading'),
                'confidence': result.get('confidence', 0),
                'method': 'opencv_extractor',
                'processing_time': round(time.time() - start_time, 2),
                'raw_text': result.get('raw_text', ''),
                'candidates': result.get('all_candidates', []),
                'fallback_used': True
            }
            
            if not result['success']:
                standardized_result['error'] = result.get('error', 'OpenCV extraction failed')
            
            return standardized_result
            
        except Exception as e:
            error_msg = f"OpenCV extractor error: {str(e)}"
            if debug:
                print(f"Unified OCR Error: {error_msg}")
            
            return {
                'success': False,
                'error': error_msg,
                'reading': None,
                'confidence': 0,
                'method': 'opencv_extractor',
                'processing_time': time.time() - start_time,
                'fallback_used': True
            }
    
    def batch_process(self, image_paths, debug=False):
        """
        Process multiple images and return results with timing comparison
        """
        results = []
        total_start = time.time()
        
        for i, image_path in enumerate(image_paths):
            if debug:
                print(f"\nUnified OCR: Processing image {i+1}/{len(image_paths)}: {image_path}")
            
            result = self.process_image(image_path, debug=debug)
            results.append({
                'image_path': image_path,
                'result': result
            })
        
        total_time = time.time() - total_start
        
        # Calculate statistics
        successful_results = [r['result'] for r in results if r['result']['success']]
        fast_ocr_used = sum(1 for r in results if r['result']['method'] == 'fast_smart_ocr')
        fallback_used = sum(1 for r in results if r['result'].get('fallback_used', False))
        
        summary = {
            'total_images': len(image_paths),
            'successful_extractions': len(successful_results),
            'fast_ocr_used': fast_ocr_used,
            'fallback_used': fallback_used,
            'total_processing_time': round(total_time, 2),
            'average_time_per_image': round(total_time / len(image_paths), 2) if image_paths else 0,
            'results': results
        }
        
        return summary

# Convenience functions for easy integration
def extract_meter_reading_unified(image_path, debug=False, confidence_threshold=80, force_method=None):
    """
    Main function to extract meter reading using unified OCR approach
    
    Args:
        image_path (str): Path to the image
        debug (bool): Enable debug output
        confidence_threshold (int): Minimum confidence for fast OCR
        force_method (str): Force specific method ('fast', 'opencv', or None)
    
    Returns:
        dict: Standardized result with reading, confidence, method, timing
    """
    processor = UnifiedOCRProcessor(confidence_threshold)
    return processor.process_image(image_path, debug=debug, force_method=force_method)

def compare_ocr_methods(image_path, debug=False):
    """
    Compare both OCR methods on the same image
    
    Returns:
        dict: Results from both methods with comparison
    """
    processor = UnifiedOCRProcessor()
    
    # Test Fast Smart OCR
    fast_result = processor.process_image(image_path, debug=debug, force_method='fast')
    
    # Test OpenCV extractor
    opencv_result = processor.process_image(image_path, debug=debug, force_method='opencv')
    
    return {
        'image_path': image_path,
        'fast_smart_ocr': fast_result,
        'opencv_extractor': opencv_result,
        'speed_improvement': round(
            opencv_result['processing_time'] - fast_result['processing_time'], 2
        ) if both_successful(fast_result, opencv_result) else None,
        'both_successful': both_successful(fast_result, opencv_result),
        'readings_match': (
            fast_result.get('reading') == opencv_result.get('reading') 
            if both_successful(fast_result, opencv_result) else False
        )
    }

def both_successful(result1, result2):
    """Helper function to check if both results were successful"""
    return result1['success'] and result2['success']

# Test function
if __name__ == "__main__":
    # Example usage and testing
    processor = UnifiedOCRProcessor()
    
    # Test with sample images if available
    test_dir = Path("../test_images")
    if test_dir.exists():
        print("Testing Unified OCR Processor...")
        
        # Find test images
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
        test_images = [
            str(f) for f in test_dir.glob("*") 
            if f.suffix.lower() in image_extensions
        ]
        
        if test_images:
            print(f"Found {len(test_images)} test images")
            
            # Test first image with comparison
            test_image = test_images[0]
            print(f"\nTesting with: {test_image}")
            
            # Compare methods
            comparison = compare_ocr_methods(test_image, debug=True)
            print(f"\nComparison Result: {comparison}")
            
            # Test unified approach
            print("\nTesting unified approach...")
            unified_result = extract_meter_reading_unified(test_image, debug=True)
            print(f"\nUnified Result: {unified_result}")
        else:
            print("No test images found in test_images directory")
    else:
        print("Test images directory not found.")
        print("Example usage:")
        print("result = extract_meter_reading_unified('path/to/meter/image.jpg', debug=True)")
        print("comparison = compare_ocr_methods('path/to/meter/image.jpg', debug=True)")