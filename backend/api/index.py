"""
Vercel serverless function entry point
"""

from api import create_app

app = create_app()

# For local development
if __name__ == '__main__':
    # Use port 5001 because macOS uses 5000 for AirPlay
    app.run(debug=True, port=5001)

