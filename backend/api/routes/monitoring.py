"""
Daily monitoring endpoints
"""

from flask import Blueprint, jsonify, request
from data.supabase_client import get_supabase_client

bp = Blueprint('monitoring', __name__, url_prefix='/api/monitoring')

@bp.route('/latest', methods=['GET'])
def get_latest_checks():
    """Get latest daily checks for all user's open positions"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        supabase = get_supabase_client()
        
        # Get open positions
        positions = supabase.get_user_positions(user_id, status='open')
        
        # Get latest check for each
        results = []
        for position in positions:
            latest_check = supabase.get_latest_daily_check(position['id'])
            results.append({
                'position': position,
                'latest_check': latest_check
            })
        
        return jsonify({
            'success': True,
            'data': results
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/history/<position_id>', methods=['GET'])
def get_check_history(position_id):
    """Get daily check history for a position"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        limit = request.args.get('limit', 30, type=int)
        
        supabase = get_supabase_client()
        
        # Verify position ownership
        position = supabase.get_position_by_id(position_id)
        
        if not position:
            return jsonify({
                'success': False,
                'error': 'Position not found'
            }), 404
        
        if position['user_id'] != user_id:
            return jsonify({
                'success': False,
                'error': 'Unauthorized'
            }), 403
        
        # Get checks
        checks = supabase.get_daily_checks(position_id, limit=limit)
        
        return jsonify({
            'success': True,
            'data': checks
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/run', methods=['POST'])
def run_monitoring():
    """
    Trigger daily monitoring (admin/cron only)
    
    This will check all open positions and generate HOLD/EXIT signals
    """
    try:
        # TODO: Add admin authentication check
        
        # Import here to avoid circular dependencies
        from monitoring.monitor import DailyMonitor
        
        monitor = DailyMonitor()
        results = monitor.run_daily_monitoring()
        
        return jsonify({
            'success': True,
            'data': results,
            'message': f'Monitoring complete. Checked {len(results)} positions.'
        }), 200
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
