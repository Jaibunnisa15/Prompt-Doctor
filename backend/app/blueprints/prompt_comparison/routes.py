"""
Routes Module for Prompt Comparison.

Exposes REST API endpoints and maps incoming route traffic to corresponding
domain logic processing modules under JWT access verification parameters.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import logging

from app.blueprints.prompt_comparison.services import (
    PromptComparisonService, 
    ComparisonServiceError, 
    ComparisonNotFoundError, 
    InvalidPayloadError
)

logger = logging.getLogger(__name__)

# Instantiated Blueprint configuration using explicit context defaults
prompt_comparison_bp = Blueprint(
    "prompt_comparison_bp",
    __name__,
    url_prefix="/api/v1/prompt-comparison"
)

# ==============================================================================
# BLUEPRINT ENDPOINT DEF_SETS
# ==============================================================================

@prompt_comparison_bp.route("/compare", methods=["POST"])
@jwt_required()
def compare():
    """
    Evaluates, ranks, and persists an array of comparative prompt patterns.
    ---
    Secured: JWT Token Verification Required
    """
    user_id = get_jwt_identity()
    payload = request.get_json() or {}
    prompts = payload.get("prompts")

    if not prompts or not isinstance(prompts, list):
        return jsonify({
            "success": False,
            "error": {"code": "BAD_REQUEST", "message": "Missing array property 'prompts' within request body context parameters."}
        }), 400

    try:
        record = PromptComparisonService.compare_prompts(str(user_id), prompts)
        return jsonify({
            "success": True,
            "data": record.to_response_dict()
        }), 201
    except InvalidPayloadError as error_msg:
        return jsonify({
            "success": False,
            "error": {"code": "INVALID_PAYLOAD", "message": str(error_msg)}
        }), 400
    except ComparisonServiceError as backend_err:
        return jsonify({
            "success": False,
            "error": {"code": "SERVICE_FAILURE", "message": str(backend_err)}
        }), 500


@prompt_comparison_bp.route("/rank", methods=["POST"])
@jwt_required()
def rank():
    """Runs a transient evaluation pass on input arrays without database persistence."""
    payload = request.get_json() or {}
    prompts = payload.get("prompts")

    if not prompts or not isinstance(prompts, list):
        return jsonify({
            "success": False,
            "error": {"code": "BAD_REQUEST", "message": "Missing array property 'prompts' within request body context parameters."}
        }), 400

    try:
        rank_data = PromptComparisonService.rank_prompts(prompts)
        return jsonify({
            "success": True,
            "data": rank_data
        }), 200
    except InvalidPayloadError as error_msg:
        return jsonify({
            "success": False,
            "error": {"code": "INVALID_PAYLOAD", "message": str(error_msg)}
        }), 400
    except Exception as general_err:
        logger.error(f"Transient evaluation routing path encounter failure: {str(general_err)}")
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected server pipeline error occurred."}
        }), 500


@prompt_comparison_bp.route("/analyze-batch", methods=["POST"])
@jwt_required()
def analyze_batch():
    """Runs high-volume evaluation runs across multiple multi-prompt target arrays simultaneously."""
    user_id = get_jwt_identity()
    payload = request.get_json() or {}
    batches = payload.get("batches")

    if not batches or not isinstance(batches, list):
        return jsonify({
            "success": False,
            "error": {"code": "BAD_REQUEST", "message": "Missing matrix parameter collection mapping arrays under property 'batches'."}
        }), 400

    try:
        batch_response_payload = PromptComparisonService.analyze_batch(str(user_id), batches)
        return jsonify({
            "success": True,
            "data": {
                "batch_results": batch_response_payload
            }
        }), 200
    except InvalidPayloadError as validation_err:
        return jsonify({
            "success": False,
            "error": {"code": "INVALID_PAYLOAD", "message": str(validation_err)}
        }), 400
    except Exception as runtime_err:
        logger.error(f"Batch routing execution context error: {str(runtime_err)}")
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "Internal batch processing context error occurred."}
        }), 500


@prompt_comparison_bp.route("/history", methods=["GET"])
@jwt_required()
def history():
    """Paginates processing audit trace records linked directly to the authenticated identity profile."""
    user_id = get_jwt_identity()
    
    try:
        limit = int(request.args.get("limit", 20))
        skip = int(request.args.get("skip", 0))
    except ValueError:
        return jsonify({
            "success": False,
            "error": {"code": "BAD_REQUEST", "message": "Pagination parameter inputs 'limit' and 'skip' must represent integers."}
        }), 400

    try:
        history_records = PromptComparisonService.get_history(str(user_id), limit=limit, skip=skip)
        return jsonify({
            "success": True,
            "data": [rec.to_response_dict() for rec in history_records]
        }), 200
    except InvalidPayloadError as invalid_id_err:
        return jsonify({
            "success": False,
            "error": {"code": "INVALID_USER_ID", "message": str(invalid_id_err)}
        }), 400
    except Exception as fetch_err:
        logger.error(f"Error querying user processing history: {str(fetch_err)}")
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "Failed to retrieve user query evaluation history metrics data."}
        }), 500


@prompt_comparison_bp.route("/history/<comparison_id>", methods=["GET"])
@jwt_required()
def get_comparison_detail(comparison_id: str):
    """Fetches full analytical score metrics for a specific historical calculation reference key."""
    try:
        record = PromptComparisonService.get_comparison(comparison_id)
        return jsonify({
            "success": True,
            "data": record.to_response_dict()
        }), 200
    except ComparisonNotFoundError as lookup_missing:
        return jsonify({
            "success": False,
            "error": {"code": "NOT_FOUND", "message": str(lookup_missing)}
        }), 404
    except InvalidPayloadError as parse_err:
        return jsonify({
            "success": False,
            "error": {"code": "INVALID_ID", "message": str(parse_err)}
        }), 400
    except Exception as routing_err:
        logger.error(f"History structural reference identification pipeline query failure: {str(routing_err)}")
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected systemic operation failure occurred on the server."}
        }), 500