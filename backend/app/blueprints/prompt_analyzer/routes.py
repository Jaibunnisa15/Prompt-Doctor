"""
Prompt Doctor Pro - Prompt Analyzer Routes Module (API v1)

This module defines HTTP endpoints for prompt quality analysis operations:
comprehensive analysis, scoring, intent detection, and recommendations.

All routes are prefixed with /api/v1/prompts as part of the API versioning strategy.
All endpoints require JWT authentication for secure access.

Endpoints:
    POST /api/v1/prompts/analyze       - Full comprehensive prompt analysis
    POST /api/v1/prompts/score         - Numerical quality scoring only
    POST /api/v1/prompts/intent        - Intent classification
    POST /api/v1/prompts/recommendations - Improvement recommendations

Authentication:
    All endpoints require a valid JWT access token in the Authorization header.
    Format: Bearer <access_token>

Response Format:
    All responses follow a standardized JSON envelope:
    {
        "success": true|false,
        "data": { ... } | null,
        "error": { "code": "...", "message": "..." } | null,
        "meta": { "timestamp": "...", "request_id": "..." } | null
    }

Author: Prompt Doctor Pro Team
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.blueprints.prompt_analyzer.services import (
    get_analyzer_service,
    PromptAnalyzerService,
    PromptAnalyzerError,
    ScoringError,
    AnalysisFailedError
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

# Create prompt analyzer blueprint with URL prefix /api/v1/prompts
# All routes in this file will be prefixed: /api/v1/prompts/analyze, /api/v1/prompts/score, etc.
# API versioning allows future v2 development without breaking existing clients.
prompt_analyzer_bp = Blueprint(
    'prompt_analyzer',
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


def handle_analyzer_error(
    error: PromptAnalyzerError,
    request_id: str
) -> Tuple[Dict[str, Any], int]:
    """
    Map PromptAnalyzerError exceptions to appropriate HTTP responses.
    
    Args:
        error: PromptAnalyzerError instance
        request_id: Request tracing ID
    
    Returns:
        tuple: (jsonify(response), status_code)
    """
    # Map error codes to HTTP status codes
    status_map = {
        'EMPTY_PROMPT': 400,
        'ANALYSIS_FAILED': 500,
        'SCORING_FAILED': 500,
        'INTENT_DETECTION_FAILED': 500,
        'RECOMMENDATION_FAILED': 500,
        'ANALYZER_ERROR': 400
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


def get_optional_bool(body: Dict[str, Any], key: str, default: bool = True) -> bool:
    """
    Safely extract optional boolean field from request body.
    
    Args:
        body: Parsed JSON body
        key: Field name to extract
        default: Default value if field missing
    
    Returns:
        bool: Extracted or default boolean value
    """
    if key not in body:
        return default
    
    value = body[key]
    
    if isinstance(value, bool):
        return value
    
    if isinstance(value, str):
        return value.lower() in ('true', '1', 'yes', 'on')
    
    return default


# =============================================================================
# SERVICE ACCESSOR
# =============================================================================

def get_service() -> PromptAnalyzerService:
    """
    Retrieve the singleton analyzer service instance.
    
    Returns:
        PromptAnalyzerService: Service instance
    """
    return get_analyzer_service()


# =============================================================================
# API ENDPOINTS
# =============================================================================

# -----------------------------------------------------------------------------
# POST /api/v1/prompts/analyze
# -----------------------------------------------------------------------------
@prompt_analyzer_bp.route('/analyze', methods=['POST'])
@jwt_required()
def analyze_prompt():
    """
    POST /api/v1/prompts/analyze
    
    Perform comprehensive prompt quality analysis.
    
    Combines statistical scoring (scikit-learn/numpy/pandas) with LLM-based
    semantic analysis (Groq Llama 3.1 8B) for a complete evaluation report.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to analyze",
            "use_llm": boolean (optional, default: true) - Whether to include LLM analysis
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "prompt_summary": {
                    "length": 245,
                    "word_count": 42,
                    "character_count": 245
                },
                "scores": {
                    "quality_score": 78.45,
                    "clarity_score": 82.30,
                    "specificity_score": 65.00,
                    "context_score": 71.50,
                    "structure_score": 88.00,
                    "ai_readiness_score": 85.20
                },
                "intent": {
                    "primary_intent": "creation",
                    "confidence": 0.3333,
                    "secondary_intents": [...],
                    "intent_categories": ["creation", "code"]
                },
                "recommendations": [
                    "Increase specificity: Include concrete numbers...",
                    "Excellent prompt! Minor tweaks..."
                ],
                "metadata": {
                    "analysis_type": "hybrid",
                    "statistical_engine": "scikit-learn + numpy + pandas",
                    "llm_engine": "groq-llama-3.1-8b"
                },
                "raw_llm_analysis": "..."
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-09T22:27:00+00:00",
                "request_id": "abc12345"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt, empty prompt
        401: Invalid or expired JWT token
        500: Analysis engine failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Analyze request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        use_llm = get_optional_bool(body, 'use_llm', default=True)
        
        logger.info(f"[{request_id}] Analyzing prompt: length={len(prompt)}, use_llm={use_llm}")
        
        # Execute analysis
        service = get_service()
        result = service.analyze_prompt(prompt, use_llm=use_llm)
        
        logger.info(f"[{request_id}] Analysis complete: quality_score={result['scores']['quality_score']}")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except PromptAnalyzerError as e:
        logger.error(f"[{request_id}] Analyzer error: {e.code} - {e.message}")
        return handle_analyzer_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during analysis.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/score
# -----------------------------------------------------------------------------
@prompt_analyzer_bp.route('/score', methods=['POST'])
@jwt_required()
def score_prompt():
    """
    POST /api/v1/prompts/score
    
    Compute numerical quality scores for a prompt.
    
    Pure statistical analysis using scikit-learn, numpy, and pandas.
    No LLM calls - fast and deterministic for real-time scoring.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to score"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "prompt_summary": {
                    "length": 245,
                    "word_count": 42,
                    "character_count": 245
                },
                "scores": {
                    "quality_score": 78.45,
                    "clarity_score": 82.30,
                    "specificity_score": 65.00,
                    "context_score": 71.50,
                    "structure_score": 88.00,
                    "ai_readiness_score": 85.20
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-09T22:27:00+00:00",
                "request_id": "def67890"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt, empty prompt
        401: Invalid or expired JWT token
        500: Scoring computation failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Score request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        
        logger.info(f"[{request_id}] Scoring prompt: length={len(prompt)}")
        
        # Execute scoring
        service = get_service()
        scores = service.score_prompt(prompt)
        
        result = {
            'prompt_summary': {
                'length': len(prompt),
                'word_count': len(prompt.split()),
                'character_count': len(prompt)
            },
            'scores': scores.to_dict()
        }
        
        logger.info(f"[{request_id}] Scoring complete: quality_score={scores.quality_score}")
        
        return success_response(result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except ScoringError as e:
        logger.error(f"[{request_id}] Scoring error: {e.code} - {e.message}")
        return handle_analyzer_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during scoring.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/intent
# -----------------------------------------------------------------------------
@prompt_analyzer_bp.route('/intent', methods=['POST'])
@jwt_required()
def detect_intent():
    """
    POST /api/v1/prompts/intent
    
    Detect and classify user intent from prompt text.
    
    Uses statistical keyword analysis with confidence scoring.
    Identifies primary intent, secondary intents, and intent categories.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to analyze"
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "prompt_summary": {
                    "length": 245,
                    "word_count": 42,
                    "character_count": 245
                },
                "intent": {
                    "primary_intent": "creation",
                    "confidence": 0.3333,
                    "secondary_intents": [
                        {
                            "intent": "code",
                            "confidence": 0.1667,
                            "strength": "moderate"
                        }
                    ],
                    "intent_categories": ["creation", "code"]
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-09T22:27:00+00:00",
                "request_id": "ghi11122"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt, empty prompt
        401: Invalid or expired JWT token
        500: Intent detection failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Intent detection request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        
        logger.info(f"[{request_id}] Detecting intent: length={len(prompt)}")
        
        # Execute intent detection
        service = get_service()
        intent = service.detect_intent(prompt)
        
        result = {
            'prompt_summary': {
                'length': len(prompt),
                'word_count': len(prompt.split()),
                'character_count': len(prompt)
            },
            'intent': intent.to_dict()
        }
        
        logger.info(
            f"[{request_id}] Intent detected: {intent.primary_intent} "
            f"(confidence={intent.confidence})"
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
    
    except PromptAnalyzerError as e:
        logger.error(f"[{request_id}] Intent detection error: {e.code} - {e.message}")
        return handle_analyzer_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during intent detection.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/prompts/recommendations
# -----------------------------------------------------------------------------
@prompt_analyzer_bp.route('/recommendations', methods=['POST'])
@jwt_required()
def get_recommendations():
    """
    POST /api/v1/prompts/recommendations
    
    Generate actionable improvement recommendations for a prompt.
    
    Analyzes prompt quality and produces prioritized suggestions
    for enhancing clarity, specificity, context, structure, and AI readiness.
    
    Authentication:
        Bearer <access_token>
    
    Request Body:
        {
            "prompt": "string (required) - The prompt text to evaluate",
            "scores": object (optional) - Pre-computed scores to avoid re-computation
        }
    
    Success Response (200):
        {
            "success": true,
            "data": {
                "prompt_summary": {
                    "length": 245,
                    "word_count": 42,
                    "character_count": 245
                },
                "scores": {
                    "quality_score": 78.45,
                    "clarity_score": 82.30,
                    "specificity_score": 65.00,
                    "context_score": 71.50,
                    "structure_score": 88.00,
                    "ai_readiness_score": 85.20
                },
                "recommendations": [
                    "Increase specificity: Include concrete numbers, dates, names, or examples.",
                    "Provide more context: State your background knowledge level and intended audience.",
                    "Excellent prompt! Minor tweaks to the lowest-scoring dimension could push this to near-perfect quality."
                ],
                "priority": "medium",
                "recommendation_count": 3
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-09T22:27:00+00:00",
                "request_id": "jkl33344"
            }
        }
    
    Error Responses:
        400: Missing/invalid prompt, empty prompt
        401: Invalid or expired JWT token
        500: Recommendation generation failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Recommendations request from user={user_id}")
    
    try:
        # Parse and validate request
        body = get_json_body()
        prompt = require_prompt_field(body)
        
        # Optional pre-computed scores (avoids re-computation)
        scores = None
        if 'scores' in body and isinstance(body['scores'], dict):
            # Scores provided by client - could validate structure here
            logger.info(f"[{request_id}] Using client-provided scores")
        
        logger.info(f"[{request_id}] Generating recommendations: length={len(prompt)}")
        
        # Execute recommendation generation
        service = get_service()
        recommendations = service.generate_recommendations(prompt, scores=scores)
        
        # Re-compute scores if not provided for complete response
        if scores is None:
            scores = service.score_prompt(prompt)
        
        # Determine priority based on quality score
        quality = scores.quality_score
        if quality < 50:
            priority = 'critical'
        elif quality < 75:
            priority = 'medium'
        else:
            priority = 'low'
        
        result = {
            'prompt_summary': {
                'length': len(prompt),
                'word_count': len(prompt.split()),
                'character_count': len(prompt)
            },
            'scores': scores.to_dict(),
            'recommendations': recommendations,
            'priority': priority,
            'recommendation_count': len(recommendations)
        }
        
        logger.info(
            f"[{request_id}] Recommendations generated: "
            f"count={len(recommendations)}, priority={priority}"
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
    
    except PromptAnalyzerError as e:
        logger.error(f"[{request_id}] Recommendation error: {e.code} - {e.message}")
        return handle_analyzer_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during recommendation generation.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )