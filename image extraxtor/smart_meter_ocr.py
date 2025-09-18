#!/usr/bin/env python3
"""
Smart Meter OCR Engine - Complete Meter Detail Extraction
Extracts meter reading, date, category, and other details like manual entry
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
from functools import lru_cache

class SmartMeterOCR:
    """Smart OCR engine that extracts complete meter details"""
    
    def __init__(self, cache_size=1000):
        # LRU Cache for performance
        self.cache = OrderedDict()
        self.cache_size = cache_size
        self.cache_lock = threading.RLock()
        
        # Pre-compiled regex patterns for different data types
        self.patterns = {
            # Meter reading patterns
            'meter_reading': [
                re.compile(r'\b(\d{4,7})\b'),           # 4-7 digits (primary)
                re.compile(r'\b(\d{3,8})\b'),           # 3-8 digits (fallback)
                re.compile(r'(\d{4,7})\.\d{1,2}'),      # With decimals
            ],
            
            # Date patterns
            'date_patterns': [
                re.compile(r'(\d{1,2})[\/\-.](\d{1,2})[\/\-.](\d{2,4})'),  # DD/MM/YYYY or DD-MM-YYYY
                re.compile(r'(\d{2,4})[\/\-.](\d{1,2})[\/\-.](\d{1,2})'),  # YYYY/MM/DD
                re.compile(r'(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{2,4})'),  # DD Month YYYY
            ],
            
            # Category patterns
            'category_patterns': [
                re.compile(r'\b(domestic|residential|house|home)\b', re.IGNORECASE),
                re.compile(r'\b(commercial|business|shop|office|store)\b', re.IGNORECASE),
                re.compile(r'\b(industrial|factory|industry|manufacturing)\b', re.IGNORECASE),
                re.compile(r'\b(agricultural|farm|agriculture|agri)\b', re.IGNORECASE),
            ],
            
            # Connection status patterns
            'status_patterns': [
                re.compile(r'\b(active|connected|on|working)\b', re.IGNORECASE),
                re.compile(r'\b(suspended|temp[^\w]*disconnect|hold)\b', re.IGNORECASE),
                re.compile(r'\b(disconnect|off|inactive|terminated)\b', re.IGNORECASE),
            ],
            
            # Unit patterns
            'unit_patterns': [
                re.compile(r'(\d+\.?\d*)\s*(kwh|kw-h|units?|kilowatt)', re.IGNORECASE),
                re.compile(r'(units?\s*consumed?:?\s*)?(\d+\.?\d*)', re.IGNORECASE),
            ],
        }
        
        # Month name mappings
        self.month_names = {
            'jan': 'January', 'january': 'January',
            'feb': 'February', 'february': 'February', 
            'mar': 'March', 'march': 'March',
            'apr': 'April', 'april': 'April',
            'may': 'May',
            'jun': 'June', 'june': 'June',
            'jul': 'July', 'july': 'July',
            'aug': 'August', 'august': 'August',
            'sep': 'September', 'september': 'September',
            'oct': 'October', 'october': 'October', 
            'nov': 'November', 'november': 'November',
            'dec': 'December', 'december': 'December'
        }
        
        # OCR configurations optimized for different content
        self.ocr_configs = [
            r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789',        # Numbers only
            r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789./',      # Numbers with separators
            r'--oem 3 --psm 6',                                               # Full text
            r'--oem 3 --psm 8',                                               # Single word
            r'--oem 3 --psm 7',                                               # Single line
        ]
        
        # Pre-computed kernels
        self.kernels = {
            'small': cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)),
            'medium': cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)),
        }
        
        print("🧠 Smart Meter OCR Engine initialized")

    def _generate_cache_key(self, image_path: str) -> str:
        """Generate cache key for processed images"""
        try:
            stat = os.stat(image_path)
            key = f"{os.path.basename(image_path)}_{stat.st_size}_{stat.st_mtime}"
            return hashlib.md5(key.encode()).hexdigest()
        except:
            return hashlib.md5(image_path.encode()).hexdigest()

    def _smart_preprocess(self, image: np.ndarray) -> List[Tuple[str, np.ndarray]]:
        """Smart preprocessing for different content types"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        results = []
        
        # Method 1: High contrast for numbers (best for meter readings)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        _, binary1 = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        results.append(('high_contrast_numbers', binary1))
        
        # Method 2: Adaptive threshold for text (best for dates/categories)
        binary2 = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        results.append(('adaptive_text', binary2))
        
        # Method 3: Edge enhanced for printed text
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        sobel = np.sqrt(sobelx**2 + sobely**2)
        sobel = np.uint8(sobel / sobel.max() * 255)
        combined = cv2.addWeighted(gray, 0.7, sobel, 0.3, 0)
        _, binary3 = cv2.threshold(combined, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        results.append(('edge_enhanced_text', binary3))
        
        return results

    def _extract_text_with_configs(self, image: np.ndarray) -> List[Tuple[str, int]]:
        """Extract text using multiple OCR configurations"""
        results = []
        
        for i, config in enumerate(self.ocr_configs):
            try:
                text = pytesseract.image_to_string(image, config=config).strip()
                if text:
                    # Estimate confidence based on text characteristics
                    confidence = self._estimate_text_confidence(text, i)
                    results.append((text, confidence))
            except:
                continue
        
        return results

    def _estimate_text_confidence(self, text: str, config_index: int) -> int:
        """Estimate confidence based on text characteristics"""
        base_confidence = 70
        
        # Bonus for different content types
        if config_index == 0 and text.isdigit():  # Numbers only config with digits
            base_confidence += 15
        elif config_index == 2 and len(text.split()) > 1:  # Full text with multiple words
            base_confidence += 10
        
        # Length bonus
        if len(text) >= 4:
            base_confidence += 5
        
        return min(95, base_confidence)

    def _extract_meter_reading(self, all_text: List[str]) -> Tuple[Optional[int], int]:
        """Extract meter reading from text"""
        best_reading = None
        best_confidence = 0
        
        for text in all_text:
            for pattern in self.patterns['meter_reading']:
                matches = pattern.findall(text)
                for match in matches:
                    try:
                        number = int(match)
                        if 100 <= number <= 99999999:  # Valid range for meter readings
                            confidence = 90 if 1000 <= number <= 999999 else 85
                            if confidence > best_confidence:
                                best_reading = number
                                best_confidence = confidence
                    except:
                        continue
        
        return best_reading, best_confidence

    def _extract_date_info(self, all_text: List[str]) -> Dict[str, Any]:
        """Extract date information from text"""
        date_info = {
            'date_found': False,
            'day': None,
            'month': None,
            'month_name': None,
            'year': None,
            'formatted_date': None
        }
        
        combined_text = ' '.join(all_text).lower()
        
        # Try different date patterns
        for pattern in self.patterns['date_patterns']:
            matches = pattern.findall(combined_text)
            for match in matches:
                try:
                    if len(match) == 3:  # (day, month, year) or (year, month, day)
                        parts = [str(part).strip() for part in match]
                        
                        # Try DD/MM/YYYY format
                        if self._is_valid_day(parts[0]) and self._is_valid_month(parts[1]):
                            day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
                            if year < 100:
                                year += 2000
                        # Try YYYY/MM/DD format
                        elif len(parts[0]) == 4 and self._is_valid_month(parts[1]):
                            year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
                        # Try DD Month YYYY format
                        elif parts[1] in self.month_names:
                            day = int(parts[0])
                            month = list(self.month_names.values()).index(self.month_names[parts[1]]) + 1
                            year = int(parts[2])
                            if year < 100:
                                year += 2000
                        else:
                            continue
                        
                        # Validate the extracted date
                        if (1 <= day <= 31 and 1 <= month <= 12 and 2020 <= year <= 2030):
                            date_info.update({
                                'date_found': True,
                                'day': day,
                                'month': month,
                                'month_name': list(self.month_names.values())[month-1],
                                'year': year,
                                'formatted_date': f"{year}-{month:02d}-{day:02d}"
                            })
                            return date_info
                except:
                    continue
        
        # If no specific date found, try to extract month and year separately
        if not date_info['date_found']:
            self._extract_month_year_separately(combined_text, date_info)
        
        return date_info

    def _is_valid_day(self, day_str: str) -> bool:
        """Check if day string is valid"""
        try:
            day = int(day_str)
            return 1 <= day <= 31
        except:
            return False

    def _is_valid_month(self, month_str: str) -> bool:
        """Check if month string is valid"""
        try:
            month = int(month_str)
            return 1 <= month <= 12
        except:
            return month_str.lower() in self.month_names

    def _extract_month_year_separately(self, text: str, date_info: Dict[str, Any]):
        """Extract month and year when full date not available"""
        # Look for year (4 digits between 2020-2030)
        year_pattern = re.compile(r'\b(202[0-9])\b')
        year_matches = year_pattern.findall(text)
        if year_matches:
            date_info['year'] = int(year_matches[0])
        
        # Look for month names
        for month_key, month_name in self.month_names.items():
            if month_key in text:
                date_info['month_name'] = month_name
                date_info['month'] = list(self.month_names.values()).index(month_name) + 1
                break

    def _extract_category(self, all_text: List[str]) -> Tuple[str, int]:
        """Extract connection category from text"""
        combined_text = ' '.join(all_text).lower()
        
        categories = [
            ('Domestic', self.patterns['category_patterns'][0]),
            ('Commercial', self.patterns['category_patterns'][1]),
            ('Industrial', self.patterns['category_patterns'][2]),
            ('Agricultural', self.patterns['category_patterns'][3])
        ]
        
        for category, pattern in categories:
            if pattern.search(combined_text):
                return category, 85
        
        return 'Domestic', 60  # Default to Domestic with lower confidence

    def _extract_connection_status(self, all_text: List[str]) -> Tuple[str, int]:
        """Extract connection status from text"""
        combined_text = ' '.join(all_text).lower()
        
        statuses = [
            ('Active', self.patterns['status_patterns'][0]),
            ('Suspended', self.patterns['status_patterns'][1]),
            ('Disconnected', self.patterns['status_patterns'][2])
        ]
        
        for status, pattern in statuses:
            if pattern.search(combined_text):
                return status, 85
        
        return 'Active', 70  # Default to Active with moderate confidence

    def _extract_additional_info(self, all_text: List[str]) -> Dict[str, Any]:
        """Extract additional information from text"""
        combined_text = ' '.join(all_text).lower()
        original_text = ' '.join(all_text)  # Preserve case for notes
        
        additional_info = {
            'consumer_number': None,
            'meter_number': None,
            'previous_reading': None,
            'units_consumed': None,
            'notes': None,
            'raw_text_summary': None
        }
        
        # Look for consumer number patterns
        consumer_patterns = [
            re.compile(r'consumer\s*no\.?\s*:?\s*(\d+)', re.IGNORECASE),
            re.compile(r'account\s*no\.?\s*:?\s*(\d+)', re.IGNORECASE),
            re.compile(r'customer\s*id\s*:?\s*(\d+)', re.IGNORECASE),
        ]
        
        for pattern in consumer_patterns:
            matches = pattern.findall(combined_text)
            if matches:
                additional_info['consumer_number'] = matches[0]
                break
        
        # Look for meter number patterns
        meter_patterns = [
            re.compile(r'meter\s*no\.?\s*:?\s*(\d+)', re.IGNORECASE),
            re.compile(r'meter\s*id\s*:?\s*(\d+)', re.IGNORECASE),
        ]
        
        for pattern in meter_patterns:
            matches = pattern.findall(combined_text)
            if matches:
                additional_info['meter_number'] = matches[0]
                break
        
        # Look for previous reading
        prev_patterns = [
            re.compile(r'previous\s*reading\s*:?\s*(\d+)', re.IGNORECASE),
            re.compile(r'last\s*reading\s*:?\s*(\d+)', re.IGNORECASE),
        ]
        
        for pattern in prev_patterns:
            matches = pattern.findall(combined_text)
            if matches:
                additional_info['previous_reading'] = int(matches[0])
                break
        
        # Extract meaningful notes/comments from text
        notes = self._extract_notes_and_comments(original_text, all_text)
        additional_info['notes'] = notes
        
        # Create a summary of raw text for reference
        if original_text:
            # Clean and summarize text for notes
            text_summary = self._create_text_summary(original_text)
            additional_info['raw_text_summary'] = text_summary
        
        return additional_info
    
    def _extract_notes_and_comments(self, original_text: str, all_text: List[str]) -> str:
        """Extract meaningful notes and comments from OCR text"""
        notes = []
        
        # Look for specific note-worthy patterns
        note_patterns = [
            re.compile(r'note\s*:?\s*(.+)', re.IGNORECASE),
            re.compile(r'remark\s*:?\s*(.+)', re.IGNORECASE),
            re.compile(r'comment\s*:?\s*(.+)', re.IGNORECASE),
            re.compile(r'observation\s*:?\s*(.+)', re.IGNORECASE),
        ]
        
        for pattern in note_patterns:
            matches = pattern.findall(original_text)
            for match in matches:
                cleaned_note = match.strip().rstrip('.,;')
                if len(cleaned_note) > 5:  # Only meaningful notes
                    notes.append(f"OCR detected: {cleaned_note}")
        
        # Extract bill/meter related observations
        bill_observations = []
        
        # Look for unusual readings or conditions
        if 'high' in original_text.lower() and ('usage' in original_text.lower() or 'consumption' in original_text.lower()):
            bill_observations.append("High usage/consumption noted")
        
        if 'estimated' in original_text.lower():
            bill_observations.append("Estimated reading")
        
        if 'penalty' in original_text.lower() or 'fine' in original_text.lower():
            bill_observations.append("Penalty/fine mentioned")
        
        if 'due' in original_text.lower() and 'date' in original_text.lower():
            bill_observations.append("Due date information present")
        
        # Add bill observations
        notes.extend(bill_observations)
        
        # If no specific notes found, create a smart summary
        if not notes and len(original_text.strip()) > 20:
            # Extract the most relevant text lines
            lines = [line.strip() for line in original_text.split('\n') if line.strip()]
            relevant_lines = []
            
            for line in lines[:5]:  # First 5 meaningful lines
                if len(line) > 10 and not line.isdigit():  # Skip pure numbers and short text
                    # Clean common OCR artifacts
                    cleaned_line = re.sub(r'[^a-zA-Z0-9\s.,:-]', '', line)
                    if len(cleaned_line) > 10:
                        relevant_lines.append(cleaned_line)
            
            if relevant_lines:
                notes.append(f"Auto-extracted: {' | '.join(relevant_lines[:2])}")
        
        return '; '.join(notes) if notes else None
    
    def _create_text_summary(self, original_text: str) -> str:
        """Create a cleaned summary of extracted text"""
        # Remove excessive whitespace and clean text
        cleaned = re.sub(r'\s+', ' ', original_text.strip())
        
        # Remove common OCR artifacts
        cleaned = re.sub(r'[|\\/_]+', ' ', cleaned)
        
        # Limit length for summary
        if len(cleaned) > 200:
            cleaned = cleaned[:200] + '...'
        
        return cleaned if len(cleaned) > 10 else None

    def extract_complete_meter_details(self, image_path: str, debug: bool = False) -> Dict[str, Any]:
        """Extract complete meter details including reading, date, category, etc."""
        start_time = time.time()
        
        if debug:
            print(f"🧠 Smart Meter OCR processing: {os.path.basename(image_path)}")
        
        # Check cache
        cache_key = self._generate_cache_key(image_path)
        with self.cache_lock:
            if cache_key in self.cache:
                result = self.cache[cache_key].copy()
                result['processing_time'] = time.time() - start_time
                result['from_cache'] = True
                if debug:
                    print(f"🧠 Cache hit! ({result['processing_time']*1000:.1f}ms)")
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
            
            # Preprocess image with different methods
            preprocessed_images = self._smart_preprocess(image)
            
            # Extract text from all preprocessing methods
            all_extracted_texts = []
            for prep_name, prep_image in preprocessed_images:
                text_results = self._extract_text_with_configs(prep_image)
                for text, confidence in text_results:
                    if text:
                        all_extracted_texts.append(text)
                        if debug:
                            print(f"  {prep_name}: '{text[:50]}...' (confidence: {confidence}%)")
            
            if not all_extracted_texts:
                return {
                    'success': False,
                    'error': 'No text could be extracted from image',
                    'processing_time': time.time() - start_time,
                    'from_cache': False
                }
            
            # Extract all details
            meter_reading, reading_confidence = self._extract_meter_reading(all_extracted_texts)
            date_info = self._extract_date_info(all_extracted_texts)
            category, category_confidence = self._extract_category(all_extracted_texts)
            status, status_confidence = self._extract_connection_status(all_extracted_texts)
            additional_info = self._extract_additional_info(all_extracted_texts)
            
            processing_time = time.time() - start_time
            
            # Build result
            result = {
                'success': meter_reading is not None,
                'processing_time': processing_time,
                'from_cache': False,
                
                # Core meter reading
                'reading': meter_reading,
                'reading_confidence': reading_confidence,
                
                # Date information
                'date_info': date_info,
                'bill_month': date_info.get('month_name', datetime.now().strftime('%B')),
                'bill_year': date_info.get('year', datetime.now().year),
                'bill_date': date_info.get('formatted_date', datetime.now().strftime('%Y-%m-%d')),
                
                # Category and status
                'tariff_category': category,
                'category_confidence': category_confidence,
                'connection_status': status,
                'status_confidence': status_confidence,
                
                # Additional details
                'consumer_number': additional_info.get('consumer_number'),
                'meter_number': additional_info.get('meter_number'),
                'previous_reading': additional_info.get('previous_reading'),
                'units_consumed': additional_info.get('units_consumed'),
                'notes': additional_info.get('notes'),
                'raw_text_summary': additional_info.get('raw_text_summary'),
                
                # Raw data for debugging
                'raw_texts': all_extracted_texts[:3],  # First 3 for debugging
                'extraction_method': 'smart_multi_config'
            }
            
            if not result['success']:
                result['error'] = 'No valid meter reading found'
            
            # Cache successful results
            if result['success'] and reading_confidence >= 70:
                with self.cache_lock:
                    if len(self.cache) >= self.cache_size:
                        self.cache.popitem(last=False)
                    self.cache[cache_key] = result.copy()
            
            if debug and result['success']:
                print(f"🧠 Extracted complete details:")
                print(f"  Reading: {meter_reading} ({reading_confidence}%)")
                print(f"  Date: {date_info.get('formatted_date', 'Not found')}")
                print(f"  Category: {category} ({category_confidence}%)")
                print(f"  Status: {status} ({status_confidence}%)")
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Smart OCR error: {str(e)}',
                'processing_time': time.time() - start_time,
                'from_cache': False
            }

    def clear_cache(self):
        """Clear the processing cache"""
        with self.cache_lock:
            self.cache.clear()

# Global instance
_smart_meter_ocr = None

def get_smart_meter_ocr() -> SmartMeterOCR:
    """Get global Smart Meter OCR instance"""
    global _smart_meter_ocr
    if _smart_meter_ocr is None:
        _smart_meter_ocr = SmartMeterOCR()
    return _smart_meter_ocr

def extract_complete_meter_details(image_path: str, debug: bool = False) -> Dict[str, Any]:
    """Main entry point for complete meter detail extraction"""
    engine = get_smart_meter_ocr()
    return engine.extract_complete_meter_details(image_path, debug=debug)

if __name__ == "__main__":
    # Test the smart OCR
    print("🧠 Testing Smart Meter OCR Engine")
    
    test_folders = ['../test_images/priya_sharma', 'test_images/priya_sharma']
    test_images = []
    
    for folder in test_folders:
        if os.path.exists(folder):
            for file in os.listdir(folder):
                if file.lower().endswith('.jpg'):
                    test_images.append(os.path.join(folder, file))
                    if len(test_images) >= 2:
                        break
            if test_images:
                break
    
    if test_images:
        for test_image in test_images:
            print(f"\nTesting: {os.path.basename(test_image)}")
            result = extract_complete_meter_details(test_image, debug=True)
            
            if result['success']:
                print(f"✅ Complete extraction successful!")
                print(f"   Reading: {result['reading']}")
                print(f"   Month: {result['bill_month']}")
                print(f"   Year: {result['bill_year']}")
                print(f"   Category: {result['tariff_category']}")
                print(f"   Status: {result['connection_status']}")
                print(f"   Time: {result['processing_time']*1000:.1f}ms")
            else:
                print(f"❌ Failed: {result['error']}")
    else:
        print("No test images found")