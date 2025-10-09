"""
Authentication middleware for verifying Supabase JWT tokens
"""

from functools import wraps
from flask import request, jsonify
import jwt
import os
from typing import Optional, Dict, Any

def get_jwt_secret() -> str:
    """Get JWT secret from environment"""
    secret = os.getenv('SUPABASE_JWT_SECRET')
    if not secret:
        raise ValueError('SUPABASE_JWT_SECRET not set in environment')
    return secret


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify Supabase JWT token and return payload
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded token payload if valid, None otherwise
    """
    try:
        secret = get_jwt_secret()
        # Supabase uses HS256 algorithm
        payload = jwt.decode(
            token,
            secret,
            algorithms=['HS256'],
            audience='authenticated'
        )
        return payload
    except jwt.ExpiredSignatureError:
        print('Token expired')
        return None
    except jwt.InvalidTokenError as e:
        print(f'Invalid token: {e}')
        return None
    except Exception as e:
        print(f'Error verifying token: {e}')
        return None


def require_auth(f):
    """
    Decorator to require authentication for a route
    Extracts user_id from JWT and adds it to request context
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        
        if not auth_header:
            return jsonify({
                'success': False,
                'error': 'No authorization header'
            }), 401
        
        # Extract token (format: "Bearer <token>")
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({
                'success': False,
                'error': 'Invalid authorization header format'
            }), 401
        
        token = parts[1]
        
        # Verify token
        payload = verify_token(token)
        if not payload:
            return jsonify({
                'success': False,
                'error': 'Invalid or expired token'
            }), 401
        
        # Extract user_id from payload (Supabase uses 'sub' claim)
        user_id = payload.get('sub')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'Invalid token payload'
            }), 401
        
        # Add user_id to request context
        request.user_id = user_id
        request.user_email = payload.get('email')
        
        return f(*args, **kwargs)
    
    return decorated_function


def optional_auth(f):
    """
    Decorator that allows but doesn't require authentication
    If token is present and valid, adds user_id to request context
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        
        if auth_header:
            # Extract token
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == 'bearer':
                token = parts[1]
                
                # Verify token
                payload = verify_token(token)
                if payload:
                    # Add user_id to request context
                    request.user_id = payload.get('sub')
                    request.user_email = payload.get('email')
        
        return f(*args, **kwargs)
    
    return decorated_function
