"""
Prompt Doctor Pro - Authentication Services Module

This module contains the core business logic for user authentication,
including registration, login, password management, and token operations.

It follows the Service Layer pattern, keeping HTTP/route concerns
separate from business logic. All functions are pure and testable,
accepting only the data and dependencies they need.

Author: Prompt Doctor Pro Team
"""

from datetime import datetime, timezone
from typing import Optional, Tuple, Dict, Any

from flask import current_app
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, get_jwt
from bson import ObjectId

from app.extensions import mongo, bcrypt
from app.models.user import User


# =============================================================================
# CUSTOM EXCEPTIONS
# =============================================================================

class AuthServiceError(Exception):
    """Base exception for authentication service errors."""
    def __init__(self, message: str, code: str = 'AUTH_ERROR'):
        self.message = message
        self.code = code
        super().__init__(self.message)


class ValidationError(AuthServiceError):
    """Raised when input validation fails."""
    pass


class DuplicateUserError(AuthServiceError):
    """Raised when attempting to register an existing email."""
    pass


class InvalidCredentialsError(AuthServiceError):
    """Raised when login credentials are incorrect."""
    pass


class TokenError(AuthServiceError):
    """Raised when token operations fail."""
    pass


# =============================================================================
# REGISTRATION SERVICE
# =============================================================================

def register_user(
    email: str,
    password: str,
    full_name: str,
    role: str = 'user',
    username: Optional[str] = None
) -> Dict[str, Any]:
    """
    Register a new user with validated credentials.
    
    Args:
        email: User's email address (login identifier)
        password: Plain text password (will be hashed)
        full_name: User's display name
        role: User role ('user' or 'admin')
    
    Returns:
        dict: Public user profile and tokens on success
    
    Raises:
        ValidationError: If email or password validation fails
        DuplicateUserError: If email already exists
    """
    # Validate email format
    if not User.validate_email(email):
        raise ValidationError("Invalid email format.", code='INVALID_EMAIL')
    
    # Validate password strength
    is_valid, message = User.validate_password_strength(password)
    if not is_valid:
        raise ValidationError(message, code='WEAK_PASSWORD')
    
    # Normalize email
    email = email.lower().strip()
    
    # Check for existing user
    try:
        User._normalize_email(email)
    except Exception:
        raise AuthServiceError("Invalid email format.")
        raise DuplicateUserError(
            "An account with this email already exists.",
            code='EMAIL_EXISTS'
        )
    
    # Create and persist user (handles hashing and validation)
    try:
        created = User.create_user(email=email, username=username or email.split('@')[0], password=password, full_name=full_name, role=role)
    except Exception as e:
        raise DuplicateUserError("An account with this email or username already exists.", code='EMAIL_EXISTS')

    # Generate tokens
    user_id = str(created._id)
    access_token = create_access_token(identity=user_id)
    refresh_token = create_refresh_token(identity=user_id)
    
    return {
        'success': True,
        'user': created.to_dict(),
        'tokens': {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer'
        }
    }


# =============================================================================
# LOGIN SERVICE
# =============================================================================

def authenticate_user(email: str, password: str) -> Dict[str, Any]:
    """
    Authenticate user credentials and issue JWT tokens.
    
    Args:
        email: User's email address
        password: Plain text password to verify
    
    Returns:
        dict: Public user profile and tokens on success
    
    Raises:
        ValidationError: If email format is invalid
        InvalidCredentialsError: If credentials are incorrect or account inactive
    """
    if not User.validate_email(email):
        raise ValidationError("Invalid email format.", code='INVALID_EMAIL')
    
    email = email.lower().strip()
    
    # Retrieve user by email using the User model API
    try:
        user = User.get_by_email(email)
    except Exception:
        # Generic error to prevent email enumeration attacks
        raise InvalidCredentialsError(
            "Invalid email or password.",
            code='INVALID_CREDENTIALS'
        )
    
    # Verify account is active
    if not user.is_active:
        raise InvalidCredentialsError(
            "Account is deactivated. Please contact support.",
            code='ACCOUNT_INACTIVE'
        )
    
    # Verify password using bcrypt
    if not bcrypt.check_password_hash(user.password_hash, password):
        raise InvalidCredentialsError(
            "Invalid email or password.",
            code='INVALID_CREDENTIALS'
        )
    
    # Update last login timestamp
    user.record_login()
    user.save()
    
    # Generate tokens with user identity
    user_id = str(user._id)
    access_token = create_access_token(identity=user_id)
    refresh_token = create_refresh_token(identity=user_id)
    
    return {
        'success': True,
        'user': user.to_dict(),
        'tokens': {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer'
        }
    }


# =============================================================================
# TOKEN REFRESH SERVICE
# =============================================================================

def refresh_access_token() -> Dict[str, str]:
    """
    Generate new access token from valid refresh token.
    
    Must be called from a @jwt_required(refresh=True) protected endpoint.
    
    Returns:
        dict: New access token
    
    Raises:
        TokenError: If refresh token is invalid or revoked
    """
    # Get user identity from refresh token (set by JWT decorator)
    user_id = get_jwt_identity()
    
    # Verify user still exists and is active
    try:
        user = User.get_by_id(user_id)
    except Exception:
        raise TokenError("User not found.", code='USER_NOT_FOUND')

    if not user.is_active:
        raise TokenError("Account is deactivated.", code='ACCOUNT_INACTIVE')
    
    # Create new access token
    new_access_token = create_access_token(identity=user_id)
    
    return {
        'success': True,
        'access_token': new_access_token,
        'token_type': 'Bearer'
    }


# =============================================================================
# LOGOUT / TOKEN REVOCATION SERVICE
# =============================================================================

def revoke_current_token() -> bool:
    """
    Revoke the currently active JWT token (logout).
    
    Adds token JTI to MongoDB blacklist for persistent revocation.
    
    Returns:
        bool: True if successfully revoked
    
    Raises:
        TokenError: If token information cannot be retrieved
    """
    from app.extensions import add_token_to_blacklist
    
    jwt_payload = get_jwt()
    jti = jwt_payload.get('jti')
    token_type = jwt_payload.get('type', 'access')
    
    if not jti:
        raise TokenError("Invalid token format.", code='INVALID_TOKEN')
    
    success = add_token_to_blacklist(jti, token_type)
    
    if not success:
        raise TokenError("Failed to revoke token.", code='REVOKE_FAILED')
    
    return True


def revoke_all_user_tokens(user_id: str) -> bool:
    """
    Revoke all tokens for a specific user (force logout everywhere).
    
    Useful for password changes, security breaches, or admin actions.
    
    Args:
        user_id: MongoDB user ID string
    
    Returns:
        bool: True if operation completed
    """
    # In a production system with Redis, you would store user_id -> jti mappings
    # For MongoDB-only, we can use a user-specific revocation timestamp
    # Tokens issued before this timestamp are considered invalid
    
    collection = mongo.db.users
    
    result = collection.update_one(
        {'_id': ObjectId(user_id)},
        {'$set': {'token_revoked_at': datetime.now(timezone.utc)}}
    )
    
    return result.modified_count > 0


# =============================================================================
# PASSWORD MANAGEMENT SERVICES
# =============================================================================

def change_password(
    user_id: str,
    current_password: str,
    new_password: str
) -> Dict[str, Any]:
    """
    Change user password with current password verification.
    
    Args:
        user_id: MongoDB user ID string
        current_password: Current plain text password
        new_password: New plain text password
    
    Returns:
        dict: Success confirmation and new tokens
    
    Raises:
        InvalidCredentialsError: If current password is incorrect
        ValidationError: If new password fails strength requirements
    """
    # Validate new password strength
    is_valid, message = User.validate_password_strength(new_password)
    if not is_valid:
        raise ValidationError(message, code='WEAK_PASSWORD')
    
    try:
        user = User.get_by_id(user_id)
    except Exception:
        raise InvalidCredentialsError("User not found.", code='USER_NOT_FOUND')
    
    # Verify current password
    if not bcrypt.check_password_hash(user.password_hash, current_password):
        raise InvalidCredentialsError(
            "Current password is incorrect.",
            code='INVALID_CURRENT_PASSWORD'
        )
    
    # Use User model helper to update password
    user.update_password(new_password)
    
    # Revoke all existing tokens for security (force re-login)
    revoke_all_user_tokens(user_id)
    
    # Generate fresh tokens
    access_token = create_access_token(identity=user_id)
    refresh_token = create_refresh_token(identity=user_id)
    
    return {
        'success': True,
        'message': "Password changed successfully. Please use new tokens.",
        'tokens': {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer'
        }
    }


# =============================================================================
# PROFILE MANAGEMENT SERVICES
# =============================================================================

def get_user_profile(user_id: str) -> Dict[str, Any]:
    """
    Retrieve public profile for authenticated user.
    
    Args:
        user_id: MongoDB user ID string
    
    Returns:
        dict: Public user profile
    
    Raises:
        AuthServiceError: If user not found
    """
    try:
        user = User.get_by_id(user_id)
    except Exception:
        raise AuthServiceError("User not found.", code='USER_NOT_FOUND')

    return {
        'success': True,
        'user': user.to_dict()
    }


def update_user_profile(
    user_id: str,
    updates: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Update user profile fields.
    
    Args:
        user_id: MongoDB user ID string
        updates: Dictionary of fields to update (full_name, profile, etc.)
    
    Returns:
        dict: Updated public profile
    
    Raises:
        AuthServiceError: If user not found or update fails
    """
    try:
        user = User.get_by_id(user_id)
    except Exception:
        raise AuthServiceError("User not found.", code='USER_NOT_FOUND')

    # Allowed fields for update (whitelist to prevent mass assignment)
    allowed_fields = {'full_name', 'profile'}

    # Filter updates to only allowed fields
    safe_updates = {k: v for k, v in updates.items() if k in allowed_fields}

    if 'full_name' in safe_updates:
        user.full_name = safe_updates['full_name'].strip()

    if 'profile' in safe_updates:
        user.profile = safe_updates['profile']
    else:
        user.updated_at = datetime.now(timezone.utc)

    user.save()

    return {
        'success': True,
        'user': user.to_dict()
    }