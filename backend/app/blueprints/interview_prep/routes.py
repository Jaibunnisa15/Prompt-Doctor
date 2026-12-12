"""
Interview Prep Blueprint (minimal)

This module provides a minimal `interview_prep_bp` Blueprint so the
application factory can import and register it. The real interview
prep handlers should be restored or implemented later.
"""

import logging
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

logger = logging.getLogger(__name__)

interview_prep_bp = Blueprint(
    "interview_prep",
    __name__,
    url_prefix="/api/v1/interview"
)


def _get_current_user_id():
    user = get_jwt_identity()
    return str(user) if user else None


@interview_prep_bp.route("/status", methods=["GET"])
@jwt_required()
def status():
    user_id = _get_current_user_id()
    logger.info(f"User {user_id} checked interview status")
    return jsonify({"success": True, "message": "Interview prep service available"}), 200