#!/usr/bin/env python3
"""
Ensure uploads folder exists and is properly configured
"""

import os

def setup_uploads_folder():
    """Create uploads folder if it doesn't exist"""
    uploads_dir = 'uploads'
    
    if not os.path.exists(uploads_dir):
        os.makedirs(uploads_dir)
        print(f"✅ Created {uploads_dir} folder")
    else:
        print(f"✅ {uploads_dir} folder already exists")
    
    # Check if folder is writable
    test_file = os.path.join(uploads_dir, 'test_write.txt')
    try:
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
        print(f"✅ {uploads_dir} folder is writable")
    except Exception as e:
        print(f"❌ {uploads_dir} folder is not writable: {e}")
    
    # List current contents
    files = os.listdir(uploads_dir)
    print(f"📁 Current files in {uploads_dir}: {len(files)} files")
    
    return True

if __name__ == "__main__":
    print("🔧 Setting up uploads folder...")
    setup_uploads_folder()
    print("🎉 Uploads folder is ready!")