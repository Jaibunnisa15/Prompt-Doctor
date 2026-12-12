"""
Groq Client Utility Module for Prompt Doctor Pro.

Provides a thread-safe, lazily initialized singleton wrapper around the Groq 
SDK client instance, ensuring connection resources are managed efficiently.
"""

import os
import logging
import threading
from typing import Optional
from groq import Groq
from flask import current_app

logger = logging.getLogger(__name__)

# Core global synchronization primitives for the thread-safe singleton pattern
_client_lock = threading.Lock()
_groq_client_instance: Optional[Groq] = None


def get_groq_client() -> Groq:
    """
    Retrieves the global singleton instance of the Groq client.
    
    Implements a double-checked locking optimization pattern to guarantee 
    thread safety while avoiding lock overhead on initialized access paths.
    
    Returns:
        Groq: An initialized and operational Groq client instance.
        
    Raises:
        RuntimeError: If GROQ_API_KEY is not defined in the Flask application context.
    """
    global _groq_client_instance

    # First check (unlocked) for rapid retrieval once initialized
    if _groq_client_instance is not None:
        return _groq_client_instance

    with _client_lock:
        # Second check (locked) to resolve initialization race conditions
        if _groq_client_instance is None:
            logger.info("Initializing global thread-safe Groq singleton client instance...")
            
            # Extract configuration parameter context out of the active Flask runtime application
            api_key = current_app.config.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
            
            if not api_key:
                logger.critical("Initialization aborted: GROQ_API_KEY is missing from application context.")
                raise RuntimeError("GROQ_API_KEY is not configured.")
            
            try:
                _groq_client_instance = Groq(api_key=api_key)
                logger.info("Groq client singleton successfully established and operational.")
            except Exception as initialization_error:
                logger.error(f"Failed to instantiate Groq SDK constructor: {str(initialization_error)}")
                raise RuntimeError(f"Failed to initialize Groq client backend driver: {str(initialization_error)}")

    return _groq_client_instance