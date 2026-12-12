"""
WSGI Entry Point for Prompt Doctor Pro.

This module acts as the production gateway interface for the Flask application.
It exposes the application instance under standard variable names expected by
modern WSGI HTTP servers like Gunicorn, uWSGI, and cloud platforms such as Render,
Railway, and Heroku.
"""

import os
from app import create_app

# Fetch configuration environment context or default to production safety guidelines
env_config = os.getenv("FLASK_ENV", "production")

# Instantiate the application utilizing the factory pattern
application = create_app(env_config)

# Expose 'app' alias as fallback to guarantee cross-compatibility across all
# automated platform hosting engines (Render, Railway, Heroku, Gunicorn, uWSGI)
app = application

if __name__ == "__main__":
    # Fallback to standard execution thread if invoked directly
    application.run()