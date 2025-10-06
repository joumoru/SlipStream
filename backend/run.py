#!/usr/bin/env python
"""
Simple script to run the Flask app
This avoids module import issues
"""

import sys
import os

# Add backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api import create_app

if __name__ == '__main__':
    app = create_app()
    # Use port 5001 because macOS uses 5000 for AirPlay
    # use_reloader=False to prevent constant restarts from file watcher
    app.run(debug=True, port=5001, host='0.0.0.0', use_reloader=False)

