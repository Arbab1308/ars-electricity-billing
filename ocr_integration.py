#!/usr/bin/env python3
"""
OCR Integration Module
Seamlessly integrates the enhanced OCR engine with the existing application
while maintaining backward compatibility.
"""

import os
import sys
import time
from datetime import datetime
from typing import Dict, Any, Optional

# Add the image extractor path
sys.path.append('image extraxtor')

# Import all OCR systems - Fast Smart OCR first for performance
try:
    from fast_smart_ocr import extract_complete_meter_details_fast, get_fast_smart_ocr
    FAST_SMART_OCR_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Fast Smart OCR not available: {e}")
    FAST_SMART_OCR_AVAILABLE = False

try:
    from smart_meter_ocr import extract_complete_meter_details, get_smart_meter_ocr
    SMART_METER_OCR_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Smart Meter OCR not available: {e}")
    SMART_METER_OCR_AVAILABLE = False

try:
    from ultra_fast_ocr import extract_reading_ultra_fast, get_ultra_fast_ocr
    ULTRA_FAST_OCR_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Ultra-Fast OCR not available: {e}")
    ULTRA_FAST_OCR_AVAILABLE = False

try:
    from lightning_ocr_engine import extract_reading_lightning, get_lightning_ocr
    LIGHTNING_OCR_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Lightning OCR not available: {e}")
    LIGHTNING_OCR_AVAILABLE = False

try:
    from enhanced_ocr_engine import extract_reading_cached, get_global_ocr_engine
    ENHANCED_OCR_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Enhanced OCR not available: {e}")
    ENHANCED_OCR_AVAILABLE = False

try:
    from opencv_text_extractor import extract_text_from_image_opencv
    ORIGINAL_OCR_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Original OCR not available: {e}")
    ORIGINAL_OCR_AVAILABLE = False

class OCRManager:
    """
    Unified OCR Manager that automatically selects the best available OCR engine
    and provides fallback mechanisms.
    """
    
    def __init__(self, prefer_fast_smart=True, enable_fallback=True):
        """
        Initialize OCR Manager
        
        Args:
            prefer_fast_smart: Whether to prefer the fast smart meter OCR engine (optimized for web)
            enable_fallback: Whether to fallback to other OCR engines if fast smart fails
        """
        self.prefer_fast_smart = prefer_fast_smart and FAST_SMART_OCR_AVAILABLE
        self.prefer_smart_meter = not self.prefer_fast_smart and SMART_METER_OCR_AVAILABLE
        self.prefer_ultra_fast = not self.prefer_fast_smart and not self.prefer_smart_meter and ULTRA_FAST_OCR_AVAILABLE
        self.prefer_lightning = not self.prefer_fast_smart and not self.prefer_smart_meter and not self.prefer_ultra_fast and LIGHTNING_OCR_AVAILABLE
        self.prefer_enhanced = not self.prefer_fast_smart and not self.prefer_smart_meter and not self.prefer_ultra_fast and not self.prefer_lightning and ENHANCED_OCR_AVAILABLE
        self.enable_fallback = enable_fallback
        self.stats = {
            'total_requests': 0,
            'fast_smart_success': 0,
            'smart_meter_success': 0,
            'ultra_fast_success': 0,
            'lightning_success': 0,
            'enhanced_success': 0,
            'original_success': 0,
            'total_failures': 0,
            'total_time': 0.0,
            'cache_hits': 0
        }
        
        print(f"🤖 OCR Manager initialized:")
        print(f"   Fast Smart OCR: {'✅ Available' if FAST_SMART_OCR_AVAILABLE else '❌ Not available'}")
        print(f"   Smart Meter OCR: {'✅ Available' if SMART_METER_OCR_AVAILABLE else '❌ Not available'}")
        print(f"   Ultra-Fast OCR: {'✅ Available' if ULTRA_FAST_OCR_AVAILABLE else '❌ Not available'}")
        print(f"   Lightning OCR: {'✅ Available' if LIGHTNING_OCR_AVAILABLE else '❌ Not available'}")
        print(f"   Enhanced OCR: {'✅ Available' if ENHANCED_OCR_AVAILABLE else '❌ Not available'}")
        print(f"   Original OCR: {'✅ Available' if ORIGINAL_OCR_AVAILABLE else '❌ Not available'}")
        preferred = 'Fast Smart' if self.prefer_fast_smart else ('Smart Meter' if self.prefer_smart_meter else ('Ultra-Fast' if self.prefer_ultra_fast else ('Lightning' if self.prefer_lightning else ('Enhanced' if self.prefer_enhanced else 'Original'))))
        print(f"   Preferred: {preferred}")
        print(f"   Fallback: {'Enabled' if self.enable_fallback else 'Disabled'}")
    
    def extract_meter_reading(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """
        Extract meter reading using the best available OCR engine
        
        Args:
            image_path: Path to the image file
            debug: Enable debug output
            
        Returns:
            Dictionary with extraction results
        """
        start_time = time.time()
        self.stats['total_requests'] += 1
        
        if debug:
            print(f"📸 OCR Manager processing: {os.path.basename(image_path)}")
        
        # Try Fast Smart OCR first (if preferred and available) - optimized for web performance
        if self.prefer_fast_smart:
            result = self._try_fast_smart_ocr(image_path, debug)
            if result['success']:
                processing_time = time.time() - start_time
                self.stats['fast_smart_success'] += 1
                self.stats['total_time'] += processing_time
                if result.get('from_cache', False):
                    self.stats['cache_hits'] += 1
                
                # Add manager metadata
                result['ocr_engine'] = 'fast_smart'
                result['manager_processing_time'] = processing_time
                
                if debug:
                    print(f"⚡ Fast Smart OCR succeeded: Reading={result['reading']}, Category={result.get('tariff_category', 'N/A')}, Time={processing_time*1000:.0f}ms")
                
                return result
            elif debug:
                print(f"⚠️ Fast Smart OCR failed: {result.get('error', 'Unknown error')}")
        
        # Try Smart Meter OCR as fallback (if available and fallback enabled)
        if (self.enable_fallback or self.prefer_smart_meter) and SMART_METER_OCR_AVAILABLE:
            result = self._try_smart_meter_ocr(image_path, debug)
            if result['success']:
                processing_time = time.time() - start_time
                self.stats['smart_meter_success'] += 1
                self.stats['total_time'] += processing_time
                if result.get('from_cache', False):
                    self.stats['cache_hits'] += 1
                
                # Add manager metadata
                result['ocr_engine'] = 'smart_meter'
                result['manager_processing_time'] = processing_time
                
                if debug:
                    print(f"🤖 Smart Meter OCR succeeded: Reading={result['reading']}, Category={result.get('tariff_category', 'N/A')}, Date={result.get('bill_date', 'N/A')}")
                
                return result
            elif debug:
                print(f"⚠️ Smart Meter OCR failed: {result.get('error', 'Unknown error')}")
        
        # Try Ultra-Fast OCR as fallback (if available and fallback enabled)
        if (self.enable_fallback or self.prefer_ultra_fast) and ULTRA_FAST_OCR_AVAILABLE:
            if debug:
                print("🔄 Trying ultra-fast OCR...")
            
            result = self._try_ultra_fast_ocr(image_path, debug)
            if result['success']:
                processing_time = time.time() - start_time
                self.stats['ultra_fast_success'] += 1
                self.stats['total_time'] += processing_time
                if result.get('from_cache', False):
                    self.stats['cache_hits'] += 1
                
                # Add manager metadata and default values for missing fields
                result['ocr_engine'] = 'ultra_fast'
                result['manager_processing_time'] = processing_time
                result['tariff_category'] = 'Domestic'  # Default
                result['bill_month'] = datetime.now().strftime('%B')
                result['bill_year'] = datetime.now().year
                result['bill_date'] = datetime.now().strftime('%Y-%m-%d')
                result['connection_status'] = 'Active'
                
                if debug:
                    print(f"⚡ Ultra-Fast OCR succeeded: {result['reading']} (confidence: {result['confidence']}%) in {result['processing_time']*1000:.1f}ms")
                
                return result
            elif debug:
                print(f"⚠️ Ultra-Fast OCR failed: {result.get('error', 'Unknown error')}")
        
        # Try Lightning OCR as fallback (if available and fallback enabled)
        if (self.enable_fallback or self.prefer_lightning) and LIGHTNING_OCR_AVAILABLE:
            if debug:
                print("🔄 Trying lightning OCR...")
            
            result = self._try_lightning_ocr(image_path, debug)
            if result['success']:
                processing_time = time.time() - start_time
                self.stats['lightning_success'] += 1
                self.stats['total_time'] += processing_time
                if result.get('from_cache', False):
                    self.stats['cache_hits'] += 1
                
                # Add manager metadata
                result['ocr_engine'] = 'lightning'
                result['manager_processing_time'] = processing_time
                
                if debug:
                    print(f"⚡ Lightning OCR succeeded: {result['reading']} (confidence: {result['confidence']}%)")
                
                return result
            elif debug:
                print(f"⚠️ Lightning OCR failed: {result.get('error', 'Unknown error')}")
        
        # Try enhanced OCR as fallback (if available and fallback enabled)
        if (self.enable_fallback or self.prefer_enhanced) and ENHANCED_OCR_AVAILABLE:
            if debug:
                print("🔄 Trying enhanced OCR...")
            
            result = self._try_enhanced_ocr(image_path, debug)
            if result['success']:
                processing_time = time.time() - start_time
                self.stats['enhanced_success'] += 1
                self.stats['total_time'] += processing_time
                if result.get('from_cache', False):
                    self.stats['cache_hits'] += 1
                
                # Add manager metadata
                result['ocr_engine'] = 'enhanced'
                result['manager_processing_time'] = processing_time
                
                if debug:
                    print(f"✅ Enhanced OCR succeeded: {result['reading']} (confidence: {result['confidence']}%)")
                
                return result
            elif debug:
                print(f"⚠️ Enhanced OCR failed: {result.get('error', 'Unknown error')}")
        
        # Try original OCR (as final fallback)
        if self.enable_fallback and ORIGINAL_OCR_AVAILABLE:
            if debug:
                print("🔄 Trying original OCR...")
            
            result = self._try_original_ocr(image_path, debug)
            processing_time = time.time() - start_time
            
            if result['success']:
                self.stats['original_success'] += 1
                self.stats['total_time'] += processing_time
                
                # Add manager metadata
                result['ocr_engine'] = 'original'
                result['manager_processing_time'] = processing_time
                
                if debug:
                    print(f"✅ Original OCR succeeded: {result['reading']} (confidence: {result['confidence']}%)")
                
                return result
            elif debug:
                print(f"⚠️ Original OCR failed: {result.get('error', 'Unknown error')}")
        
        # Both failed
        self.stats['total_failures'] += 1
        processing_time = time.time() - start_time
        self.stats['total_time'] += processing_time
        
        if debug:
            print("❌ All OCR methods failed")
        
        return {
            'success': False,
            'reading': None,
            'confidence': 0,
            'error': 'All OCR methods failed',
            'ocr_engine': 'none',
            'manager_processing_time': processing_time
        }
    
    def _try_fast_smart_ocr(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Try the fast smart OCR engine optimized for web performance"""
        try:
            result = extract_complete_meter_details_fast(image_path, debug=debug)
            return result
        except Exception as e:
            return {
                'success': False,
                'error': f'Fast Smart OCR error: {str(e)}',
                'reading': None,
                'confidence': 0
            }
    
    def _try_smart_meter_ocr(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Try the smart meter OCR engine that extracts complete details"""
        try:
            result = extract_complete_meter_details(image_path, debug=debug)
            return result
        except Exception as e:
            return {
                'success': False,
                'error': f'Smart Meter OCR error: {str(e)}',
                'reading': None,
                'confidence': 0
            }
    
    def _try_ultra_fast_ocr(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Try the ultra-fast OCR engine with proven optimizations"""
        try:
            result = extract_reading_ultra_fast(image_path, debug=debug)
            return result
        except Exception as e:
            return {
                'success': False,
                'error': f'Ultra-Fast OCR error: {str(e)}',
                'reading': None,
                'confidence': 0
            }
    
    def _try_lightning_ocr(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Try the lightning OCR engine with advanced DSA optimizations"""
        try:
            result = extract_reading_lightning(image_path, debug=debug)
            return result
        except Exception as e:
            return {
                'success': False,
                'error': f'Lightning OCR error: {str(e)}',
                'reading': None,
                'confidence': 0
            }
    
    def _try_enhanced_ocr(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Try the enhanced OCR engine"""
        try:
            result = extract_reading_cached(image_path, debug=debug)
            return result
        except Exception as e:
            return {
                'success': False,
                'error': f'Enhanced OCR error: {str(e)}',
                'reading': None,
                'confidence': 0
            }
    
    def _try_original_ocr(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Try the original OCR engine"""
        try:
            result = extract_text_from_image_opencv(image_path, debug=debug)
            # Normalize the result format to match enhanced OCR
            return {
                'success': result.get('success', False),
                'reading': result.get('reading', None),
                'confidence': result.get('confidence', 0),
                'error': result.get('error', None),
                'raw_text': result.get('raw_text', ''),
                'from_cache': False
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Original OCR error: {str(e)}',
                'reading': None,
                'confidence': 0,
                'raw_text': '',
                'from_cache': False
            }
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get OCR processing statistics"""
        total_success = (self.stats['fast_smart_success'] + self.stats['smart_meter_success'] + 
                        self.stats['ultra_fast_success'] + self.stats['lightning_success'] + 
                        self.stats['enhanced_success'] + self.stats['original_success'])
        avg_time = self.stats['total_time'] / max(1, self.stats['total_requests'])
        
        return {
            'total_requests': self.stats['total_requests'],
            'total_success': total_success,
            'success_rate': (total_success / max(1, self.stats['total_requests'])) * 100,
            'fast_smart_success': self.stats['fast_smart_success'],
            'smart_meter_success': self.stats['smart_meter_success'],
            'ultra_fast_success': self.stats['ultra_fast_success'],
            'lightning_success': self.stats['lightning_success'],
            'enhanced_success': self.stats['enhanced_success'],
            'original_success': self.stats['original_success'],
            'total_failures': self.stats['total_failures'],
            'average_processing_time': avg_time,
            'cache_hits': self.stats['cache_hits'],
            'cache_hit_rate': (self.stats['cache_hits'] / max(1, total_success)) * 100,
            'images_per_second': 1 / avg_time if avg_time > 0 else 0
        }
    
    def clear_cache(self):
        """Clear OCR cache if available"""
        cleared = False
        try:
            if FAST_SMART_OCR_AVAILABLE:
                get_fast_smart_ocr().clear_cache()
                cleared = True
        except:
            pass
        
        try:
            if SMART_METER_OCR_AVAILABLE:
                get_smart_meter_ocr().clear_cache()
                cleared = True
        except:
            pass
        
        try:
            if ULTRA_FAST_OCR_AVAILABLE:
                get_ultra_fast_ocr().clear_cache()
                cleared = True
        except:
            pass
        
        try:
            if LIGHTNING_OCR_AVAILABLE:
                get_lightning_ocr().clear_cache()
                cleared = True
        except:
            pass
        
        try:
            if ENHANCED_OCR_AVAILABLE:
                get_global_ocr_engine().clear_cache()
                cleared = True
        except:
            pass
        
        return cleared
    
    def print_statistics(self):
        """Print formatted statistics"""
        stats = self.get_statistics()
        print("\\n⚡ OCR MANAGER STATISTICS")
        print("=" * 40)
        print(f"Total Requests: {stats['total_requests']}")
        print(f"Success Rate: {stats['success_rate']:.1f}%")
        print(f"Fast Smart OCR Success: {stats['fast_smart_success']}")
        print(f"Smart Meter OCR Success: {stats['smart_meter_success']}")
        print(f"Ultra-Fast OCR Success: {stats['ultra_fast_success']}")
        print(f"Lightning OCR Success: {stats['lightning_success']}")
        print(f"Enhanced OCR Success: {stats['enhanced_success']}")
        print(f"Original OCR Success: {stats['original_success']}")
        print(f"Total Failures: {stats['total_failures']}")
        print(f"Average Processing Time: {stats['average_processing_time']:.3f}s")
        print(f"Images per Second: {stats['images_per_second']:.2f}")
        if stats['cache_hits'] > 0:
            print(f"Cache Hits: {stats['cache_hits']} ({stats['cache_hit_rate']:.1f}%)")

# Global OCR manager instance
_global_ocr_manager = None

def get_ocr_manager() -> OCRManager:
    """Get or create the global OCR manager instance"""
    global _global_ocr_manager
    if _global_ocr_manager is None:
        _global_ocr_manager = OCRManager(prefer_fast_smart=True, enable_fallback=True)
    return _global_ocr_manager

def extract_meter_reading(image_path: str, debug: bool = False) -> Dict[str, Any]:
    """
    Main entry point for meter reading extraction
    This is the function that should be used throughout the application.
    """
    manager = get_ocr_manager()
    return manager.extract_meter_reading(image_path, debug=debug)

# Backward compatibility functions
def extract_text_from_image(image_path: str, debug: bool = False) -> Dict[str, Any]:
    """Backward compatibility wrapper for the original function name"""
    return extract_meter_reading(image_path, debug=debug)

def extract_reading_from_image(image_path: str, debug: bool = False) -> Dict[str, Any]:
    """Alternative function name for consistency"""
    return extract_meter_reading(image_path, debug=debug)

# Utility functions
def test_ocr_integration(max_images: int = 3):
    """Test the OCR integration with available test images"""
    print("🧪 TESTING OCR INTEGRATION")
    print("=" * 40)
    
    # Find test images
    test_folders = ['test_images/priya_sharma', 'uploads', 'test_images']
    test_images = []
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in sorted(os.listdir(folder)):
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    test_images.append(os.path.join(folder, file))
                    if len(test_images) >= max_images:
                        break
            if test_images:
                break
    
    if not test_images:
        print("❌ No test images found!")
        return False
    
    print(f"Found {len(test_images)} test images\\n")
    
    # Test each image
    manager = get_ocr_manager()
    
    for i, image_path in enumerate(test_images):
        print(f"📸 Testing {i+1}/{len(test_images)}: {os.path.basename(image_path)}")
        
        result = manager.extract_meter_reading(image_path, debug=False)
        
        if result['success']:
            confidence = result.get('reading_confidence', result.get('confidence', 0))
            reading = result.get('reading', 'N/A')
            engine = result.get('ocr_engine', 'Unknown')
            print(f"   ✅ Success: {reading} (confidence: {confidence}%, engine: {engine})")
            
            # Show additional details if available
            if result.get('tariff_category'):
                print(f"      Category: {result['tariff_category']}, Month: {result.get('bill_month', 'N/A')}, Status: {result.get('connection_status', 'N/A')}")
        else:
            print(f"   ❌ Failed: {result['error']}")
        
        print(f"   ⏱️ Time: {result.get('manager_processing_time', 0):.3f}s")
        print()
    
    # Print statistics
    manager.print_statistics()
    return True

if __name__ == "__main__":
    # Run integration tests
    test_ocr_integration()