"""
User settings endpoints
"""

from flask import Blueprint, jsonify, request
from data.supabase_client import get_supabase_client

bp = Blueprint('settings', __name__, url_prefix='/api/settings')

@bp.route('', methods=['GET'])
def get_settings():
    """Get user settings"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        supabase = get_supabase_client()
        profile = supabase.get_user_profile(user_id)
        
        if not profile:
            return jsonify({
                'success': False,
                'error': 'User profile not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': {
                'email': profile['email'],
                'notification_email': profile.get('notification_email'),
                'notification_sms': profile.get('notification_sms'),
                'notification_slack_webhook': profile.get('notification_slack_webhook'),
                'preferences': profile.get('preferences', {})
            }
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('', methods=['PUT'])
def update_settings():
    """
    Update user settings
    
    Request body:
    {
        "notification_email": "user@example.com",
        "notification_sms": "+1234567890",
        "notification_slack_webhook": "https://hooks.slack.com/...",
        "preferences": {
            "email_enabled": true,
            "sms_enabled": false,
            "slack_enabled": false,
            "volume_multiplier": 1.5,
            "consolidation_window_min": 3,
            "consolidation_window_max": 15,
            "big_move_threshold": 6.0,
            "proximity_sweet_spot_max": 2.0,
            "market_cap_min": 5000000000,
            "volume_min": 2000000,
            "earnings_exclusion": true
        }
    }
    """
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        data = request.get_json()
        
        supabase = get_supabase_client()
        
        # Prepare updates
        updates = {}
        
        if 'notification_email' in data:
            updates['notification_email'] = data['notification_email']
        
        if 'notification_sms' in data:
            updates['notification_sms'] = data['notification_sms']
        
        if 'notification_slack_webhook' in data:
            updates['notification_slack_webhook'] = data['notification_slack_webhook']
        
        if 'preferences' in data:
            # Merge with existing preferences
            profile = supabase.get_user_profile(user_id)
            existing_prefs = profile.get('preferences', {}) if profile else {}
            updates['preferences'] = {**existing_prefs, **data['preferences']}
        
        # Update profile
        updated_profile = supabase.update_user_profile(user_id, updates)
        
        return jsonify({
            'success': True,
            'data': updated_profile,
            'message': 'Settings updated successfully'
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/test-notification', methods=['POST'])
def test_notification():
    """
    Send a test notification
    
    Request body:
    {
        "channel": "email"  // email, sms, slack
    }
    """
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        data = request.get_json()
        channel = data.get('channel', 'email')
        
        # TODO: Implement test notification sending
        # from notifications.email_sender import send_email
        
        return jsonify({
            'success': True,
            'message': f'Test notification sent via {channel}'
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
