"""
Health check endpoint
"""

from flask import Blueprint, jsonify
import os

bp = Blueprint('health', __name__, url_prefix='/api')

@bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'SlipStream API',
        'version': '1.0.0',
        'environment': os.getenv('FLASK_ENV', 'production')
    }), 200
