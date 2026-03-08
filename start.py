#!/usr/bin/env python3
"""
Quick start script for FriendShare development.
Run this to start the Flask development server immediately.
"""

import os
import sys

def main():
    print("=" * 60)
    print("FriendShare - Development Server")
    print("=" * 60)
    
    # Check Python version
    if sys.version_info < (3, 11):
        print("ERROR: Python 3.11+ required")
        print(f"Current version: {sys.version_info.major}.{sys.version_info.minor}")
        sys.exit(1)
    
    print(f"✓ Python version: {sys.version_info.major}.{sys.version_info.minor}")
    
    # Check dependencies
    try:
        import flask
        print(f"✓ Flask version: {flask.__version__}")
    except ImportError:
        print("ERROR: Flask not installed. Run: pip install -r requirements.txt")
        sys.exit(1)
    
    # Check environment file
    if not os.path.exists('.env'):
        print("⚠ .env file not found. Using default settings.")
        print("  Copy .env.example to .env to customize settings.")
    else:
        print("✓ Environment file found")
    
    # Check upload directory
    os.makedirs('static/uploads', exist_ok=True)
    print("✓ Upload directory ready")
    
    print("=" * 60)
    print("Starting development server...")
    print("=" * 60)
    print()
    print("Access the application at: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    print()
    
    # Import and run the app
    from app import app
    
    # Run Flask development server
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=os.environ.get('FLASK_ENV', 'development') == 'development'
    )

if __name__ == '__main__':
    main()
