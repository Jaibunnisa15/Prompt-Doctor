"""
Development Run Script for Prompt Doctor Pro.

This module acts as the local development execution entry point. It loads environment 
variables, initializes the Flask application factory with development-friendly defaults, 
and runs the built-in development server with logging enabled.
"""

import os
import logging
from app import create_app

# Setup local console logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
)
logger = logging.getLogger(__name__)

# Read execution configuration environment context
env_config = os.getenv("FLASK_ENV", "development")

# Initialize the Flask application instance via factory pattern
app = create_app(env_config)

if __name__ == "__main__":
    # Resolve server host, port, and debug switches from environment variables with defaults
    host = os.getenv("HOST", "0.0.0.0")
    
    try:
        port = int(os.getenv("PORT", 5000))
    except ValueError:
        logger.warning("Invalid PORT environment variable fallback triggered. Defaulting to 5000.")
        port = 5000

    # Map DEBUG environment variable safely, defaulting to True for run.py development workflows
    debug_env = os.getenv("DEBUG")
    if debug_env is not None:
        debug = debug_env.lower() in ("true", "1", "yes")
    else:
        debug = True

    logger.info(f"Starting local development server in environment: '{env_config}'")
    logger.info(f"Binding address: http://{host}:{port} (Debug={debug})")
    
    # Fire up the built-in Flask multi-threaded development server engine
    app.run(
        host=host,
        port=port,
        debug=debug,
        threaded=True
    )