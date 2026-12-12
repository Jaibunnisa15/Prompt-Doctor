"""
Prompt Doctor Pro - Prompt Generator Routes Module (API v1)

This module defines HTTP endpoints for prompt generation operations:
template retrieval, free-form generation, template-based generation,
and prompt persistence.

All routes are prefixed with /api/v1/prompts as part of the API versioning strategy.
All endpoints require JWT authentication for secure access.

Endpoints:
    GET  /api/v1/prompts/templates              - List all templates
    GET  /api/v1/prompts/templates/<category>   - List templates for category
    POST /api/v1/prompts/generate               - Generate prompt from category
    POST /api/v1/prompts/generate/template      - Generate from specific template
    POST /api/v1/prompts/save                   - Save generated prompt to database

Authentication:
    All endpoints require a valid JWT access token in the Authorization header.
    Format: Bearer <access_token>

Response Format:
    {
        "success": true|false,
        "data": { ... } | null,
        "error": { "code": "...", "message": "...", "details": {} } | null,
        "meta": {
            "timestamp": "2026-06-10T19:29:00+00:00",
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

from app.blueprints.prompt_generator.services import (
    get_generator_service,
    PromptGeneratorService,
    PromptGeneratorError,
    InvalidCategoryError,
    InvalidTemplateError,
    GenerationFailedError,
    SaveFailedError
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

# Create prompt generator blueprint with URL prefix /api/v1/prompts
# All routes in this file will be prefixed: /api/v1/prompts/generate, /api/v1/prompts/save, etc.
# API versioning allows future v2 development without breaking existing clients.
prompt_generator_bp = Blueprint(
    'prompt_generator',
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


def handle_generator_error(
    error: PromptGeneratorError,
    request_id: str
) -> Tuple[Dict[str, Any], int]:
    """
    Map PromptGeneratorError exceptions to appropriate HTTP responses.
    
    Args:
        error: PromptGeneratorError instance
        request_id: Request tracing ID
    
    Returns:
        tuple: (jsonify(response), status_code)
    """
    # Map error codes to HTTP status codes
    status_map = {
        'INVALID_CATEGORY': 400,
        'UNSUPPORTED_CATEGORY': 400,
        'INVALID_TEMPLATE_ID': 400,
        'TEMPLATE_NOT_FOUND': 404,
        'INVALID_REQUIREMENTS': 400,
        'REQUIREMENTS_TOO_SHORT': 400,
        'MISSING_VARIABLES': 400,
        'EMPTY_GENERATION': 500,
        'API_ERROR': 502,
        'GENERATION_EXCEPTION': 500,
        'MISSING_USER_ID': 400,
        'MISSING_PROMPT_DATA': 400,
        'SAVE_FAILED': 500,
        'GENERATOR_ERROR': 400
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


def validate_category_param(category: Optional[str] = None) -> Optional[str]:
    """
    Validate category string from URL parameter.
    
    Args:
        category: Category string from URL
    
    Returns:
        str: Validated category or None if not provided
    
    Raises:
        ValueError: If category is invalid
    """
    if category is None:
        return None
    
    category = category.strip().lower()
    
    valid_categories = [
        'coding', 'research', 'marketing', 'resume', 'ugc',
        'youtube', 'instagram', 'business', 'seo', 'ai_ml'
    ]
    
    if category not in valid_categories:
        raise ValueError(
            f"Invalid category '{category}'. "
            f"Supported categories: {', '.join(valid_categories)}."
        )
    
    return category


def require_string_field(body: Dict[str, Any], field: str, min_length: int = 1, max_length: int = 10000) -> str:
    """
    Validate and extract required string field from request body.
    
    Args:
        body: Parsed JSON body
        field: Field name to extract
        min_length: Minimum allowed length
        max_length: Maximum allowed length
    
    Returns:
        str: Validated string value
    
    Raises:
        ValueError: If field is missing, wrong type, or wrong length
    """
    if field not in body:
        raise ValueError(f"Missing required field: '{field}'.")
    
    value = body[field]
    
    if not isinstance(value, str):
        raise ValueError(f"Field '{field}' must be a string.")
    
    value = value.strip()
    
    if len(value) < min_length:
        raise ValueError(f"Field '{field}' must be at least {min_length} characters.")
    
    if len(value) > max_length:
        raise ValueError(f"Field '{field}' exceeds maximum length of {max_length} characters.")
    
    return value


def get_optional_string(body: Dict[str, Any], field: str, default: str = "") -> str:
    """
    Safely extract optional string field from request body.
    
    Args:
        body: Parsed JSON body
        field: Field name to extract
        default: Default value if field missing
    
    Returns:
        str: Extracted or default string value
    """
    if field not in body:
        return default
    
    value = body[field]
    
    if not isinstance(value, str):
        return default
    
    return value.strip()


def get_optional_dict(body: Dict[str, Any], field: str, default: Optional[Dict] = None) -> Optional[Dict]:
    """
    Safely extract optional dictionary field from request body.
    
    Args:
        body: Parsed JSON body
        field: Field name to extract
        default: Default value if field missing
    
    Returns:
        dict: Extracted or default dictionary value
    
    Raises:
        ValueError: If field exists but is not a dict
    """
    if field not in body:
        return default
    
    value = body[field]
    
    if not isinstance(value, dict):
        raise ValueError(f"Field '{field}' must be an object.")
    
    return value


def get_optional_float(body: Dict[str, Any], field: str, default: Optional[float] = None,
                       min_val: float = 0.0, max_val: float = 1.0) -> Optional[float]:
    """
    Safely extract optional float field with range validation.
    
    Args:
        body: Parsed JSON body
        field: Field name to extract
        default: Default value if field missing
        min_val: Minimum allowed value
        max_val: Maximum allowed value
    
    Returns:
        float: Validated float value or None
    
    Raises:
        ValueError: If value is outside allowed range or wrong type
    """
    if field not in body:
        return default
    
    value = body[field]
    
    if not isinstance(value, (int, float)):
        raise ValueError(f"Field '{field}' must be a number.")
    
    value = float(value)
    
    if not (min_val <= value <= max_val):
        raise ValueError(
            f"Field '{field}' must be between {min_val} and {max_val}."
        )
    
    return value


def get_optional_bool(body: Dict[str, Any], field: str, default: bool = False) -> bool:
    """
    Safely extract optional boolean field from request body.
    
    Args:
        body: Parsed JSON body
        field: Field name to extract
        default: Default value if field missing
    
    Returns:
        bool: Extracted or default boolean value
    """
    if field not in body:
        return default
    
    value = body[field]
    
    if isinstance(value, bool):
        return value
    
    if isinstance(value, str):
        return value.lower() in ('true', '1', 'yes', 'on')
    
    return default


def get_optional_list(body: Dict[str, Any], field: str, default: Optional[list] = None) -> Optional[list]:
    """
    Safely extract optional list field from request body.
    
    Args:
        body: Parsed JSON body
        field: Field name to extract
        default: Default value if field missing
    
    Returns:
        list: Extracted or default list value
    
    Raises:
        ValueError: If field exists but is not a list
    """
    if field not in body:
        return default
    
    value = body[field]
    
    if not isinstance(value, list):
        raise ValueError(f"Field '{field}' must be an array.")
    
    return value


# =============================================================================
# SERVICE ACCESSOR
# =============================================================================

def get_service() -> PromptGeneratorService:
    """
    Retrieve the singleton generator service instance.
    
    Returns:
        PromptGeneratorService: Service instance
    """
    return get_generator_service()


# =============================================================================
# API ENDPOINTS
# =============================================================================

# -----------------------------------------------------------------------------
# GET /api/v1/prompts/templates
# -----------------------------------------------------------------------------
@prompt_generator_bp.route('/templates', methods=['GET'])
@jwt_required()
def list_all_templates():
    """
    GET /api/v1/prompts/templates
    
    Retrieve all available templates across all categories.
    
    Returns the complete template catalog with metadata for each
    of the 10 supported categories and their associated templates.
    
    Authentication:
        Bearer <access_token>
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "categories": {
                    "coding": {
                        "templates": [
                            {
                                "id": "code_function",
                                "name": "Function Implementation",
                                "category": "coding",
                                "description": "Generate a complete function with tests and documentation",
                                "template_structure": "Write a {language} function that {task}...",
                                "variables": ["language", "task", "requirements", "target_audience", "constraints"],
                                "tags": ["function", "algorithm", "implementation"]
                            }
                        ],
                        "total": 3
                    },
                    "research": { ... },
                    ...
                },
                "total_categories": 10,
                "total_templates": 20
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:29:00+00:00",
                "request_id": "abc12345"
            }
        }
    
    Error Responses:
        401: Invalid or expired JWT token
        500: Template catalog retrieval failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] List all templates request from user={user_id}")
    
    try:
        service = get_service()
        result = service.get_templates()
        
        logger.info(f"[{request_id}] Returned {result['total_templates']} templates across {result['total_categories']} categories")
        
        return success_response(result, request_id=request_id)
    
    except PromptGeneratorError as e:
        logger.error(f"[{request_id}] Template list error: {e.code} - {e.message}")
        return handle_generator_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while retrieving templates.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# GET /api/v1/prompts/templates/<category>
# -----------------------------------------------------------------------------
@prompt_generator_bp.route('/templates/<category>', methods=['GET'])
@jwt_required()
def list_category_templates(category):
    """
    GET /api/v1/prompts/templates/<category>
    
    Retrieve templates for a specific category.
    
    Path Parameters:
        category: Template category (coding, research, marketing, resume, ugc,
                 youtube, instagram, business, seo, ai_ml)
    
    Authentication:
        Bearer <access_token>
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "category": "coding",
                "templates": [
                    {
                        "id": "code_function",
                        "name": "Function Implementation",
                        "description": "Generate a complete function with tests and documentation",
                        "template_structure": "Write a {language} function that {task}...",
                        "variables": ["language", "task", "requirements", "target_audience", "constraints"],
                        "tags": ["function", "algorithm", "implementation"]
                    },
                    ...
                ],
                "total": 3
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:29:00+00:00",
                "request_id": "def67890"
            }
        }
    
    Error Responses:
        400: Invalid category
        401: Invalid or expired JWT token
        500: Template retrieval failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] List category templates request: category={category}, user={user_id}")
    
    try:
        # Validate category
        validated_category = validate_category_param(category)
        
        service = get_service()
        result = service.get_templates(category=validated_category)
        
        logger.info(f"[{request_id}] Returned {result['total']} templates for category={validated_category}")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptGeneratorError as e:
        logger.error(f"[{request_id}] Template category error: {e.code} - {e.message}")
        return handle_generator_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while retrieving templates.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/generate
# -----------------------------------------------------------------------------
@prompt_generator_bp.route('/generate', methods=['POST'])
@jwt_required()
def generate_prompt():
    """
    POST /api/v1/prompts/generate
    
    Generate a prompt for a specific category with custom requirements.
    
    Uses free-form generation based on category system prompts.
    Supports all 10 categories with category-optimized temperature.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "category": "string (required) - Generation category: coding|research|marketing|resume|ugc|youtube|instagram|business|seo|ai_ml",
            "requirements": "string (required) - Description of what you need",
            "temperature": "number (optional, 0.0-1.0) - Sampling temperature override"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "generated_prompt": {
                    "prompt_text": "Write a Python function that implements...",
                    "category": "coding",
                    "template_id": null,
                    "variables_used": {},
                    "model": "llama-3.1-8b-instant",
                    "tokens_used": {
                        "prompt_tokens": 85,
                        "completion_tokens": 240,
                        "total_tokens": 325
                    },
                    "generation_time": "2026-06-10T19:29:00+00:00",
                    "tags": ["coding"]
                },
                "generation_method": "free-form",
                "category": "coding"
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:29:00+00:00",
                "request_id": "ghi11122"
            }
        }
    
    Error Responses:
        400: Missing/invalid category, requirements, or temperature
        401: Invalid or expired JWT token
        502: Groq API error
        500: Generation engine failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Generate prompt request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        category = require_string_field(body, 'category', min_length=2, max_length=50)
        requirements = require_string_field(body, 'requirements', min_length=5, max_length=5000)
        temperature = get_optional_float(body, 'temperature', default=None, min_val=0.0, max_val=1.0)
        
        logger.info(f"[{request_id}] Generating: category={category}, length={len(requirements)}")
        
        # Execute generation
        service = get_service()
        result = service.generate_prompt(
            category=category,
            requirements=requirements,
            temperature=temperature
        )
        
        logger.info(
            f"[{request_id}] Generation complete: "
            f"category={result['category']}, "
            f"method={result['generation_method']}"
        )
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptGeneratorError as e:
        logger.error(f"[{request_id}] Generation error: {e.code} - {e.message}")
        return handle_generator_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during generation.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/generate/template
# -----------------------------------------------------------------------------
@prompt_generator_bp.route('/generate/template', methods=['POST'])
@jwt_required()
def generate_from_template():
    """
    POST /api/v1/prompts/generate/template
    
    Generate a prompt using a specific template with provided variables.
    
    Template-based generation ensures structured, consistent output
    by filling predefined variable slots in the template structure.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "category": "string (required) - Template category",
            "template_id": "string (required) - Specific template identifier",
            "variables": {
                "language": "Python",
                "task": "validates email addresses",
                "requirements": "type hints, unit tests",
                "target_audience": "intermediate developers",
                "constraints": "must handle international domains"
            },
            "requirements": "string (optional) - Additional requirements",
            "temperature": "number (optional, 0.0-1.0) - Sampling temperature"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "generated_prompt": {
                    "prompt_text": "Write a Python function that validates email addresses...",
                    "category": "coding",
                    "template_id": "code_function",
                    "variables_used": {
                        "language": "Python",
                        "task": "validates email addresses",
                        "requirements": "type hints, unit tests",
                        "target_audience": "intermediate developers",
                        "constraints": "must handle international domains"
                    },
                    "model": "llama-3.1-8b-instant",
                    "tokens_used": { ... },
                    "generation_time": "2026-06-10T19:29:00+00:00",
                    "tags": ["function", "algorithm", "implementation"]
                },
                "generation_method": "template",
                "category": "coding"
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:29:00+00:00",
                "request_id": "jkl33344"
            }
        }
    
    Error Responses:
        400: Missing/invalid fields, missing template variables
        401: Invalid or expired JWT token
        404: Template not found
        502: Groq API error
        500: Generation engine failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Generate from template request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        category = require_string_field(body, 'category', min_length=2, max_length=50)
        template_id = require_string_field(body, 'template_id', min_length=1, max_length=100)
        variables = get_optional_dict(body, 'variables', default={})
        requirements = get_optional_string(body, 'requirements')
        temperature = get_optional_float(body, 'temperature', default=None, min_val=0.0, max_val=1.0)
        
        # Validate variables is not empty for template generation
        if not variables:
            raise ValueError("Field 'variables' is required for template-based generation.")
        
        logger.info(
            f"[{request_id}] Template generation: "
            f"category={category}, template={template_id}, "
            f"vars={list(variables.keys())}"
        )
        
        # Execute template-based generation
        service = get_service()
        result = service.generate_from_template(
            category=category,
            template_id=template_id,
            variables=variables,
            requirements=requirements or None,
            temperature=temperature
        )
        
        logger.info(f"[{request_id}] Template generation complete: template={template_id}")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptGeneratorError as e:
        logger.error(f"[{request_id}] Template generation error: {e.code} - {e.message}")
        return handle_generator_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during template generation.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/save
# -----------------------------------------------------------------------------
@prompt_generator_bp.route('/save', methods=['POST'])
@jwt_required()
def save_generated_prompt():
    """
    POST /api/v1/prompts/save
    
    Save a generated prompt to the database for later retrieval.
    
    Persists the generated prompt with user association, custom title,
    tags, and visibility settings.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "generated_prompt": {
                "prompt_text": "string (required) - The generated prompt content",
                "category": "string (required) - Prompt category",
                "template_id": "string (optional) - Source template ID",
                "variables_used": {},
                "generation_method": "string",
                "model": "string",
                "tags": []
            },
            "title": "string (optional) - Custom title for saved prompt",
            "tags": ["array (optional) - Custom tags"],
            "is_public": "boolean (optional, default: false) - Public visibility"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "save_result": {
                    "saved": true,
                    "prompt_id": "507f1f77bcf86cd799439011",
                    "message": "Prompt saved successfully."
                },
                "prompt_summary": {
                    "title": "Email Validator Function",
                    "category": "coding",
                    "created_at": "2026-06-10T19:29:00+00:00"
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-10T19:29:00+00:00",
                "request_id": "mno55566"
            }
        }
    
    Error Responses:
        400: Missing/invalid fields
        401: Invalid or expired JWT token
        500: Database save failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Save prompt request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        generated_prompt = get_optional_dict(body, 'generated_prompt')
        
        if not generated_prompt:
            raise ValueError("Field 'generated_prompt' is required.")
        
        # Validate required sub-fields
        if 'prompt_text' not in generated_prompt or not generated_prompt['prompt_text']:
            raise ValueError("Field 'generated_prompt.prompt_text' is required.")
        
        if 'category' not in generated_prompt or not generated_prompt['category']:
            raise ValueError("Field 'generated_prompt.category' is required.")
        
        title = get_optional_string(body, 'title')
        tags = get_optional_list(body, 'tags', default=[])
        is_public = get_optional_bool(body, 'is_public', default=False)
        
        logger.info(
            f"[{request_id}] Saving prompt: "
            f"category={generated_prompt.get('category')}, "
            f"title={title or 'auto'}, public={is_public}"
        )
        
        # Execute save
        service = get_service()
        result = service.save_generated_prompt(
            user_id=user_id,
            generated_prompt=generated_prompt,
            title=title or None,
            tags=tags,
            is_public=is_public
        )
        
        logger.info(f"[{request_id}] Save complete: prompt_id={result['save_result']['prompt_id']}")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptGeneratorError as e:
        logger.error(f"[{request_id}] Save error: {e.code} - {e.message}")
        return handle_generator_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while saving the prompt.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )