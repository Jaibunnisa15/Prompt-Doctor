"""
Error Handlers Module for Prompt Doctor Pro.

This module implements centralized HTTP error handling and unhandled exception 
interception for the application factory. It standardizes outbound JSON error schema 
payloads across all core modules and ensures production safety by suppressing raw 
stack traces while maintaining full diagnostic logging.
"""

import logging
import traceback
from flask import Flask, jsonify

# Setup logger for production observability
logger = logging.getLogger(__name__)


def register_error_handlers(app: Flask) -> None:
    """
    Registers global error and exception handling routines with the Flask application.
    
    Transforms standard HTTP exceptions and unexpected runtime failures into clean, 
    uniform JSON response payloads for contract-consistent client consumption.
    
    Args:
        app: The active Flask application factory instance.
    """

    @app.errorhandler(400)
    def bad_request(error: Exception):
        """Handle 400 Bad Request errors."""
        message = getattr(error, 'description', 'The request could not be understood or was missing required parameters.')
        return jsonify({
            'success': False,
            'error': {
                'code': 'BAD_REQUEST',
                'message': str(message)
            }
        }), 400

    @app.errorhandler(401)
    def unauthorized(error: Exception):
        """Handle 401 Unauthorized errors."""
        message = getattr(error, 'description', 'Authentication is required to access this resource.')
        return jsonify({
            'success': False,
            'error': {
                'code': 'UNAUTHORIZED',
                'message': str(message)
            }
        }), 401

    @app.errorhandler(403)
    def forbidden(error: Exception):
        """Handle 403 Forbidden errors."""
        message = getattr(error, 'description', 'You do not have permission to access this resource.')
        return jsonify({
            'success': False,
            'error': {
                'code': 'FORBIDDEN',
                'message': str(message)
            }
        }), 403

    @app.errorhandler(404)
    def not_found(error: Exception):
        """Handle 404 Not Found errors."""
        message = getattr(error, 'description', 'The requested resource could not be found.')
        return jsonify({
            'success': False,
            'error': {
                'code': 'NOT_FOUND',
                'message': str(message)
            }
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error: Exception):
        """Handle 405 Method Not Allowed errors."""
        message = getattr(error, 'description', 'The HTTP method is not allowed for this endpoint.')
        return jsonify({
            'success': False,
            'error': {
                'code': 'METHOD_NOT_ALLOWED',
                'message': str(message)
            }
        }), 405

    @app.errorhandler(409)
    def conflict(error: Exception):
        """Handle 409 Conflict state processing anomalies."""
        message = getattr(error, 'description', 'A state conflict occurred with the current tracking resource target.')
        return jsonify({
            'success': False,
            'error': {
                'code': 'CONFLICT',
                'message': str(message)
            }
        }), 409

    @app.errorhandler(422)
    def unprocessable_entity(error: Exception):
        """Handle 422 Unprocessable Entity request payloads (e.g., input validation failures)."""
        # Checks if fields or dicts are injected via Webargs/Marshmallow processing components
        data = getattr(error, 'data', None)
        if data and 'messages' in data:
            message = data['messages']
        else:
            message = getattr(error, 'description', 'The request payload contains semantic errors.')
            
        return jsonify({
            'success': False,
            'error': {
                'code': 'UNPROCESSABLE_ENTITY',
                'message': message
            }
        }), 422

    @app.errorhandler(429)
    def too_many_requests(error: Exception):
        """Handle 429 Rate Limit exceeded exceptions."""
        message = getattr(error, 'description', 'Rate limit exceeded. Too many requests submitted within this timeframe.')
        return jsonify({
            'success': False,
            'error': {
                'code': 'TOO_MANY_REQUESTS',
                'message': str(message)
            }
        }), 429

    @app.errorhandler(500)
    def internal_server_error(error: Exception):
        """Handle explicit 500 Internal Server Error blocks."""
        logger.error(f"Explicit 500 Internal Server Error encountered: {str(error)}\n{traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': {
                'code': 'INTERNAL_SERVER_ERROR',
                'message': 'An unexpected operational failure occurred on the server. Please try again later.'
            }
        }), 500

    @app.errorhandler(Exception)
    def handle_unhandled_exception(error: Exception):
        """
        Catch-all fallback router tracking unhandled runtime exceptions.
        
        Secures the cloud parameter layer by hiding infrastructure call-stacks 
        from user interfaces while logging granular diagnostic details internally.
        """
        # Prevent double-logging if an internal server error was already cast
        logger.critical(f"Unhandled Exception intercepted: {str(error)}\n{traceback.format_exc()}")
        
        return jsonify({
            'success': False,
            'error': {
                'code': 'INTERNAL_SERVER_ERROR',
                'message': 'An unexpected system pipeline anomaly occurred. Please contact platform administration.'
            }
        }), 500