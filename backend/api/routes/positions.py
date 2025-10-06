"""
Position management endpoints
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
from data.supabase_client import get_supabase_client

bp = Blueprint('positions', __name__, url_prefix='/api/positions')

@bp.route('', methods=['GET'])
def get_positions():
    """Get user's positions"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        # Get query params
        status = request.args.get('status')  # open, closed, expired
        
        supabase = get_supabase_client()
        positions = supabase.get_user_positions(user_id, status=status)
        
        return jsonify({
            'success': True,
            'data': positions
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/<position_id>', methods=['GET'])
def get_position(position_id):
    """Get position by ID"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        supabase = get_supabase_client()
        position = supabase.get_position_by_id(position_id)
        
        if not position:
            return jsonify({
                'success': False,
                'error': 'Position not found'
            }), 404
        
        # Verify ownership
        if position['user_id'] != user_id:
            return jsonify({
                'success': False,
                'error': 'Unauthorized'
            }), 403
        
        # Get latest daily check
        latest_check = supabase.get_latest_daily_check(position_id)
        
        return jsonify({
            'success': True,
            'data': {
                **position,
                'latest_check': latest_check
            }
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('', methods=['POST'])
def create_position():
    """
    Create a new position (log entry)
    
    Request body:
    {
        "pick_id": "uuid",  // Optional
        "ticker": "NVDA",
        "strike_price": 500.00,
        "expiration_date": "2024-11-15",
        "contracts": 5,
        "entry_price": 12.50,
        "entry_date": "2024-10-15T14:30:00Z",
        "entry_underlying_price": 485.00,
        "entry_notes": "Broke pivot on 1.7x volume"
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
        
        # Validate required fields
        required = ['ticker', 'strike_price', 'expiration_date', 'contracts', 'entry_price']
        for field in required:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'{field} is required'
                }), 400
        
        supabase = get_supabase_client()
        
        # Get user's active recipe
        active_recipe = supabase.get_active_recipe(user_id)
        if not active_recipe:
            return jsonify({
                'success': False,
                'error': 'No active recipe found'
            }), 404
        
        # Prepare position data
        position_data = {
            'user_id': user_id,
            'recipe_id': active_recipe['recipe_id'],
            'pick_id': data.get('pick_id'),
            'ticker': data['ticker'].upper(),
            'strike_price': float(data['strike_price']),
            'expiration_date': data['expiration_date'],
            'contracts': int(data['contracts']),
            'entry_price': float(data['entry_price']),
            'entry_date': data.get('entry_date', datetime.utcnow().isoformat()),
            'entry_underlying_price': data.get('entry_underlying_price'),
            'entry_notes': data.get('entry_notes'),
            'status': 'open'
        }
        
        # Create position
        position = supabase.create_position(position_data)
        
        # TODO: Send entry confirmation notification
        
        return jsonify({
            'success': True,
            'data': position,
            'message': f'Position created for {position["ticker"]}'
        }), 201
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/<position_id>/exit', methods=['PUT'])
def exit_position(position_id):
    """
    Close a position
    
    Request body:
    {
        "exit_price": 15.75,
        "exit_date": "2024-10-20T09:35:00Z",
        "exit_reason": "rule_triggered",  // rule_triggered, manual, expired, other
        "exit_underlying_price": 510.00,
        "exit_notes": "Close fell below both EMAs"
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
        
        if 'exit_price' not in data:
            return jsonify({
                'success': False,
                'error': 'exit_price is required'
            }), 400
        
        supabase = get_supabase_client()
        
        # Get position
        position = supabase.get_position_by_id(position_id)
        
        if not position:
            return jsonify({
                'success': False,
                'error': 'Position not found'
            }), 404
        
        # Verify ownership
        if position['user_id'] != user_id:
            return jsonify({
                'success': False,
                'error': 'Unauthorized'
            }), 403
        
        # Close position
        exit_data = {
            'exit_price': float(data['exit_price']),
            'exit_date': data.get('exit_date', datetime.utcnow().isoformat()),
            'exit_reason': data.get('exit_reason', 'manual'),
            'exit_underlying_price': data.get('exit_underlying_price'),
            'exit_notes': data.get('exit_notes')
        }
        
        updated_position = supabase.close_position(position_id, exit_data)
        
        return jsonify({
            'success': True,
            'data': updated_position,
            'message': f'Position closed for {position["ticker"]}'
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/<position_id>', methods=['DELETE'])
def delete_position(position_id):
    """Delete a position (for mistakes)"""
    try:
        user_id = request.headers.get('X-User-ID')
        
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User ID required'
            }), 401
        
        supabase = get_supabase_client()
        
        # Get position
        position = supabase.get_position_by_id(position_id)
        
        if not position:
            return jsonify({
                'success': False,
                'error': 'Position not found'
            }), 404
        
        # Verify ownership
        if position['user_id'] != user_id:
            return jsonify({
                'success': False,
                'error': 'Unauthorized'
            }), 403
        
        # Delete (via Supabase client - we need to add this method)
        # For now, just mark as deleted
        supabase.update_position(position_id, {'status': 'deleted'})
        
        return jsonify({
            'success': True,
            'message': 'Position deleted'
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
