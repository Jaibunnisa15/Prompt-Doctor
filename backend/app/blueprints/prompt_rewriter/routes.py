"""
Prompt Doctor Pro - Prompt Rewriter Routes Module (API v1)

This module defines HTTP endpoints for prompt rewriting and optimization:
mode-based rewriting, general improvement, tone conversion, expansion,
and condensation.

All routes are prefixed with /api/v1/prompts as part of the API versioning strategy.
All endpoints require JWT authentication for secure access.

Endpoints:
    POST /api/v1/prompts/rewrite       - Rewrite prompt with mode selection
    POST /api/v1/prompts/improve      - General quality improvement
    POST /api/v1/prompts/convert-tone - Convert prompt tone/style
    POST /api/v1/prompts/expand        - Expand prompt with detail
    POST /api/v1/prompts/condense     - Condense prompt to essentials

Authentication:
    All endpoints require a valid JWT access token in the Authorization header.
    Format: Bearer <access_token>

Response Format:
    {
        "success": true|false,
        "data": { ... } | null,
        "error": { "code": "...", "message": "...", "details": {} } | null,
        "meta": {
            "timestamp": "2026-06-10T19:16:00+00:00",
            "request_id": "abc12345"
        }
    }

Author: Prompt Doctor Pro Team
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.blueprints.prompt_rewriter.services import (
    get_rewriter_service,
    PromptRewriterService,
    PromptRewriterError,
    InvalidModeError,
    InvalidToneError,
    RewriteFailedError
)

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)


# =============================================================================
# BLUEPRINT DEFINITION (API v1)
# =============================================================================

# Create prompt rewriter blueprint with URL prefix /api/v1/prompts
# All routes in this file will be prefixed: /api/v1/prompts/rewrite, /api/v1/prompts/improve, etc.
# API versioning allows future v2 development without breaking existing clients.
prompt_rewriter_bp = Blueprint(
    'prompt_rewriter',
    __name__,
    url_prefix='/api/v1/prompts'
)


# =============================================================================
# RESPONSE HELPERS
# =============================================================================

def generate_request_id() -> str:
    """Generate unique request ID for tracing and debugging."""
    return str(uuid.uuid4())[:8]


def success_response(
    data: Dict[str, Any],
    status_code: int = 200,
    request_id: Optional[str] = None
) -> Tuple[Dict[str, Any], int]:
    """
    Wrap successful responses in standardized JSON envelope.
    
    Args:
        data: Response payload dictionary
        status_code: HTTP status code (default 200)
        request_id: Unique request identifier for tracing
    
    Returns:
        tuple: (jsonify(response), status_code)
    """
    response = {
        'success': True,
        'data': data,
        'error': None,
        'meta': {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'request_id': request_id or generate_request_id()
        }
    }
    return jsonify(response), status_code


def error_response(
    code: str,
    message: str,
    status_code: int = 400,
    details: Optional[Dict[str, Any]] = None,
    request_id: Optional[str] = None
) -> Tuple[Dict[str, Any], int]:
    """
    Wrap error responses in standardized JSON envelope.
    
    Args:
        code: Machine-readable error code
        message: Human-readable error description
        status_code: HTTP status code
        details: Optional additional error context
        request_id: Unique request identifier for tracing
    
    Returns:
        tuple: (jsonify(response), status_code)
    """
    response = {
        'success': False,
        'data': None,
        'error': {
            'code': code,
            'message': message,
            'details': details or {}
        },
        'meta': {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'request_id': request_id or generate_request_id()
        }
    }
    return jsonify(response), status_code


def handle_rewriter_error(
    error: PromptRewriterError,
    request_id: str
) -> Tuple[Dict[str, Any], int]:
    """
    Map PromptRewriterError exceptions to appropriate HTTP responses.
    
    Args:
        error: PromptRewriterError instance
        request_id: Request tracing ID
    
    Returns:
        tuple: (jsonify(response), status_code)
    """
    # Map error codes to HTTP status codes
    status_map = {
        'INVALID_PROMPT': 400,
        'PROMPT_TOO_SHORT': 400,
        'PROMPT_TOO_LONG': 400,
        'PROMPT_TOO_SHORT_TO_CONDENSE': 400,
        'INVALID_MODE': 400,
        'INVALID_TONE': 400,
        'EMPTY_REWRITE': 500,
        'API_ERROR': 502,
        'REWRITE_EXCEPTION': 500,
        'REWRITER_ERROR': 400
    }
    
    status_code = status_map.get(error.code, 400)
    
    return error_response(
        code=error.code,
        message=error.message,
        status_code=status_code,
        details=error.details,
        request_id=request_id
    )


# =============================================================================
# REQUEST VALIDATION
# =============================================================================

def get_json_body() -> Dict[str, Any]:
    """
    Safely parse JSON request body with error handling.
    
    Returns:
        dict: Parsed JSON body
    
    Raises:
        ValueError: If body is missing or invalid JSON
    """
    body = request.get_json(silent=True)
    
    if body is None:
        raise ValueError("Request body must be valid JSON.")
    
    return body


def require_prompt_field(body: Dict[str, Any]) -> str:
    """
    Validate and extract prompt field from request body.
    
    Args:
        body: Parsed JSON body
    
    Returns:
        str: Validated prompt text
    
    Raises:
        ValueError: If prompt is missing, empty, or invalid type
    """
    if 'prompt' not in body:
        raise ValueError("Missing required field: 'prompt'.")
    
    prompt = body['prompt']
    
    if not isinstance(prompt, str):
        raise ValueError("Field 'prompt' must be a string.")
    
    prompt = prompt.strip()
    
    if not prompt:
        raise ValueError("Field 'prompt' cannot be empty.")
    
    if len(prompt) > 10000:
        raise ValueError("Field 'prompt' exceeds maximum length of 10,000 characters.")
    
    return prompt


def validate_mode_field(body: Dict[str, Any]) -> str:
    """
    Validate and extract mode field from request body.
    
    Args:
        body: Parsed JSON body
    
    Returns:
        str: Validated mode string
    
    Raises:
        ValueError: If mode is missing, invalid, or not supported
    """
    if 'mode' not in body:
        raise ValueError("Missing required field: 'mode'.")
    
    mode = body['mode']
    
    if not isinstance(mode, str):
        raise ValueError("Field 'mode' must be a string.")
    
    mode = mode.strip().lower()
    
    valid_modes = ['general', 'professional', 'expert', 'technical', 'creative', 'academic']
    
    if mode not in valid_modes:
        raise ValueError(
            f"Invalid mode '{mode}'. Supported modes: {', '.join(valid_modes)}."
        )
    
    return mode


def validate_target_tone_field(body: Dict[str, Any]) -> str:
    """
    Validate and extract target_tone field from request body.
    
    Args:
        body: Parsed JSON body
    
    Returns:
        str: Validated target tone string
    
    Raises:
        ValueError: If target_tone is missing, invalid, or not supported
    """
    if 'target_tone' not in body:
        raise ValueError("Missing required field: 'target_tone'.")
    
    target_tone = body['target_tone']
    
    if not isinstance(target_tone, str):
        raise ValueError("Field 'target_tone' must be a string.")
    
    target_tone = target_tone.strip().lower()
    
    valid_tones = [
        'professional', 'casual', 'formal', 'technical',
        'persuasive', 'empathetic', 'assertive', 'neutral'
    ]
    
    if target_tone not in valid_tones:
        raise ValueError(
            f"Invalid target_tone '{target_tone}'. "
            f"Supported tones: {', '.join(valid_tones)}."
        )
    
    return target_tone


def get_optional_float(body: Dict[str, Any], key: str, default: float, 
                       min_val: float = 0.0, max_val: float = 1.0) -> float:
    """
    Safely extract optional float field with range validation.
    
    Args:
        body: Parsed JSON body
        key: Field name to extract
        default: Default value if field missing
        min_val: Minimum allowed value
        max_val: Maximum allowed value
    
    Returns:
        float: Validated float value
    
    Raises:
        ValueError: If value is outside allowed range or wrong type
    """
    if key not in body:
        return default
    
    value = body[key]
    
    if not isinstance(value, (int, float)):
        raise ValueError(f"Field '{key}' must be a number.")
    
    value = float(value)
    
    if not (min_val <= value <= max_val):
        raise ValueError(
            f"Field '{key}' must be between {min_val} and {max_val}."
        )
    
    return value


def get_optional_string(body: Dict[str, Any], key: str, default: str = "") -> str:
    """
    Safely extract optional string field from request body.
    
    Args:
        body: Parsed JSON body
        key: Field name to extract
        default: Default value if field missing
    
    Returns:
        str: Extracted or default string value
    """
    if key not in body:
        return default
    
    value = body[key]
    
    if not isinstance(value, str):
        return default
    
    return value.strip()


# =============================================================================
# SERVICE ACCESSOR
# =============================================================================

def get_service() -> PromptRewriterService:
    """
    Retrieve the singleton rewriter service instance.
    
    Returns:
        PromptRewriterService: Service instance
    """
    return get_rewriter_service()


# =============================================================================
# API ENDPOINTS
# =============================================================================

# -----------------------------------------------------------------------------
# POST /api/v1/prompts/rewrite
# -----------------------------------------------------------------------------
@prompt_rewriter_bp.route('/rewrite', methods=['POST'])
@jwt_required()
def rewrite_prompt():
    """
    POST /api/v1/prompts/rewrite
    
    Rewrite a prompt using a specific optimization mode.
    
    Supports 6 rewriting modes tailored to different use cases:
    general, professional, expert, technical, creative, academic.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to rewrite",
            "mode": "string (required) - Rewriting mode: general|professional|expert|technical|creative|academic",
            "temperature": "number (optional, 0.0-1.0) - Sampling temperature override"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "original_prompt": "Write about AI",
                "rewritten_prompt": "Act as a technology journalist...",
                "mode": "technical",
                "model": "llama-3.1-8b-instant",
                "tokens_used": {
                    "prompt_tokens": 45,
                    "completion_tokens": 120,
                    "total_tokens": 165
                },
                "improvements": [
                    "Added role assignment for better AI alignment",
                    "Added explicit output format specification"
                ],
                "length_change": {
                    "original": 12,
                    "rewritten": 245,
                    "difference": 233,
                    "percent_change": 1941.67
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:16:00+00:00",
                "request_id": "abc12345"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt, mode, or temperature
        401: Invalid or expired JWT token
        502: Groq API error
        500: Rewrite engine failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Rewrite request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        mode = validate_mode_field(body)
        temperature = get_optional_float(body, 'temperature', default=None, 
                                          min_val=0.0, max_val=1.0)
        
        logger.info(f"[{request_id}] Rewriting: mode={mode}, length={len(prompt)}")
        
        # Execute rewrite
        service = get_service()
        result = service.rewrite_prompt(prompt, mode=mode, temperature=temperature)
        
        logger.info(f"[{request_id}] Rewrite complete: mode={result['mode']}")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptRewriterError as e:
        logger.error(f"[{request_id}] Rewriter error: {e.code} - {e.message}")
        return handle_rewriter_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during rewriting.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/improve
# -----------------------------------------------------------------------------
@prompt_rewriter_bp.route('/improve', methods=['POST'])
@jwt_required()
def improve_prompt():
    """
    POST /api/v1/prompts/improve
    
    General quality improvement without mode selection.
    
    Automatically applies best practices for clarity, specificity,
    context, and structure using default optimization settings.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to improve"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "original_prompt": "Write about AI",
                "rewritten_prompt": "Write a comprehensive 500-word article...",
                "mode": "improvement",
                "model": "llama-3.1-8b-instant",
                "tokens_used": { ... },
                "improvements": [
                    "Added numerical specificity and quantifiable details",
                    "Improved structural organization with lists or sections"
                ],
                "length_change": { ... }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:16:00+00:00",
                "request_id": "def67890"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt
        401: Invalid or expired JWT token
        502: Groq API error
        500: Improvement engine failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Improve request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        
        logger.info(f"[{request_id}] Improving prompt: length={len(prompt)}")
        
        # Execute improvement
        service = get_service()
        result = service.improve_prompt(prompt)
        
        logger.info(f"[{request_id}] Improvement complete")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptRewriterError as e:
        logger.error(f"[{request_id}] Improvement error: {e.code} - {e.message}")
        return handle_rewriter_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during improvement.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/convert-tone
# -----------------------------------------------------------------------------
@prompt_rewriter_bp.route('/convert-tone', methods=['POST'])
@jwt_required()
def convert_tone():
    """
    POST /api/v1/prompts/convert-tone
    
    Convert prompt tone while preserving core intent.
    
    Supports 8 target tones: professional, casual, formal, technical,
    persuasive, empathetic, assertive, neutral.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to convert",
            "target_tone": "string (required) - Target tone: professional|casual|formal|technical|persuasive|empathetic|assertive|neutral",
            "original_tone": "string (optional) - Description of current tone"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "original_prompt": "Hey can you help me code this?",
                "converted_prompt": "Please assist in implementing the following algorithm...",
                "original_tone": "unknown",
                "target_tone": "professional",
                "model": "llama-3.1-8b-instant",
                "length_change": {
                    "original": 28,
                    "converted": 62,
                    "difference": 34
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:16:00+00:00",
                "request_id": "ghi11122"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt or target_tone
        401: Invalid or expired JWT token
        502: Groq API error
        500: Tone conversion failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Convert-tone request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        target_tone = validate_target_tone_field(body)
        original_tone = get_optional_string(body, 'original_tone', default='unknown')
        
        logger.info(f"[{request_id}] Converting tone: {original_tone} -> {target_tone}")
        
        # Execute tone conversion
        service = get_service()
        result = service.convert_tone(
            prompt=prompt,
            target_tone=target_tone,
            original_tone=original_tone
        )
        
        logger.info(f"[{request_id}] Tone conversion complete: {target_tone}")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptRewriterError as e:
        logger.error(f"[{request_id}] Tone conversion error: {e.code} - {e.message}")
        return handle_rewriter_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during tone conversion.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/expand
# -----------------------------------------------------------------------------
@prompt_rewriter_bp.route('/expand', methods=['POST'])
@jwt_required()
def expand_prompt():
    """
    POST /api/v1/prompts/expand
    
    Expand prompt with additional detail and depth.
    
    Adds context, examples, constraints, and specifications while
    preserving original intent. Target expansion factor: 1.5x by default.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to expand",
            "expansion_factor": "number (optional, >=1.0) - Target length multiplier"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "original_prompt": "Explain Python",
                "rewritten_prompt": "Provide a comprehensive explanation of the Python programming language...",
                "mode": "expansion",
                "model": "llama-3.1-8b-instant",
                "tokens_used": { ... },
                "improvements": [
                    "Expanded context and background information",
                    "Added numerical specificity and quantifiable details"
                ],
                "length_change": {
                    "original": 14,
                    "rewritten": 420,
                    "difference": 406,
                    "percent_change": 2900.0
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:16:00+00:00",
                "request_id": "jkl33344"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt or expansion_factor
        401: Invalid or expired JWT token
        502: Groq API error
        500: Expansion engine failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Expand request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        
        # Validate optional expansion factor
        expansion_factor = 1.5  # Default
        if 'expansion_factor' in body:
            factor = body['expansion_factor']
            if not isinstance(factor, (int, float)):
                raise ValueError("Field 'expansion_factor' must be a number.")
            factor = float(factor)
            if factor < 1.0:
                raise ValueError("Field 'expansion_factor' must be >= 1.0.")
            if factor > 5.0:
                raise ValueError("Field 'expansion_factor' must be <= 5.0.")
            expansion_factor = factor
        
        logger.info(f"[{request_id}] Expanding: factor={expansion_factor}, length={len(prompt)}")
        
        # Execute expansion
        service = get_service()
        result = service.expand_prompt(prompt, expansion_factor=expansion_factor)
        
        logger.info(f"[{request_id}] Expansion complete")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptRewriterError as e:
        logger.error(f"[{request_id}] Expansion error: {e.code} - {e.message}")
        return handle_rewriter_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during expansion.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/condense
# -----------------------------------------------------------------------------
@prompt_rewriter_bp.route('/condense', methods=['POST'])
@jwt_required()
def condense_prompt():
    """
    POST /api/v1/prompts/condense
    
    Condense prompt to essential elements only.
    
    Removes redundancy while preserving all functional requirements
    and core intent. Target: at least 30% shorter.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to condense"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "original_prompt": "I would like you to please write a very detailed and comprehensive essay about the history of artificial intelligence...",
                "rewritten_prompt": "Write a comprehensive essay on AI history...",
                "mode": "condensation",
                "model": "llama-3.1-8b-instant",
                "tokens_used": { ... },
                "improvements": [
                    "Enhanced clarity and precision"
                ],
                "length_change": {
                    "original": 450,
                    "rewritten": 180,
                    "difference": -270,
                    "percent_change": -60.0
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:16:00+00:00",
                "request_id": "mno55566"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt, prompt too short to condense
        401: Invalid or expired JWT token
        502: Groq API error
        500: Condensation engine failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Condense request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        
        logger.info(f"[{request_id}] Condensing prompt: length={len(prompt)}")
        
        # Execute condensation
        service = get_service()
        result = service.condense_prompt(prompt)
        
        logger.info(f"[{request_id}] Condensation complete")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptRewriterError as e:
        logger.error(f"[{request_id}] Condensation error: {e.code} - {e.message}")
        return handle_rewriter_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during condensation.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )