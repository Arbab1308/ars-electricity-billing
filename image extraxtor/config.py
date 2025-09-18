# Configuration for OpenCV Text Extractor

# Tesseract configuration
TESSERACT_CONFIG = {
    'default': r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.,',
    'single_line': r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789.,',
    'single_word': r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.,',
    'raw_line': r'--oem 3 --psm 13 -c tessedit_char_whitelist=0123456789.,'
}

# Image preprocessing parameters
PREPROCESSING = {
    'gaussian_blur_kernel': (5, 5),
    'morphology_kernel_size': (2, 2),
    'adaptive_threshold_block_size': 11,
    'adaptive_threshold_c': 2
}

# Meter reading validation
VALIDATION = {
    'min_reading': 100,
    'max_reading': 999999,
    'min_digits': 3
}

# Display settings
DISPLAY = {
    'max_width': 800,
    'contrast_alpha': 1.2,
    'brightness_beta': 10
}