"""
Monitoring routes
"""

from flask import Blueprint, jsonify, request
from auth.middleware import require_auth
from data.supabase_client import get_supabase_client
from monitoring.watchlist_monitor import WatchlistMonitor
from datetime import date

bp = Blueprint('monitoring', __name__, url_prefix='/api/monitoring')


@bp.route('/check-breakouts', methods=['POST'])
@require_auth
def check_breakouts():
    """
    Manually check watchlist for breakouts
    
    This runs the daily monitoring check on-demand
    """
    try:
        user_id = request.user_id
        
        # Get user's active recipe
        supabase = get_supabase_client()
        active_recipe = supabase.get_active_recipe(user_id)
        
        if not active_recipe:
            return jsonify({
                'success': False,
                'error': 'No active recipe found'
            }), 404
        
        recipe_id = active_recipe['recipe_id']
        
        # Run monitoring
        monitor = WatchlistMonitor()
        results = monitor.run_daily_monitoring(recipe_id)
        
        # Format response
        return jsonify({
            'success': True,
            'data': {
                'total_checked': results['total'],
                'breakouts': [
                    {
                        'ticker': b['ticker'],
                        'price': b['check_data']['close_price'],
                        'volume_multiplier': b['check_data']['volume_multiplier'],
                        'pivot': b['check_data']['breakout_criteria_met']['pivot']
                    }
                    for b in results['breakouts']
                ],
                'still_monitoring': [
                    {
                        'ticker': m['ticker'],
                        'price': m['check_data']['close_price'],
                        'distance_to_pivot': m['check_data']['distance_to_pivot_pct']
                    }
                    for m in results['monitoring']
                ],
                'failed': [
                    {
                        'ticker': f['ticker'],
                        'reason': f['reason']
                    }
                    for f in results['failed']
                ]
            },
            'message': f"Checked {results['total']} stocks. Found {len(results['breakouts'])} breakout(s)."
        }), 200
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/rules', methods=['GET'])
@require_auth
def get_monitoring_rules():
    """Get active monitoring rules for user"""
    try:
        user_id = request.user_id
        supabase = get_supabase_client()
        
        # Get user's active recipe
        active_recipe = supabase.get_active_recipe(user_id)
        
        if not active_recipe:
            return jsonify({
                'success': False,
                'error': 'No active recipe'
            }), 404
        
        recipe_id = active_recipe['recipe_id']
        recipe = supabase.get_recipe_by_id(recipe_id)
        
        if not recipe:
            return jsonify({
                'success': False,
                'error': 'Recipe not found'
            }), 404
        
        # Extract exit rules
        exit_rules = recipe.get('exit_rules', {})
        
        return jsonify({
            'success': True,
            'data': {
                'recipe_name': recipe['name'],
                'exit_rules': exit_rules
            }
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
