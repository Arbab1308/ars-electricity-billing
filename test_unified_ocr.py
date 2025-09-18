#!/usr/bin/env python3
"""
Test script for the Unified OCR Integration
Tests both Fast Smart OCR and OpenCV fallback with real meter images
"""

import sys
import os
from pathlib import Path
import json
import time

# Add the image extractor directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'image extraxtor'))

from unified_ocr_integration import (
    UnifiedOCRProcessor,
    extract_meter_reading_unified,
    compare_ocr_methods
)

def test_single_image(image_path, debug=True):
    """Test unified OCR on a single image"""
    print(f"\n{'='*60}")
    print(f"TESTING IMAGE: {image_path}")
    print(f"{'='*60}")
    
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return None
    
    # Test with comparison between methods
    print("\n🔍 COMPARING OCR METHODS:")
    comparison = compare_ocr_methods(image_path, debug=debug)
    
    print(f"\n📊 COMPARISON RESULTS:")
    print(f"Both methods successful: {comparison['both_successful']}")
    if comparison['both_successful']:
        print(f"Readings match: {comparison['readings_match']}")
        print(f"Speed improvement: {comparison['speed_improvement']}s")
        print(f"Fast OCR reading: {comparison['fast_smart_ocr']['reading']}")
        print(f"OpenCV reading: {comparison['opencv_extractor']['reading']}")
        print(f"Fast OCR time: {comparison['fast_smart_ocr']['processing_time']}s")
        print(f"OpenCV time: {comparison['opencv_extractor']['processing_time']}s")
    else:
        print(f"Fast OCR successful: {comparison['fast_smart_ocr']['success']}")
        print(f"OpenCV successful: {comparison['opencv_extractor']['success']}")
        if comparison['fast_smart_ocr']['success']:
            print(f"Fast OCR reading: {comparison['fast_smart_ocr']['reading']}")
        if comparison['opencv_extractor']['success']:
            print(f"OpenCV reading: {comparison['opencv_extractor']['reading']}")
    
    # Test unified approach (auto-fallback)
    print(f"\n🚀 UNIFIED OCR APPROACH:")
    unified_result = extract_meter_reading_unified(image_path, debug=debug)
    
    print(f"\n✅ UNIFIED RESULTS:")
    print(f"Success: {unified_result['success']}")
    if unified_result['success']:
        print(f"Reading: {unified_result['reading']}")
        print(f"Confidence: {unified_result['confidence']}")
        print(f"Method used: {unified_result['method']}")
        print(f"Fallback used: {unified_result.get('fallback_used', False)}")
        print(f"Processing time: {unified_result['processing_time']}s")
        if unified_result.get('candidates'):
            print(f"All candidates: {unified_result['candidates']}")
    else:
        print(f"Error: {unified_result.get('error', 'Unknown error')}")
    
    return {
        'image_path': image_path,
        'comparison': comparison,
        'unified_result': unified_result
    }

def test_batch_processing(test_images, debug=False):
    """Test batch processing with multiple images"""
    print(f"\n{'='*60}")
    print(f"BATCH PROCESSING TEST")
    print(f"{'='*60}")
    
    processor = UnifiedOCRProcessor()
    batch_results = processor.batch_process(test_images, debug=debug)
    
    print(f"\n📈 BATCH RESULTS SUMMARY:")
    print(f"Total images processed: {batch_results['total_images']}")
    print(f"Successful extractions: {batch_results['successful_extractions']}")
    print(f"Fast OCR used: {batch_results['fast_ocr_used']}")
    print(f"Fallback used: {batch_results['fallback_used']}")
    print(f"Total processing time: {batch_results['total_processing_time']}s")
    print(f"Average time per image: {batch_results['average_time_per_image']}s")
    
    return batch_results

def main():
    """Main test function"""
    print("🔬 UNIFIED OCR INTEGRATION TEST")
    print("=" * 60)
    
    # Find test images
    test_images_dir = Path("test_images/priya_sharma")
    
    if not test_images_dir.exists():
        print(f"❌ Test images directory not found: {test_images_dir}")
        return
    
    # Get test images
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
    test_images = [
        str(img) for img in test_images_dir.glob("*")
        if img.suffix.lower() in image_extensions
    ]
    
    if not test_images:
        print(f"❌ No test images found in {test_images_dir}")
        return
    
    print(f"📸 Found {len(test_images)} test images:")
    for img in test_images:
        print(f"  - {img}")
    
    # Test each image individually
    individual_results = []
    for image in test_images:
        try:
            result = test_single_image(image, debug=True)
            if result:
                individual_results.append(result)
        except Exception as e:
            print(f"❌ Error testing {image}: {str(e)}")
    
    # Test batch processing
    try:
        batch_results = test_batch_processing(test_images, debug=False)
    except Exception as e:
        print(f"❌ Error in batch processing: {str(e)}")
        batch_results = None
    
    # Generate summary report
    print(f"\n{'='*60}")
    print("📋 FINAL SUMMARY REPORT")
    print(f"{'='*60}")
    
    successful_tests = sum(1 for r in individual_results if r['unified_result']['success'])
    fast_ocr_wins = sum(1 for r in individual_results 
                       if r['unified_result']['method'] == 'fast_smart_ocr')
    fallback_used = sum(1 for r in individual_results 
                       if r['unified_result'].get('fallback_used', False))
    
    print(f"✅ Successful OCR extractions: {successful_tests}/{len(individual_results)}")
    print(f"🚀 Fast OCR used: {fast_ocr_wins}/{len(individual_results)}")
    print(f"🔄 Fallback used: {fallback_used}/{len(individual_results)}")
    
    if individual_results:
        avg_time = sum(r['unified_result']['processing_time'] for r in individual_results) / len(individual_results)
        print(f"⏱️  Average processing time: {avg_time:.2f}s")
        
        # Show which images had which readings
        print(f"\n📊 EXTRACTION RESULTS:")
        for result in individual_results:
            img_name = Path(result['image_path']).name
            unified = result['unified_result']
            if unified['success']:
                method_emoji = "🚀" if unified['method'] == 'fast_smart_ocr' else "🔄"
                fallback_text = " (fallback)" if unified.get('fallback_used', False) else ""
                print(f"{method_emoji} {img_name}: {unified['reading']} "
                     f"(confidence: {unified['confidence']}, "
                     f"time: {unified['processing_time']}s{fallback_text})")
            else:
                print(f"❌ {img_name}: FAILED - {unified.get('error', 'Unknown error')}")
    
    # Save detailed results to JSON
    results_file = "unified_ocr_test_results.json"
    try:
        with open(results_file, 'w') as f:
            json.dump({
                'individual_results': individual_results,
                'batch_results': batch_results,
                'summary': {
                    'total_images': len(individual_results),
                    'successful_extractions': successful_tests,
                    'fast_ocr_used': fast_ocr_wins,
                    'fallback_used': fallback_used,
                    'average_processing_time': avg_time if individual_results else 0
                }
            }, f, indent=2, default=str)
        print(f"\n💾 Detailed results saved to: {results_file}")
    except Exception as e:
        print(f"❌ Error saving results: {str(e)}")
    
    print(f"\n🎉 TEST COMPLETED!")

if __name__ == "__main__":
    main()