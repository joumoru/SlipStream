"""
Screening endpoints
"""

from flask import Blueprint, jsonify, request
from datetime import date, datetime
from data.supabase_client import get_supabase_client
from screening.screener import Screener

bp = Blueprint('screening', __name__, url_prefix='/api/screening')

@bp.route('/run', methods=['POST'])
def run_screening():
    """
    Trigger monthly screening (admin/cron only)
    
    Request body:
    {
        "recipe_id": "uuid",
        "test_mode": false,
        "test_tickers": ["AAPL", "MSFT", "NVDA"]  // Optional for testing
    }
    """
    try:
        # TODO: Add admin authentication check
        
        data = request.get_json() or {}
        recipe_id = data.get('recipe_id')
        test_mode = data.get('test_mode', False)
        test_tickers = data.get('test_tickers')
        
        if not recipe_id:
            return jsonify({
                'success': False,
                'error': 'recipe_id required'
            }), 400
        
        # Get recipe
        supabase = get_supabase_client()
        recipe = supabase.get_recipe_by_id(recipe_id)
        
        if not recipe:
            return jsonify({
                'success': False,
                'error': 'Recipe not found'
            }), 404
        
        # Initialize screener
        screener = Screener(recipe)
        
        # Run screening
        if test_mode and test_tickers:
            # Test mode: screen only specified tickers
            print(f"Running test screening on {len(test_tickers)} tickers")
            candidates = screener.run_screening(universe=test_tickers, exclude_earnings=False)
            top_3 = screener.select_top_3(candidates)
            
            # Don't save in test mode
            return jsonify({
                'success': True,
                'test_mode': True,
                'candidates_found': len(candidates),
                'top_3': top_3
            }), 200
        else:
            # Production mode: full screening
            picks = screener.run_monthly_screening()
            
            return jsonify({
                'success': True,
                'data': picks,
                'message': f'Screening complete. {len(picks)} picks generated.'
            }), 200
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/latest', methods=['GET'])
def get_latest_picks():
    """Get latest Top-3 picks for user's active recipe"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        supabase = get_supabase_client()
        
        # Get user's active recipe
        active_recipe = supabase.get_active_recipe(user_id)
        
        if not active_recipe:
            return jsonify({
                'success': False,
                'error': 'No active recipe found'
            }), 404
        
        recipe_id = active_recipe['recipe_id']
        
        # Get latest picks
        picks = supabase.get_latest_picks(recipe_id, limit=3)
        
        return jsonify({
            'success': True,
            'data': picks,
            'recipe': {
                'id': recipe_id,
                'name': active_recipe.get('recipes', {}).get('name', 'Unknown')
            }
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/history', methods=['GET'])
def get_screening_history():
    """Get historical picks for user's active recipe"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        # Get query params
        limit = request.args.get('limit', 10, type=int)
        
        supabase = get_supabase_client()
        
        # Get user's active recipe
        active_recipe = supabase.get_active_recipe(user_id)
        
        if not active_recipe:
            return jsonify({
                'success': False,
                'error': 'No active recipe found'
            }), 404
        
        recipe_id = active_recipe['recipe_id']
        
        # Get historical picks (grouped by date)
        # This is a simplified version; you might want to add grouping logic
        picks = supabase.get_latest_picks(recipe_id, limit=limit * 3)
        
        # Group by pick_date
        grouped = {}
        for pick in picks:
            pick_date = pick['pick_date']
            if pick_date not in grouped:
                grouped[pick_date] = []
            grouped[pick_date].append(pick)
        
        # Convert to list
        history = [
            {
                'date': pick_date,
                'picks': picks_list
            }
            for pick_date, picks_list in sorted(grouped.items(), reverse=True)
        ]
        
        return jsonify({
            'success': True,
            'data': history
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
