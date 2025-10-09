"""
Authentication endpoints
"""

from flask import Blueprint, jsonify, request
from data.supabase_client import get_supabase_client
from auth.middleware import require_auth

bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@bp.route('/profile', methods=['GET'])
@require_auth
def get_profile():
    """Get current user's profile"""
    try:
        user_id = request.user_id
        supabase = get_supabase_client()
        
        # Get or create user profile
        profile = supabase.get_user_profile(user_id)
        
        if not profile:
            # Create profile if it doesn't exist
            profile = supabase.create_user_profile({
                'user_id': user_id,
                'email': request.user_email,
                'notification_channels': {
                    'email': True,
                    'sms': False,
                    'slack': False
                }
            })
        
        return jsonify({
            'success': True,
            'data': profile
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/profile', methods=['PUT'])
@require_auth
def update_profile():
    """Update current user's profile"""
    try:
        user_id = request.user_id
        data = request.get_json()
        
        supabase = get_supabase_client()
        
        # Update profile
        updated = supabase.update_user_profile(user_id, data)
        
        return jsonify({
            'success': True,
            'data': updated
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/setup', methods=['POST'])
@require_auth
def setup_user():
    """
    Initial setup for new user
    Creates profile and activates default recipe
    """
    try:
        user_id = request.user_id
        supabase = get_supabase_client()
        
        # Create user profile if it doesn't exist
        profile = supabase.get_user_profile(user_id)
        if not profile:
            profile = supabase.create_user_profile({
                'user_id': user_id,
                'email': request.user_email,
                'notification_channels': {
                    'email': True,
                    'sms': False,
                    'slack': False
                }
            })
        
        # Activate default recipe (EMA Swing Breakout)
        recipes = supabase.get_all_recipes(active_only=True)
        if recipes:
            default_recipe = recipes[0]
            
            # Check if user already has an active recipe
            active = supabase.get_active_recipe(user_id)
            if not active:
                # Activate the default recipe
                supabase.activate_recipe(user_id, default_recipe['id'])
        
        return jsonify({
            'success': True,
            'message': 'User setup complete',
            'data': {
                'profile': profile,
                'active_recipe': default_recipe['name'] if recipes else None
            }
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
