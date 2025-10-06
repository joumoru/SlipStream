"""
SlipStream Backend API
Main application initialization
"""

from flask import Flask
from flask_cors import CORS
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_app():
    """Application factory"""
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key')
    app.config['DEBUG'] = os.getenv('FLASK_DEBUG', 'False') == 'True'
    
    # CORS configuration
    CORS(app, resources={
        r"/api/*": {
            "origins": [
                "http://localhost:3000",
                "https://*.vercel.app",
                os.getenv('APP_URL', '')
            ],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # Register blueprints
    from api.routes import health
    app.register_blueprint(health.bp)
    
    # Try to register other routes
    try:
        from api.routes import recipes
        app.register_blueprint(recipes.bp)
        print("✓ Recipes routes registered")
    except Exception as e:
        print(f"✗ Failed to register recipes routes: {e}")
    
    try:
        from api.routes import screening
        app.register_blueprint(screening.bp)
        print("✓ Screening routes registered")
    except Exception as e:
        print(f"✗ Failed to register screening routes: {e}")
    
    try:
        from api.routes import positions
        app.register_blueprint(positions.bp)
        print("✓ Positions routes registered")
    except Exception as e:
        print(f"✗ Failed to register positions routes: {e}")
    
    try:
        from api.routes import monitoring
        app.register_blueprint(monitoring.bp)
        print("✓ Monitoring routes registered")
    except Exception as e:
        print(f"✗ Failed to register monitoring routes: {e}")
    
    try:
        from api.routes import settings
        app.register_blueprint(settings.bp)
        print("✓ Settings routes registered")
    except Exception as e:
        print(f"✗ Failed to register settings routes: {e}")
    
    return app

