"""
Prompt Doctor Pro - Flask Application Factory

This module implements the Application Factory pattern for creating
Flask application instances. It initializes all extensions, registers
blueprints, and configures the application for different environments.

Author: Prompt Doctor Pro Team
"""

import logging
from flask import Flask, jsonify
from app.config import get_config
from app.extensions import init_extensions, mongo, jwt, bcrypt, cors
# Centralized error handling import
from app.error_handlers import register_error_handlers

# Setup baseline logging trace formatting
logger = logging.getLogger(__name__)


# =============================================================================
# REQUEST/RESPONSE HOOKS
# =============================================================================

def register_hooks(app: Flask):
    """
    Register before/after request hooks for the application.
    
    Args:
        app: Flask application instance
    """
    
    @app.before_request
    def before_request():
        """Hook executed before each request."""
        pass
    
    @app.after_request
    def after_request(response):
        """
        Hook executed after each request.
        Adds production-grade security headers to all outbound responses.
        """
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        return response


# =============================================================================
# BLUEPRINT REGISTRATION
# =============================================================================

def register_blueprints(app: Flask):
    """
    Register all 11 core Prompt Doctor Pro blueprints with the application.
    
    Removes local url_prefix arguments to defer entirely to the internal 
    url_prefix values already configured on the imported Blueprint objects,
    preventing duplicate route structures (e.g., /api/auth/api/auth/login).
    
    Args:
        app: Flask application instance
    """
    # Import blueprints inline to prevent circular dependencies
    from app.blueprints.auth.routes import auth_bp
    from app.blueprints.chat.routes import chat_bp
    from app.blueprints.analysis.routes import analysis_bp
    from app.blueprints.prompt_analyzer.routes import prompt_analyzer_bp
    from app.blueprints.prompt_rewriter.routes import prompt_rewriter_bp
    from app.blueprints.prompt_generator.routes import prompt_generator_bp
    from app.blueprints.prompt_comparison.routes import prompt_comparison_bp
    from app.blueprints.resume_builder.routes import resume_builder_bp
    from app.blueprints.resume_analyzer.routes import resume_analyzer_bp
    from app.blueprints.interview_prep.routes import interview_prep_bp
    from app.blueprints.analytics.routes import analytics_bp
    from app.blueprints.admin.routes import admin_bp

    # Register blueprints using their own internally defined url_prefix configurations
    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(prompt_analyzer_bp)
    app.register_blueprint(prompt_rewriter_bp)
    app.register_blueprint(prompt_generator_bp)
    app.register_blueprint(prompt_comparison_bp)
    app.register_blueprint(resume_builder_bp)
    app.register_blueprint(resume_analyzer_bp)
    app.register_blueprint(interview_prep_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(admin_bp)


# =============================================================================
# APPLICATION FACTORY
# =============================================================================

def create_app(config_name: str = None) -> Flask:
    """
    Flask Application Factory.
    
    Creates and configures a Flask application instance with all
    extensions, blueprints, error handlers, and hooks.
    """
    app = Flask(__name__)
    
    # =========================================================================
    # LOAD CONFIGURATION
    # =========================================================================
    config = get_config(config_name)
    app.config.from_object(config)
    
    # =========================================================================
    # STARTUP CONFIGURATION VALIDATION
    # =========================================================================
    # Evaluate ecosystem health settings immediately upon worker load-up
    critical_keys = ["GROQ_API_KEY", "JWT_SECRET_KEY", "MONGO_DB_NAME"]
    for key in critical_keys:
        if not app.config.get(key):
            app.logger.warning(
                f"PRODUCTION WARNING: Config parameter '{key}' is empty or undefined. "
                f"Dependent application features may fail at runtime."
            )
            
    # =========================================================================
    # INITIALIZE EXTENSIONS
    # =========================================================================
    init_extensions(app)
    
    # =========================================================================
    # REGISTER BLUEPRINTS, HANDLERS, AND HOOKS
    # =========================================================================
    register_blueprints(app)
    register_error_handlers(app)  # Delegated out safely to app/error_handlers.py
    register_hooks(app)
    
    # =========================================================================
    # ROOT & DIAGNOSTIC ENDPOINTS
    # =========================================================================
    
    @app.route('/health', methods=['GET'])
    def health():
        """
        Dedicated upstream load-balancer orchestrator standard endpoint.
        """
        return jsonify({
            "success": True,
            "status": "healthy",
            "service": "Prompt Doctor Pro",
            "version": "1.0.0"
        }), 200

    @app.route('/')
    def index():
        """Root API metadata splash landing information."""
        return jsonify({
            'success': True,
            'data': {
                'name': 'Prompt Doctor Pro API',
                'version': '1.0.0',
                'status': 'operational',
                'documentation': '/api/docs'
            }
        }), 200
    
    @app.route('/api/health')
    def api_health():
        """Deep platform structural dependency parsing health check."""
        try:
            # Safely request a command ping out through the PyMongo connection driver
            if hasattr(mongo, 'cx') and mongo.cx:
                mongo.cx.admin.command('ping')
                db_status = 'connected'
            else:
                db_status = 'uninitialized'
        except Exception as e:
            app.logger.error(f"Health check dependency connection trace failure: {str(e)}")
            db_status = 'disconnected'
        
        return jsonify({
            'success': True,
            'data': {
                'status': 'healthy',
                'database': db_status,
                'timestamp': __import__('datetime').datetime.now(
                    __import__('datetime').timezone.utc
                ).isoformat()
            }
        }), 200
    
    # =========================================================================
    # SHELL CONTEXT (Development Convenience)
    # =========================================================================
    
    @app.shell_context_processor
    def shell_context():
        """Auto-populates common application components directly into the local `flask shell` runtime."""
        return {
            'app': app,
            'mongo': mongo,
            'jwt': jwt,
            'bcrypt': bcrypt,
            'User': __import__('app.models.user', fromlist=['User']).User
        }
    
    return app