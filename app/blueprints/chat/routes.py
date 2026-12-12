"""
Routes Module for the Chat Blueprint.

Exposes protected REST API endpoints for starting conversations, continuing chat
sessions, managing chat history via MongoDB, and a public health check indicator.
"""

import logging
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.blueprints.chat.services import (
    ChatService,
    InvalidConversationError,
    ConversationNotFoundError,
)

logger = logging.getLogger(__name__)

# Instantiated Blueprint configuration using explicit context guidelines
chat_bp = Blueprint(
    "chat",
    __name__,
    url_prefix="/api/v1/chat"
)

# ==============================================================================
# PUBLIC ENDPOINTS
# ==============================================================================

@chat_bp.route("/health", methods=["GET"])
def health() -> tuple:
    """
    Public health check endpoint for the chat module.
    """
    return jsonify({
        "success": True,
        "module": "chat"
    }), 200


# ==============================================================================
# PROTECTED ENDPOINTS
# ==============================================================================

@chat_bp.route("/message", methods=["POST"])
@jwt_required()
def message() -> tuple:
    """
    Starts a new conversation thread with a single user message.
    """
    user_id = get_jwt_identity()
    payload = request.get_json() or {}
    user_text = payload.get("message")

    if not user_text or not isinstance(user_text, str) or not user_text.strip():
        return jsonify({
            "success": False,
            "error": {"code": "BAD_REQUEST", "message": "Missing or invalid required string parameter: 'message'."}
        }), 400

    try:
        result = ChatService.create_new_message(str(user_id), user_text.strip())
        return jsonify({
            "success": True,
            "data": result
        }), 201
    except Exception as e:
        logger.error(f"Error in chat/message endpoint: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected pipeline error occurred handling your message."}
        }), 500


@chat_bp.route("/conversation", methods=["POST"])
@jwt_required()
def conversation() -> tuple:
    """
    Continues an existing conversation context using a conversation_id.
    """
    user_id = get_jwt_identity()
    payload = request.get_json() or {}
    conversation_id = payload.get("conversation_id")
    user_text = payload.get("message")

    if not conversation_id or not isinstance(conversation_id, str):
        return jsonify({
            "success": False,
            "error": {"code": "BAD_REQUEST", "message": "Missing or invalid required string parameter: 'conversation_id'."}
        }), 400

    if not user_text or not isinstance(user_text, str) or not user_text.strip():
        return jsonify({
            "success": False,
            "error": {"code": "BAD_REQUEST", "message": "Missing or invalid required string parameter: 'message'."}
        }), 400

    try:
        result = ChatService.continue_conversation(str(user_id), conversation_id, user_text.strip())
        return jsonify({
            "success": True,
            "data": result
        }), 200
    except InvalidConversationError as val_err:
        return jsonify({
            "success": False,
            "error": {"code": "INVALID_PAYLOAD", "message": str(val_err)}
        }), 400
    except ConversationNotFoundError as lookup_err:
        return jsonify({
            "success": False,
            "error": {"code": "NOT_FOUND", "message": str(lookup_err)}
        }), 404
    except Exception as e:
        logger.error(f"Error in chat/conversation endpoint: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected error occurred processing your conversation thread."}
        }), 500


@chat_bp.route("/history", methods=["GET"])
@jwt_required()
def history() -> tuple:
    """
    Returns the comprehensive chat session history for the authenticated user.
    """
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
        user_history = ChatService.get_user_history(str(user_id), limit=limit, skip=skip)
        return jsonify({
            "success": True,
            "data": user_history
        }), 200
    except Exception as e:
        logger.error(f"Error in chat/history endpoint: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "Failed to retrieve user chat tracking summaries."}
        }), 500


@chat_bp.route("/debug/conversations", methods=["GET"])  # Dev-only: list user conversation IDs
@jwt_required()
def debug_conversations() -> tuple:
    """
    Temporary debugging endpoint that returns the authenticated user's conversation list.
    Remove before production use.
    """
    user_id = get_jwt_identity()
    try:
        convs = ChatService.get_user_history(str(user_id), limit=100, skip=0)
        return jsonify({"success": True, "data": convs}), 200
    except Exception as e:
        logger.error(f"Error in chat/debug_conversations endpoint: {e}", exc_info=True)
        return jsonify({"success": False, "error": {"code": "INTERNAL_SERVER_ERROR", "message": "Failed to list conversations."}}), 500


@chat_bp.route("/history/<conversation_id>", methods=["GET"])
@jwt_required()
def get_conversation(conversation_id: str) -> tuple:
    """
    Fetches full message logs and structural metadata for a specific conversation session.
    """
    user_id = get_jwt_identity()

    try:
        record = ChatService.get_conversation_by_id(str(user_id), conversation_id)
        return jsonify({
            "success": True,
            "data": record
        }), 200
    except InvalidConversationError as format_err:
        return jsonify({
            "success": False,
            "error": {"code": "INVALID_ID", "message": str(format_err)}
        }), 400
    except ConversationNotFoundError as missing_err:
        return jsonify({
            "success": False,
            "error": {"code": "NOT_FOUND", "message": str(missing_err)}
        }), 404
    except Exception as e:
        logger.error(f"Error in chat/get_conversation endpoint: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "Failed to retrieve the requested conversation logs."}
        }), 500


@chat_bp.route("/history/<conversation_id>", methods=["DELETE"])
@jwt_required()
def delete_conversation(conversation_id: str) -> tuple:
    """
    Removes a specific conversation history block permanently.
    """
    user_id = get_jwt_identity()

    try:
        ChatService.delete_conversation_by_id(str(user_id), conversation_id)
        return jsonify({
            "success": True,
            "message": "Conversation history deleted successfully."
        }), 200
    except InvalidConversationError as format_err:
        return jsonify({
            "success": False,
            "error": {"code": "INVALID_ID", "message": str(format_err)}
        }), 400
    except ConversationNotFoundError as missing_err:
        return jsonify({
            "success": False,
            "error": {"code": "NOT_FOUND", "message": str(missing_err)}
        }), 404
    except Exception as e:
        logger.error(f"Error in chat/delete_conversation endpoint: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected error occurred during record purging operations."}
        }), 500