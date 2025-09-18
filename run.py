#!/usr/bin/env python3
"""
ARS Electricity Billing System - Startup Script
This script helps run the application with proper error handling
"""

import os
import sys
import subprocess
from pathlib import Path

def check_requirements():
    """Check if all required packages are installed"""
    try:
        import flask
        import mysql.connector
        import cv2
        import numpy
        from PIL import Image
        print("✅ All required packages are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing required package: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        return False

def check_database_connection():
    """Check if database connection is working"""
    try:
        import json
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        import mysql.connector
        conn = mysql.connector.connect(
            host=config['host'],
            user=config['user'],
            password=config['password'],
            database=config['database']
        )
        conn.close()
        print("✅ Database connection successful")
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("Please check your database configuration in config.json")
        return False

def create_directories():
    """Create necessary directories"""
    directories = ['uploads', 'logs', 'static/css', 'static/js', 'static/images']
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    print("✅ Directories created/verified")

def main():
    print("🚀 Starting ARS Electricity Billing System...")
    print("=" * 50)
    
    # Check if config.json exists
    if not os.path.exists('config.json'):
        print("❌ config.json not found!")
        print("Please create config.json with your database configuration")
        sys.exit(1)
    
    # Create necessary directories
    create_directories()
    
    # Check requirements
    if not check_requirements():
        sys.exit(1)
    
    # Check database connection
    if not check_database_connection():
        print("⚠️  Database connection failed, but starting anyway...")
        print("You may need to set up the database first")
    
    print("=" * 50)
    print("🌟 Starting Flask application...")
    print("Access the application at: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    print("=" * 50)
    
    # Start the Flask application
    try:
        from app import app
        app.run(debug=True, host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user")
    except Exception as e:
        print(f"❌ Error starting application: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()