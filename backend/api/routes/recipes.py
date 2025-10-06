"""
Recipe endpoints
"""

from flask import Blueprint, jsonify, request
from data.supabase_client import get_supabase_client

bp = Blueprint('recipes', __name__, url_prefix='/api/recipes')

@bp.route('', methods=['GET'])
def get_recipes():
    """Get all active recipes"""
    try:
        supabase = get_supabase_client()
        recipes = supabase.get_all_recipes(active_only=True)
        
        return jsonify({
            'success': True,
            'data': recipes
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/<recipe_id>', methods=['GET'])
def get_recipe(recipe_id):
    """Get recipe by ID"""
    try:
        supabase = get_supabase_client()
        recipe = supabase.get_recipe_by_id(recipe_id)
        
        if not recipe:
            return jsonify({
                'success': False,
                'error': 'Recipe not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': recipe
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/user/active', methods=['GET'])
def get_active_recipe():
    """Get user's active recipe"""
    try:
        # Get user_id from request (from auth middleware)
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        supabase = get_supabase_client()
        active_recipe = supabase.get_active_recipe(user_id)
        
        if not active_recipe:
            # No active recipe, return default (EMA Swing Breakout)
            default_recipe = supabase.get_recipe_by_name('EMA Swing Breakout')
            if default_recipe:
                # Set as active
                supabase.set_active_recipe(user_id, default_recipe['id'])
                active_recipe = supabase.get_active_recipe(user_id)
        
        return jsonify({
            'success': True,
            'data': active_recipe
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/user/activate', methods=['POST'])
def activate_recipe():
    """Set user's active recipe"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        data = request.get_json()
        recipe_id = data.get('recipe_id')
        
        if not recipe_id:
            return jsonify({
                'success': False,
                'error': 'recipe_id required'
            }), 400
        
        supabase = get_supabase_client()
        
        # Verify recipe exists
        recipe = supabase.get_recipe_by_id(recipe_id)
        if not recipe:
            return jsonify({
                'success': False,
                'error': 'Recipe not found'
            }), 404
        
        # Set as active
        user_recipe = supabase.set_active_recipe(user_id, recipe_id)
        
        return jsonify({
            'success': True,
            'data': user_recipe,
            'message': f'Recipe "{recipe["name"]}" activated'
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
