"""
Prompt Doctor Pro - Authentication Routes Module (API v1)

This module defines HTTP endpoints for user authentication operations:
registration, login, logout, token refresh, password change, and profile management.

All routes are prefixed with /api/v1/auth as part of the API versioning strategy.
This allows future v2 development without breaking existing clients.

It follows the Blueprint pattern for modular Flask routing and delegates
all business logic to the auth services layer. This file handles only:
- HTTP request parsing and validation
- Service layer invocation
- JSON response formatting
- Error handling and HTTP status code mapping

Author: Prompt Doctor Pro Team
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.blueprints.auth.services import (
    register_user,
    authenticate_user,
    refresh_access_token,
    revoke_current_token,
    change_password,
    get_user_profile,
    update_user_profile,
    AuthServiceError,
    ValidationError,
    DuplicateUserError,
    InvalidCredentialsError,
    TokenError
)


# =============================================================================
# BLUEPRINT DEFINITION (API v1)
# =============================================================================

# Create auth blueprint with URL prefix /api/v1/auth
# All routes in this file will be prefixed: /api/v1/auth/register, /api/v1/auth/login, etc.
# API versioning allows future v2 development without breaking existing clients.
auth_bp = Blueprint(
    'auth',
    __name__,
    url_prefix='/api/v1/auth'
)


# =============================================================================
# ERROR HANDLING HELPERS
# =============================================================================

def handle_service_error(error: AuthServiceError):
    """
    Map AuthServiceError exceptions to appropriate HTTP responses.
    
    Provides consistent error JSON structure across all auth endpoints.
    
    Args:
        error: AuthServiceError instance
    
    Returns:
        tuple: (jsonify(response), status_code)
    """
    # Map error codes to HTTP status codes
    status_map = {
        'INVALID_EMAIL': 400,
        'WEAK_PASSWORD': 400,
        'EMAIL_EXISTS': 409,          # Conflict
        'INVALID_CREDENTIALS': 401,   # Unauthorized
        'ACCOUNT_INACTIVE': 403,      # Forbidden
        'INVALID_TOKEN': 401,
        'TOKEN_EXPIRED': 401,
        'TOKEN_REVOKED': 401,
        'REVOKE_FAILED': 500,
        'USER_NOT_FOUND': 404,
        'INVALID_CURRENT_PASSWORD': 400,
        'AUTH_ERROR': 400
    }
    
    status_code = status_map.get(error.code, 400)
    
    response = {
        'success': False,
        'error': {
            'code': error.code,
            'message': error.message
        }
    }
    
    return jsonify(response), status_code


def success_response(data: dict, status_code: int = 200):
    """
    Wrap successful responses in consistent JSON structure.
    
    Args:
        data: Response payload dictionary
        status_code: HTTP status code (default 200)
    
    Returns:
        tuple: (jsonify(response), status_code)
    """
    response = {
        'success': True,
        'data': data
    }
    return jsonify(response), status_code


# =============================================================================
# REQUEST VALIDATION HELPERS
# =============================================================================

def get_json_body():
    """
    Safely parse JSON request body with error handling.
    
    Returns:
        dict: Parsed JSON body
    
    Raises:
        Returns 400 response if body is missing or invalid JSON
    """
    body = request.get_json(silent=True)
    
    if body is None:
        raise ValueError("Request body must be valid JSON.")
    
    return body


def require_fields(body: dict, required: list):
    """
    Validate that all required fields are present in request body.
    
    Args:
        body: Parsed JSON body
        required: List of required field names
    
    Raises:
        ValueError: If any required field is missing
    """
    missing = [field for field in required if field not in body or body[field] is None]
    
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")


# =============================================================================
# AUTHENTICATION ENDPOINTS
# =============================================================================

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    POST /api/v1/auth/register
    
    Register a new user account.
    
    Request Body:
        {
            "email": "user@example.com",
            "password": "SecurePass123!",
            "full_name": "John Doe",
            "role": "user"  // optional, defaults to "user"
        }
    
    Success Response (201):
        {
            "success": true,
            "data": {
                "user": { ...public profile... },
                "tokens": {
                    "access_token": "...",
                    "refresh_token": "...",
                    "token_type": "Bearer"
                }
            }
        }
    
    Error Responses:
        400: Invalid email format or weak password
        409: Email already exists
    """
    try:
        body = get_json_body()
        require_fields(body, ['email', 'password', 'full_name'])
        
        result = register_user(
            email=body['email'],
            password=body['password'],
            full_name=body['full_name'],
            role=body.get('role', 'user'),
            username=body.get('username')
        )
        
        return success_response(result, status_code=201)
    
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': str(e)}
        }), 400
    
    except (ValidationError, DuplicateUserError) as e:
        return handle_service_error(e)


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    POST /api/v1/auth/login
    
    Authenticate user and issue JWT tokens.
    
    Request Body:
        {
            "email": "user@example.com",
            "password": "SecurePass123!"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "user": { ...public profile... },
                "tokens": {
                    "access_token": "...",
                    "refresh_token": "...",
                    "token_type": "Bearer"
                }
            }
        }
    
    Error Responses:
        401: Invalid credentials or inactive account
    """
    try:
        body = get_json_body()
        require_fields(body, ['email', 'password'])
        
        result = authenticate_user(
            email=body['email'],
            password=body['password']
        )
        
        return success_response(result)
    
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': str(e)}
        }), 400
    
    except (ValidationError, InvalidCredentialsError) as e:
        return handle_service_error(e)


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh_token():
    """
    POST /api/v1/auth/refresh
    
    Refresh access token using valid refresh token.
    
    Headers:
        Authorization: Bearer <refresh_token>
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "access_token": "...",
                "token_type": "Bearer"
            }
        }
    
    Error Responses:
        401: Invalid or expired refresh token
    """
    try:
        result = refresh_access_token()
        return success_response(result)
    
    except TokenError as e:
        return handle_service_error(e)


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    POST /api/v1/auth/logout
    
    Revoke current JWT token (logout).
    
    Headers:
        Authorization: Bearer <access_token>
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "message": "Successfully logged out."
            }
        }
    """
    try:
        revoke_current_token()
        return success_response({'message': 'Successfully logged out.'})
    
    except TokenError as e:
        return handle_service_error(e)


# =============================================================================
# PASSWORD MANAGEMENT ENDPOINTS
# =============================================================================

@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password_route():
    """
    POST /api/v1/auth/change-password
    
    Change user password with current password verification.
    
    Headers:
        Authorization: Bearer <access_token>
    
    Request Body:
        {
            "current_password": "OldPass123!",
            "new_password": "NewPass456!"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "message": "Password changed successfully. Please use new tokens.",
                "tokens": {
                    "access_token": "...",
                    "refresh_token": "...",
                    "token_type": "Bearer"
                }
            }
        }
    
    Error Responses:
        400: Weak new password or incorrect current password
    """
    try:
        body = get_json_body()
        require_fields(body, ['current_password', 'new_password'])
        
        user_id = get_jwt_identity()
        
        result = change_password(
            user_id=user_id,
            current_password=body['current_password'],
            new_password=body['new_password']
        )
        
        return success_response(result)
    
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': str(e)}
        }), 400
    
    except (ValidationError, InvalidCredentialsError, AuthServiceError) as e:
        return handle_service_error(e)


# =============================================================================
# PROFILE MANAGEMENT ENDPOINTS
# =============================================================================

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """
    GET /api/v1/auth/profile
    
    Retrieve authenticated user's profile.
    
    Headers:
        Authorization: Bearer <access_token>
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "user": { ...public profile... }
            }
        }
    """
    try:
        user_id = get_jwt_identity()
        result = get_user_profile(user_id)
        return success_response(result)
    
    except AuthServiceError as e:
        return handle_service_error(e)


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """
    PUT /api/v1/auth/profile
    
    Update authenticated user's profile.
    
    Headers:
        Authorization: Bearer <access_token>
    
    Request Body:
        {
            "full_name": "Updated Name",
            "profile": {
                "bio": "Software engineer...",
                "location": "San Francisco"
            }
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "user": { ...updated public profile... }
            }
        }
    
    Error Responses:
        400: Invalid update fields
    """
    try:
        body = get_json_body()
        
        if not body:
            raise ValueError("No update fields provided.")
        
        user_id = get_jwt_identity()
        
        result = update_user_profile(user_id, body)
        return success_response(result)
    
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': str(e)}
        }), 400
    
    except AuthServiceError as e:
        return handle_service_error(e)


# =============================================================================
# HEALTH CHECK ENDPOINT (Unprotected)
# =============================================================================

@auth_bp.route('/health', methods=['GET'])
def health_check():
    """
    GET /api/v1/auth/health
    
    Simple health check for auth service availability.
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "status": "healthy",
                "service": "auth",
                "version": "v1"
            }
        }
    """
    return success_response({
        'status': 'healthy',
        'service': 'auth',
        'version': 'v1'
    })