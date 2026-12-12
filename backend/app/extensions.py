"""
Prompt Doctor Pro - Flask Extensions Module

This module initializes and manages all third-party Flask extensions
using the Application Factory pattern. Extensions are instantiated here
but bound to the Flask application in the factory function.

This decoupling allows:
1. Extensions to be imported anywhere without circular dependencies
2. Multiple app instances (e.g., testing vs production) with different configs
3. Clean separation between extension objects and app configuration

Author: Prompt Doctor Pro Team
"""

from flask_pymongo import PyMongo
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS


# =============================================================================
# EXTENSION INSTANCES
# =============================================================================
# These are created as module-level singletons but remain unbound until
# init_app() is called in the application factory.

# MongoDB ODM/Client for document-based database operations
# Provides: collection access, BSON handling, connection pooling
mongo = PyMongo()

# JWT Manager for stateless authentication
# Provides: token creation, verification, refresh, blacklisting
jwt = JWTManager()

# Bcrypt for secure password hashing
# Provides: password hashing with salt, verification, strength checking
bcrypt = Bcrypt()

# CORS for cross-origin resource sharing
# Allows frontend (React/Vue/Angular) running on different port/domain to access API
# Supports credentials for JWT cookie-based auth if needed later
cors = CORS()


# =============================================================================
# JWT BLACKLIST STORAGE (MongoDB-backed)
# =============================================================================
# Token revocation is stored in MongoDB for persistence across app restarts.
# In production, consider Redis for better performance on high-traffic systems.

def is_token_revoked(jwt_payload: dict) -> bool:
    """
    Check if a JWT token has been revoked (blacklisted).
    
    This callback is registered with JWTManager to enable token revocation
    checks on every protected endpoint request.
    
    Args:
        jwt_payload (dict): Decoded JWT payload containing 'jti' (JWT ID)
    
    Returns:
        bool: True if token is revoked, False otherwise
    """
    jti = jwt_payload.get('jti')
    
    # If no JTI present, cannot verify revocation - deny by default (security)
    if not jti:
        return True
    
    # Check MongoDB blacklist collection for this JTI
    # Collection: 'token_blacklist', Document: {'jti': str, 'revoked_at': datetime}
    blacklist_entry = mongo.db.token_blacklist.find_one({'jti': jti})
    
    return blacklist_entry is not None


def add_token_to_blacklist(jti: str, token_type: str = 'access') -> bool:
    """
    Revoke a JWT token by adding its JTI to the blacklist.
    
    Called during logout or when explicit token revocation is needed.
    
    Args:
        jti (str): Unique JWT ID to blacklist
        token_type (str): Type of token ('access' or 'refresh')
    
    Returns:
        bool: True if successfully added to blacklist, False otherwise
    """
    from datetime import datetime, timezone
    
    try:
        mongo.db.token_blacklist.insert_one({
            'jti': jti,
            'token_type': token_type,
            'revoked_at': datetime.now(timezone.utc),
            'created_at': datetime.now(timezone.utc)
        })
        return True
    except Exception:
        # Log error in production; fail secure (assume revoked)
        return False


# =============================================================================
# JWT CALLBACK REGISTRATION
# =============================================================================
# These decorators register callback functions with the JWTManager instance.
# They are executed automatically during token processing.

@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    """
    JWT callback: Check if token is in blacklist before processing request.
    
    This is the bridge between JWTManager and our MongoDB blacklist.
    
    Args:
        jwt_header (dict): JWT header portion
        jwt_payload (dict): JWT payload containing claims
    
    Returns:
        bool: True if token should be rejected (is revoked)
    """
    return is_token_revoked(jwt_payload)


@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    """
    JWT callback: Handle expired token errors with custom response.
    
    Returns standardized JSON error response instead of default HTML.
    """
    from flask import jsonify
    return jsonify({
        'success': False,
        'error': {
            'code': 'TOKEN_EXPIRED',
            'message': 'The authentication token has expired. Please log in again.'
        }
    }), 401


@jwt.invalid_token_loader
def invalid_token_callback(error):
    """
    JWT callback: Handle malformed or invalid token errors.
    """
    from flask import jsonify
    return jsonify({
        'success': False,
        'error': {
            'code': 'TOKEN_INVALID',
            'message': 'Invalid authentication token. Please provide a valid token.'
        }
    }), 401


@jwt.unauthorized_loader
def missing_token_callback(error):
    """
    JWT callback: Handle requests without authentication token.
    """
    from flask import jsonify
    return jsonify({
        'success': False,
        'error': {
            'code': 'TOKEN_MISSING',
            'message': 'Authentication required. Please provide a valid token.'
        }
    }), 401


@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_payload):
    """
    JWT callback: Handle blacklisted/revoked token access attempts.
    """
    from flask import jsonify
    return jsonify({
        'success': False,
        'error': {
            'code': 'TOKEN_REVOKED',
            'message': 'This token has been revoked. Please log in again.'
        }
    }), 401


# =============================================================================
# EXTENSION INITIALIZATION HELPER
# =============================================================================

def init_extensions(app):
    """
    Bind all extensions to the Flask application instance.
    
    This function must be called within the application factory after
    app configuration is loaded.
    
    Args:
        app (Flask): The Flask application instance
    
    Returns:
        None
    """
    # Initialize MongoDB connection
    # Uses MONGO_URI from app.config for connection pooling
    mongo.init_app(app)
    
    # Initialize JWT manager
    # Uses JWT_SECRET_KEY and JWT_ACCESS_TOKEN_EXPIRES from app.config
    jwt.init_app(app)
    
    # Initialize Bcrypt for password hashing
    # Uses BCRYPT_LOG_ROUNDS from app.config for cost factor
    bcrypt.init_app(app)
    
    # Initialize CORS with configured origins
    # Supports credentials for JWT cookie-based auth if needed later
    # Origins are loaded from CORS_ORIGINS in app.config
    # Default allows all origins in development; restrict in production
    cors.init_app(
        app,
        resources={
            r"/*": {
                "origins": app.config.get("CORS_ORIGINS", "*"),
                "supports_credentials": True,
                "allow_headers": ["Content-Type", "Authorization", "X-Requested-With"],
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
                "expose_headers": ["Content-Type", "Authorization"]
            }
        }
    )