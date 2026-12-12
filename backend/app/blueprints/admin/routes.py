"""
Admin Routes Module
Flask Blueprint with JWT authentication, admin authorization, validation, logging, and error handling.
Production-ready API endpoints for admin management services.
"""

import logging
from typing import Dict, Any, Tuple, List
from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.blueprints.admin.services import (
    get_admin_service,
    AdminError,
    UserNotFoundError,
    UserAlreadySuspendedError,
    UserAlreadyActiveError,
    InvalidRoleError,
    InvalidModelTypeError,
    SystemOverviewError,
    ActivityLogRetrievalError,
    ModelRetrainingError,
    UnauthorizedAdminError
)

logger = logging.getLogger(__name__)

admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/v1/admin"
)


def _get_current_user_id() -> str:
    """Extract and validate current user ID from JWT token."""
    user_id = get_jwt_identity()
    if not user_id:
        raise UnauthorizedAdminError("Invalid authentication token")
    return str(user_id)


def _is_admin(user_id: str) -> bool:
    """
    Check if user has admin privileges.
    
    TODO:
    Replace with JWT role claims or MongoDB role verification
    for production RBAC.
    """
    from flask import current_app, g
    admin_users = current_app.config.get("ADMIN_USERS", [])
    return user_id in admin_users or getattr(g, "is_admin", False)


def _require_admin() -> None:
    """Verify current user is admin, raise UnauthorizedAdminError if not."""
    user_id = _get_current_user_id()
    if not _is_admin(user_id):
        logger.warning(f"Unauthorized admin access attempt by user {user_id}")
        raise UnauthorizedAdminError("Admin access required")


def _success_response(data: Any, message: str = "Success", status_code: int = 200) -> Tuple[Response, int]:
    """Build standardized success response."""
    return jsonify({
        "success": True,
        "message": message,
        "data": data
    }), status_code


def _error_response(message: str, status_code: int = 400, error_type: str = "AdminError") -> Tuple[Response, int]:
    """Build standardized error response."""
    response = {
        "success": False,
        "message": message,
        "error": {
            "type": error_type,
            "code": status_code
        }
    }
    return jsonify(response), status_code


# ============================================================================
# USER MANAGEMENT ENDPOINTS
# ============================================================================

@admin_bp.route("/users", methods=["GET"])
@jwt_required()
def get_all_users() -> Tuple[Response, int]:
    """
    GET /api/v1/admin/users
    Get all users with pagination, search, and filtering. Admin-only.
    
    Query Parameters:
        - page (int): Page number (default: 1)
        - limit (int): Users per page (default: 20, max: 100)
        - search (str): Search by email or username
        - role (str): Filter by role
        - status (str): Filter by status
        - sort_by (str): Sort field (default: created_at)
        - sort_order (str): asc or desc (default: desc)
    """
    try:
        _require_admin()
        
        # Parse query parameters
        page = request.args.get("page", 1, type=int)
        limit = request.args.get("limit", 20, type=int)
        search_query = request.args.get("search")
        role_filter = request.args.get("role")
        status_filter = request.args.get("status")
        sort_by = request.args.get("sort_by", "created_at")
        sort_order = request.args.get("sort_order", "desc")
        
        if page < 1:
            page = 1
        if limit < 1 or limit > 100:
            limit = 20
        if sort_order not in ["asc", "desc"]:
            sort_order = "desc"
        
        service = get_admin_service()
        users, total_count = service.get_all_users(
            page=page,
            limit=limit,
            search_query=search_query,
            role_filter=role_filter,
            status_filter=status_filter,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        users_data = [u.to_dict() for u in users]
        
        logger.info(f"Admin retrieved user list: page {page}, {len(users_data)} users, total {total_count}")
        return _success_response({
            "users": users_data,
            "pagination": {
                "page": page,
                "limit": limit,
                "total_count": total_count,
                "total_pages": (total_count + limit - 1) // limit
            }
        }, "Users retrieved successfully", 200)
        
    except UnauthorizedAdminError as e:
        logger.warning(f"Unauthorized admin access: {str(e)}")
        return _error_response(str(e), 403, "UnauthorizedAdminError")
    except AdminError as e:
        logger.error(f"Admin error retrieving users: {str(e)}")
        return _error_response(str(e), 400, "AdminError")
    except Exception as e:
        logger.exception(f"Unexpected error retrieving users: {str(e)}")
        return _error_response("An unexpected error occurred while retrieving users", 500, "InternalServerError")


@admin_bp.route("/users/<user_id>", methods=["GET"])
@jwt_required()
def get_user(user_id: str) -> Tuple[Response, int]:
    """
    GET /api/v1/admin/users/<user_id>
    Get detailed information about a specific user. Admin-only.
    """
    try:
        _require_admin()
        
        if not user_id or not user_id.strip():
            return _error_response("user_id is required", 400, "ValidationError")
        
        service = get_admin_service()
        user = service.get_user(user_id=user_id.strip())
        
        logger.info(f"Admin retrieved user details for {user_id}")
        return _success_response(user.to_dict(), "User details retrieved successfully", 200)
        
    except UserNotFoundError as e:
        logger.error(f"User not found: {str(e)}")
        return _error_response(str(e), 404, "UserNotFoundError")
    except UnauthorizedAdminError as e:
        logger.warning(f"Unauthorized admin access: {str(e)}")
        return _error_response(str(e), 403, "UnauthorizedAdminError")
    except AdminError as e:
        logger.error(f"Admin error retrieving user: {str(e)}")
        return _error_response(str(e), 400, "AdminError")
    except Exception as e:
        logger.exception(f"Unexpected error retrieving user: {str(e)}")
        return _error_response("An unexpected error occurred while retrieving user", 500, "InternalServerError")


@admin_bp.route("/users/<user_id>/suspend", methods=["PATCH"])
@jwt_required()
def suspend_user(user_id: str) -> Tuple[Response, int]:
    """
    PATCH /api/v1/admin/users/<user_id>/suspend
    Suspend a user account. Admin-only.
    
    Request Body:
        - reason (str, optional): Suspension reason
    """
    try:
        _require_admin()
        
        if not user_id or not user_id.strip():
            return _error_response("user_id is required", 400, "ValidationError")
        
        admin_id = _get_current_user_id()
        data = request.get_json(silent=True) or {}
        reason = data.get("reason")
        
        if reason is not None and not isinstance(reason, str):
            return _error_response("reason must be a string", 400, "ValidationError")
        
        service = get_admin_service()
        result = service.suspend_user(
            user_id=user_id.strip(),
            reason=reason.strip() if reason else None,
            suspended_by=admin_id
        )
        
        logger.info(f"Admin {admin_id} suspended user {user_id}")
        return _success_response(result, "User suspended successfully", 200)
        
    except UserNotFoundError as e:
        logger.error(f"User not found: {str(e)}")
        return _error_response(str(e), 404, "UserNotFoundError")
    except UserAlreadySuspendedError as e:
        logger.error(f"User already suspended: {str(e)}")
        return _error_response(str(e), 409, "UserAlreadySuspendedError")
    except UnauthorizedAdminError as e:
        logger.warning(f"Unauthorized admin access: {str(e)}")
        return _error_response(str(e), 403, "UnauthorizedAdminError")
    except AdminError as e:
        logger.error(f"Admin error suspending user: {str(e)}")
        return _error_response(str(e), 400, "AdminError")
    except Exception as e:
        logger.exception(f"Unexpected error suspending user: {str(e)}")
        return _error_response("An unexpected error occurred while suspending user", 500, "InternalServerError")


@admin_bp.route("/users/<user_id>/activate", methods=["PATCH"])
@jwt_required()
def activate_user(user_id: str) -> Tuple[Response, int]:
    """
    PATCH /api/v1/admin/users/<user_id>/activate
    Activate a suspended user account. Admin-only.
    """
    try:
        _require_admin()
        
        if not user_id or not user_id.strip():
            return _error_response("user_id is required", 400, "ValidationError")
        
        admin_id = _get_current_user_id()
        
        service = get_admin_service()
        result = service.activate_user(
            user_id=user_id.strip(),
            activated_by=admin_id
        )
        
        logger.info(f"Admin {admin_id} activated user {user_id}")
        return _success_response(result, "User activated successfully", 200)
        
    except UserNotFoundError as e:
        logger.error(f"User not found: {str(e)}")
        return _error_response(str(e), 404, "UserNotFoundError")
    except UserAlreadyActiveError as e:
        logger.error(f"User already active: {str(e)}")
        return _error_response(str(e), 409, "UserAlreadyActiveError")
    except UnauthorizedAdminError as e:
        logger.warning(f"Unauthorized admin access: {str(e)}")
        return _error_response(str(e), 403, "UnauthorizedAdminError")
    except AdminError as e:
        logger.error(f"Admin error activating user: {str(e)}")
        return _error_response(str(e), 400, "AdminError")
    except Exception as e:
        logger.exception(f"Unexpected error activating user: {str(e)}")
        return _error_response("An unexpected error occurred while activating user", 500, "InternalServerError")


@admin_bp.route("/users/<user_id>/role", methods=["PATCH"])
@jwt_required()
def update_role(user_id: str) -> Tuple[Response, int]:
    """
    PATCH /api/v1/admin/users/<user_id>/role
    Update a user's role. Admin-only.
    
    Request Body:
        - role (str, required): New role ('user', 'admin', 'moderator')
    """
    try:
        _require_admin()
        
        if not user_id or not user_id.strip():
            return _error_response("user_id is required", 400, "ValidationError")
        
        if not request.is_json:
            return _error_response("Request must be JSON", 400, "ValidationError")
        
        data = request.get_json(silent=True)
        if data is None:
            return _error_response("Invalid JSON payload", 400, "ValidationError")
        
        new_role = data.get("role")
        if not new_role or not isinstance(new_role, str) or not new_role.strip():
            return _error_response("role is required and must be a non-empty string", 400, "ValidationError")
        
        valid_roles = ["user", "admin", "moderator"]
        if new_role.strip() not in valid_roles:
            return _error_response(
                f"Invalid role. Must be one of: {', '.join(valid_roles)}",
                400,
                "ValidationError"
            )
        
        admin_id = _get_current_user_id()
        
        service = get_admin_service()
        result = service.update_role(
            user_id=user_id.strip(),
            new_role=new_role.strip(),
            updated_by=admin_id
        )
        
        logger.info(f"Admin {admin_id} updated role for user {user_id} to {new_role}")
        return _success_response(result, "User role updated successfully", 200)
        
    except UserNotFoundError as e:
        logger.error(f"User not found: {str(e)}")
        return _error_response(str(e), 404, "UserNotFoundError")
    except InvalidRoleError as e:
        logger.error(f"Invalid role: {str(e)}")
        return _error_response(str(e), 422, "InvalidRoleError")
    except UnauthorizedAdminError as e:
        logger.warning(f"Unauthorized admin access: {str(e)}")
        return _error_response(str(e), 403, "UnauthorizedAdminError")
    except AdminError as e:
        logger.error(f"Admin error updating role: {str(e)}")
        return _error_response(str(e), 400, "AdminError")
    except Exception as e:
        logger.exception(f"Unexpected error updating role: {str(e)}")
        return _error_response("An unexpected error occurred while updating role", 500, "InternalServerError")


# ============================================================================
# SYSTEM MONITORING ENDPOINTS
# ============================================================================

@admin_bp.route("/system-overview", methods=["GET"])
@jwt_required()
def get_system_overview() -> Tuple[Response, int]:
    """
    GET /api/v1/admin/system-overview
    Get comprehensive system overview for admin dashboard. Admin-only.
    """
    try:
        _require_admin()
        
        service = get_admin_service()
        overview = service.get_system_overview()
        
        logger.info("Admin retrieved system overview")
        return _success_response(overview.to_dict(), "System overview retrieved successfully", 200)
        
    except UnauthorizedAdminError as e:
        logger.warning(f"Unauthorized admin access: {str(e)}")
        return _error_response(str(e), 403, "UnauthorizedAdminError")
    except SystemOverviewError as e:
        logger.error(f"System overview retrieval failed: {str(e)}")
        return _error_response(str(e), 422, "SystemOverviewError")
    except AdminError as e:
        logger.error(f"Admin error retrieving system overview: {str(e)}")
        return _error_response(str(e), 400, "AdminError")
    except Exception as e:
        logger.exception(f"Unexpected error retrieving system overview: {str(e)}")
        return _error_response("An unexpected error occurred while retrieving system overview", 500, "InternalServerError")


@admin_bp.route("/activity-logs", methods=["GET"])
@jwt_required()
def get_activity_logs() -> Tuple[Response, int]:
    """
    GET /api/v1/admin/activity-logs
    Get activity logs with filtering and pagination. Admin-only.
    
    Query Parameters:
        - page (int): Page number (default: 1)
        - limit (int): Logs per page (default: 50, max: 200)
        - user_id (str): Filter by user ID
        - activity_type (str): Filter by activity type
        - feature (str): Filter by feature
        - start_date (str): Filter by start date (ISO format)
        - end_date (str): Filter by end date (ISO format)
    """
    try:
        _require_admin()
        
        # Parse query parameters
        page = request.args.get("page", 1, type=int)
        limit = request.args.get("limit", 50, type=int)
        user_id = request.args.get("user_id")
        activity_type = request.args.get("activity_type")
        feature = request.args.get("feature")
        start_date_str = request.args.get("start_date")
        end_date_str = request.args.get("end_date")
        
        if page < 1:
            page = 1
        if limit < 1 or limit > 200:
            limit = 50
        
        # Parse dates
        from datetime import datetime
        start_date = None
        end_date = None
        
        if start_date_str:
            try:
                start_date = datetime.fromisoformat(start_date_str.replace('Z', '+00:00'))
            except ValueError:
                return _error_response("Invalid start_date format. Use ISO 8601 format.", 400, "ValidationError")
        
        if end_date_str:
            try:
                end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
            except ValueError:
                return _error_response("Invalid end_date format. Use ISO 8601 format.", 400, "ValidationError")
        
        service = get_admin_service()
        logs, total_count = service.get_activity_logs(
            page=page,
            limit=limit,
            user_id=user_id,
            activity_type=activity_type,
            feature=feature,
            start_date=start_date,
            end_date=end_date
        )
        
        logs_data = [log.to_dict() for log in logs]
        
        logger.info(f"Admin retrieved activity logs: page {page}, {len(logs_data)} logs, total {total_count}")
        return _success_response({
            "logs": logs_data,
            "pagination": {
                "page": page,
                "limit": limit,
                "total_count": total_count,
                "total_pages": (total_count + limit - 1) // limit
            }
        }, "Activity logs retrieved successfully", 200)
        
    except UnauthorizedAdminError as e:
        logger.warning(f"Unauthorized admin access: {str(e)}")
        return _error_response(str(e), 403, "UnauthorizedAdminError")
    except ActivityLogRetrievalError as e:
        logger.error(f"Activity log retrieval failed: {str(e)}")
        return _error_response(str(e), 422, "ActivityLogRetrievalError")
    except AdminError as e:
        logger.error(f"Admin error retrieving activity logs: {str(e)}")
        return _error_response(str(e), 400, "AdminError")
    except Exception as e:
        logger.exception(f"Unexpected error retrieving activity logs: {str(e)}")
        return _error_response("An unexpected error occurred while retrieving activity logs", 500, "InternalServerError")


# ============================================================================
# ML MODEL ENDPOINTS
# ============================================================================

@admin_bp.route("/retrain-models", methods=["POST"])
@jwt_required()
def retrain_models() -> Tuple[Response, int]:
    """
    POST /api/v1/admin/retrain-models
    Trigger ML model retraining. Admin-only.
    
    Request Body:
        - model_types (list, required): List of model types to retrain
          ['prompt', 'resume', 'interview']
    """
    try:
        _require_admin()
        
        if not request.is_json:
            return _error_response("Request must be JSON", 400, "ValidationError")
        
        data = request.get_json(silent=True)
        if data is None:
            return _error_response("Invalid JSON payload", 400, "ValidationError")
        
        model_types = data.get("model_types")
        if not model_types or not isinstance(model_types, list):
            return _error_response("model_types is required and must be a list", 400, "ValidationError")
        
        if not model_types:
            return _error_response("model_types cannot be empty", 400, "ValidationError")
        
        # Validate all items are strings
        for idx, mt in enumerate(model_types):
            if not isinstance(mt, str) or not mt.strip():
                return _error_response(f"model_types[{idx}] must be a non-empty string", 400, "ValidationError")
        
        service = get_admin_service()
        statuses = service.retrain_models(model_types=[mt.strip() for mt in model_types])
        
        statuses_data = [s.to_dict() for s in statuses]
        
        logger.info(f"Admin triggered model retraining for: {', '.join(model_types)}")
        return _success_response(statuses_data, "Model retraining queued successfully", 202)
        
    except InvalidModelTypeError as e:
        logger.error(f"Invalid model type: {str(e)}")
        return _error_response(str(e), 422, "InvalidModelTypeError")
    except UnauthorizedAdminError as e:
        logger.warning(f"Unauthorized admin access: {str(e)}")
        return _error_response(str(e), 403, "UnauthorizedAdminError")
    except ModelRetrainingError as e:
        logger.error(f"Model retraining failed: {str(e)}")
        return _error_response(str(e), 422, "ModelRetrainingError")
    except AdminError as e:
        logger.error(f"Admin error triggering retraining: {str(e)}")
        return _error_response(str(e), 400, "AdminError")
    except Exception as e:
        logger.exception(f"Unexpected error triggering model retraining: {str(e)}")
        return _error_response("An unexpected error occurred while triggering model retraining", 500, "InternalServerError")