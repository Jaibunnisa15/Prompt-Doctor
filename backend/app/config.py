"""
Prompt Doctor Pro - Application Configuration Module

This module defines configuration classes for different environments
(development, testing, production) using environment variables.
It follows the 12-Factor App methodology for configuration management.

Author: Prompt Doctor Pro Team
"""

import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables from backend/.env or root
env_path = Path(__file__).resolve().parents[1] / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()


class Config:
    """
    Base configuration class shared across all environments.
    
    All sensitive values are loaded from environment variables.
    Non-sensitive defaults are provided for development convenience.
    """
    
    # =========================================================================
    # FLASK CORE SETTINGS
    # =========================================================================
    
    # Secret key for session management, CSRF protection, etc.
    # CRITICAL: Must be a strong random string in production
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Enable/disable debug mode (NEVER True in production)
    DEBUG = False
    
    # Enable/disable testing mode
    TESTING = False
    
    # =========================================================================
    # MONGODB CONFIGURATION
    # =========================================================================
    
    # MongoDB connection URI
    # Format: mongodb://[username:password@]host[:port][/database][?options]
    # Example production: mongodb+srv://user:pass@cluster.mongodb.net/prompt_doctor_pro?retryWrites=true&w=majority
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/prompt_doctor_pro')
    
    # MongoDB database name (extracted from URI or specified explicitly)
    MONGO_DB_NAME = os.environ.get('MONGO_DB_NAME', 'prompt_doctor_pro')
    
    # =========================================================================
    # JWT AUTHENTICATION CONFIGURATION
    # =========================================================================
    
    # JWT Secret Key for token signing/verification
    # MUST be different from SECRET_KEY and cryptographically strong
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'jwt-dev-secret-key-change-in-production')
    
    # Token expiration time (default: 24 hours)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        hours=int(os.environ.get('JWT_ACCESS_TOKEN_EXPIRES_HOURS', 24))
    )
    
    # Refresh token expiration time (default: 30 days)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.environ.get('JWT_REFRESH_TOKEN_EXPIRES_DAYS', 30))
    )
    
    # Token location (default: headers)
    JWT_TOKEN_LOCATION = ['headers']
    
    # Header name for JWT tokens
    JWT_HEADER_NAME = 'Authorization'
    
    # Header type (Bearer token)
    JWT_HEADER_TYPE = 'Bearer'
    
    # Enable blacklisting/revocation of tokens
    JWT_BLACKLIST_ENABLED = True
    
    # Token blacklist storage (using MongoDB set)
    JWT_BLACKLIST_TOKEN_CHECKS = ['access', 'refresh']
    
    # =========================================================================
    # BCRYPT CONFIGURATION
    # =========================================================================
    
    # Bcrypt log rounds (cost factor) - higher = more secure but slower
    # Recommended: 12+ for production, 4 for testing
    BCRYPT_LOG_ROUNDS = int(os.environ.get('BCRYPT_LOG_ROUNDS', 12))
    
    # =========================================================================
    # GROQ API CONFIGURATION
    # =========================================================================
    
    # Groq API Key for LLM access
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')
    
    # Default model for prompt engineering tasks
    GROQ_DEFAULT_MODEL = os.environ.get(
        'GROQ_DEFAULT_MODEL',
        'qwen/qwen3.8-27b'
    )
    
    # Maximum tokens for API responses
    GROQ_MAX_TOKENS = int(os.environ.get('GROQ_MAX_TOKENS', 4096))
    
    # Temperature for generation (0.0 - 1.0)
    GROQ_TEMPERATURE = float(os.environ.get('GROQ_TEMPERATURE', 0.7))
    
    # API request timeout in seconds
    GROQ_REQUEST_TIMEOUT = int(os.environ.get('GROQ_REQUEST_TIMEOUT', 30))
    
    # =========================================================================
    # APPLICATION-SPECIFIC SETTINGS
    # =========================================================================
    
    # Maximum allowed resume file size (5MB default)
    MAX_RESUME_SIZE = int(os.environ.get('MAX_RESUME_SIZE', 5 * 1024 * 1024))
    
    # Allowed resume file extensions
    ALLOWED_RESUME_EXTENSIONS = {'pdf', 'docx', 'txt'}
    
    # Rate limiting: max requests per minute per IP
    RATE_LIMIT_PER_MINUTE = int(os.environ.get('RATE_LIMIT_PER_MINUTE', 60))
    
    # CORS allowed origins (comma-separated)
    CORS_ORIGINS = os.environ.get(
        'CORS_ORIGINS', 
        'http://localhost:3000,http://localhost:5173'
    ).split(',')


class DevelopmentConfig(Config):
    """
    Development environment configuration.
    
    Optimized for local development with debug mode enabled
    and relaxed security settings.
    """
    
    DEBUG = True
    
    # Lower bcrypt rounds for faster development iteration
    BCRYPT_LOG_ROUNDS = 4
    
    # Extended token expiry for convenient testing
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=48)


class TestingConfig(Config):
    """
    Testing environment configuration.
    
    Optimized for unit and integration tests with
    in-memory database and fast bcrypt hashing.
    """
    
    TESTING = True
    DEBUG = True
    
    # Use test database
    MONGO_DB_NAME = 'prompt_doctor_pro_test'
    
    # Fastest bcrypt for test performance
    BCRYPT_LOG_ROUNDS = 4
    
    # Short token expiry for testing refresh flows
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(minutes=10)
    
    # Disable CSRF for testing
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    """
    Production environment configuration.
    
    STRICT security settings. All sensitive values MUST be
    provided via environment variables. No defaults allowed.
    """
    
    # Security: Explicitly disable debug
    DEBUG = False
    TESTING = False
    
    # Security: Enforce strong bcrypt rounds
    BCRYPT_LOG_ROUNDS = 13
    
    # Security: Shorter token expiry for production
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        hours=int(os.environ.get('JWT_ACCESS_TOKEN_EXPIRES_HOURS', 12))
    )
    
    # Production-specific validation
    def __init__(self):
        """Validate that all required production secrets are configured."""
        super().__init__()
        
        required_vars = [
            'SECRET_KEY',
            'JWT_SECRET_KEY',
            'MONGO_URI',
            'GROQ_API_KEY'
        ]
        
        missing = [var for var in required_vars if not os.environ.get(var)]
        
        if missing:
            raise RuntimeError(
                f"Missing required production environment variables: {', '.join(missing)}. "
                f"All secrets must be explicitly set in production."
            )


# Configuration mapping for environment-based selection
config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config(env_name=None):
    """
    Retrieve configuration class based on environment name.
    
    Args:
        env_name (str): Environment name ('development', 'testing', 'production')
                       Defaults to FLASK_ENV environment variable or 'development'
    
    Returns:
        Config: Configuration class instance
    
    Raises:
        KeyError: If invalid environment name is provided
    """
    env = env_name or os.environ.get('FLASK_ENV', 'development')
    return config_by_name.get(env, DevelopmentConfig)()