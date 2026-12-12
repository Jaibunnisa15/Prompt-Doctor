"""
Analytics Routes Module
Flask Blueprint with JWT authentication, validation, logging, and error handling.
Production-ready API endpoints for analytics services.
"""

import logging
from typing import Any, Tuple
from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.blueprints.analytics.services import (
	get_analytics_service,
	AnalyticsError,
	DashboardMetricsError,
	PromptAnalyticsError,
	ResumeAnalyticsError,
	InterviewAnalyticsError,
	UsageTrendsError,
	SystemMetricsError,
	ActivityLogError
)

logger = logging.getLogger(__name__)

analytics_bp = Blueprint(
	"analytics",
	__name__,
	url_prefix="/api/v1/analytics"
)


def _get_current_user_id() -> str:
	"""Extract and validate current user ID from JWT token."""
	user_id = get_jwt_identity()
	if not user_id:
		raise AnalyticsError("Invalid authentication token")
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


def _success_response(data: Any, message: str = "Success", status_code: int = 200) -> Tuple[Response, int]:
	"""Build standardized success response."""
	return jsonify({
		"success": True,
		"message": message,
		"data": data
	}), status_code


def _error_response(message: str, status_code: int = 400, error_type: str = "AnalyticsError") -> Tuple[Response, int]:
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
# ENDPOINTS
# ============================================================================

@analytics_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard() -> Tuple[Response, int]:
	"""
	GET /api/v1/analytics/dashboard
	Get comprehensive dashboard metrics for the authenticated user.
	"""
	try:
		user_id = _get_current_user_id()
        
		service = get_analytics_service()
		metrics = service.get_dashboard_metrics(user_id=user_id)
        
		logger.info(f"User {user_id} retrieved dashboard metrics")
		return _success_response(metrics.to_dict(), "Dashboard metrics retrieved successfully", 200)
        
	except DashboardMetricsError as e:
		logger.error(f"Dashboard metrics retrieval failed: {str(e)}")
		return _error_response(str(e), 422, "DashboardMetricsError")
	except AnalyticsError as e:
		logger.error(f"Analytics error: {str(e)}")
		return _error_response(str(e), 400, "AnalyticsError")
	except Exception as e:
		logger.exception(f"Unexpected error retrieving dashboard metrics: {str(e)}")
		return _error_response("An unexpected error occurred while retrieving dashboard metrics", 500, "InternalServerError")


@analytics_bp.route("/prompts", methods=["GET"])
@jwt_required()
def get_prompt_analytics() -> Tuple[Response, int]:
	"""
	GET /api/v1/analytics/prompts
	Get prompt usage and quality analytics for the authenticated user.
	"""
	try:
		user_id = _get_current_user_id()
        
		period = request.args.get("period", "month")
		if period not in ["week", "month", "year"]:
			period = "month"
        
		service = get_analytics_service()
		analytics = service.get_prompt_analytics(user_id=user_id, period=period)
        
		logger.info(f"User {user_id} retrieved prompt analytics for period: {period}")
		return _success_response(analytics.to_dict(), "Prompt analytics retrieved successfully", 200)
        
	except PromptAnalyticsError as e:
		logger.error(f"Prompt analytics retrieval failed: {str(e)}")
		return _error_response(str(e), 422, "PromptAnalyticsError")
	except AnalyticsError as e:
		logger.error(f"Analytics error: {str(e)}")
		return _error_response(str(e), 400, "AnalyticsError")
	except Exception as e:
		logger.exception(f"Unexpected error retrieving prompt analytics: {str(e)}")
		return _error_response("An unexpected error occurred while retrieving prompt analytics", 500, "InternalServerError")


@analytics_bp.route("/resume", methods=["GET"])
@jwt_required()
def get_resume_analytics() -> Tuple[Response, int]:
	"""
	GET /api/v1/analytics/resume
	Get resume analytics for the authenticated user.
	"""
	try:
		user_id = _get_current_user_id()
        
		service = get_analytics_service()
		analytics = service.get_resume_analytics(user_id=user_id)
        
		logger.info(f"User {user_id} retrieved resume analytics")
		return _success_response(analytics.to_dict(), "Resume analytics retrieved successfully", 200)
        
	except ResumeAnalyticsError as e:
		logger.error(f"Resume analytics retrieval failed: {str(e)}")
		return _error_response(str(e), 422, "ResumeAnalyticsError")
	except AnalyticsError as e:
		logger.error(f"Analytics error: {str(e)}")
		return _error_response(str(e), 400, "AnalyticsError")
	except Exception as e:
		logger.exception(f"Unexpected error retrieving resume analytics: {str(e)}")
		return _error_response("An unexpected error occurred while retrieving resume analytics", 500, "InternalServerError")


@analytics_bp.route("/interview", methods=["GET"])
@jwt_required()
def get_interview_analytics() -> Tuple[Response, int]:
	"""
	GET /api/v1/analytics/interview
	Get interview preparation analytics for the authenticated user.
	"""
	try:
		user_id = _get_current_user_id()
        
		service = get_analytics_service()
		analytics = service.get_interview_analytics(user_id=user_id)
        
		logger.info(f"User {user_id} retrieved interview analytics")
		return _success_response(analytics.to_dict(), "Interview analytics retrieved successfully", 200)
        
	except InterviewAnalyticsError as e:
		logger.error(f"Interview analytics retrieval failed: {str(e)}")
		return _error_response(str(e), 422, "InterviewAnalyticsError")
	except AnalyticsError as e:
		logger.error(f"Analytics error: {str(e)}")
		return _error_response(str(e), 400, "AnalyticsError")
	except Exception as e:
		logger.exception(f"Unexpected error retrieving interview analytics: {str(e)}")
		return _error_response("An unexpected error occurred while retrieving interview analytics", 500, "InternalServerError")


@analytics_bp.route("/usage-trends", methods=["GET"])
@jwt_required()
def get_usage_trends() -> Tuple[Response, int]:
	"""
	GET /api/v1/analytics/usage-trends
	Get system-wide usage trends and statistics.
	"""
	try:
		user_id = _get_current_user_id()
        
		period = request.args.get("period", "month")
		if period not in ["week", "month", "year"]:
			period = "month"
        
		service = get_analytics_service()
		trends = service.get_usage_trends(period=period)
        
		logger.info(f"User {user_id} retrieved usage trends for period: {period}")
		return _success_response(trends.to_dict(), "Usage trends retrieved successfully", 200)
        
	except UsageTrendsError as e:
		logger.error(f"Usage trends retrieval failed: {str(e)}")
		return _error_response(str(e), 422, "UsageTrendsError")
	except AnalyticsError as e:
		logger.error(f"Analytics error: {str(e)}")
		return _error_response(str(e), 400, "AnalyticsError")
	except Exception as e:
		logger.exception(f"Unexpected error retrieving usage trends: {str(e)}")
		return _error_response("An unexpected error occurred while retrieving usage trends", 500, "InternalServerError")


@analytics_bp.route("/system-metrics", methods=["GET"])
@jwt_required()
def get_system_metrics() -> Tuple[Response, int]:
	"""
	GET /api/v1/analytics/system-metrics
	Get system health and performance metrics. Admin-only access.
	"""
	try:
		user_id = _get_current_user_id()
        
		# Admin-only access check
		if not _is_admin(user_id):
			logger.warning(f"Unauthorized access attempt to system-metrics by user {user_id}")
			return _error_response("Admin access required", 403, "UnauthorizedAccessError")
        
		service = get_analytics_service()
		metrics = service.get_system_metrics()
        
		logger.info(f"Admin {user_id} retrieved system metrics")
		return _success_response(metrics.to_dict(), "System metrics retrieved successfully", 200)
        
	except SystemMetricsError as e:
		logger.error(f"System metrics retrieval failed: {str(e)}")
		return _error_response(str(e), 422, "SystemMetricsError")
	except AnalyticsError as e:
		logger.error(f"Analytics error: {str(e)}")
		return _error_response(str(e), 400, "AnalyticsError")
	except Exception as e:
		logger.exception(f"Unexpected error retrieving system metrics: {str(e)}")
		return _error_response("An unexpected error occurred while retrieving system metrics", 500, "InternalServerError")


@analytics_bp.route("/log", methods=["POST"])
@jwt_required()
def log_activity() -> Tuple[Response, int]:
	"""
	POST /api/v1/analytics/log
	Manually log an activity for analytics tracking.
	"""
	try:
		user_id = _get_current_user_id()
        
		if not request.is_json:
			return _error_response("Request must be JSON", 400, "ValidationError")
        
		data = request.get_json(silent=True)
		if data is None:
			return _error_response("Invalid JSON payload", 400, "ValidationError")
        
		activity_type = data.get("activity_type")
		if not activity_type or not isinstance(activity_type, str) or not activity_type.strip():
			return _error_response("activity_type is required", 400, "ValidationError")
        
		feature = data.get("feature")
		if not feature or not isinstance(feature, str) or not feature.strip():
			return _error_response("feature is required", 400, "ValidationError")
        
		details = data.get("details", {})
		if not isinstance(details, dict):
			details = {}
        
		session_id = data.get("session_id")
		if session_id is not None and not isinstance(session_id, str):
			session_id = None
        
		# Get client IP and user agent
		ip_address = request.remote_addr
		user_agent = request.headers.get("User-Agent")
        
		service = get_analytics_service()
		activity = service.log_activity(
			user_id=user_id,
			activity_type=activity_type.strip(),
			feature=feature.strip(),
			details=details,
			session_id=session_id,
			ip_address=ip_address,
			user_agent=user_agent
		)
        
		logger.info(f"User {user_id} logged activity: {activity_type} - {feature}")
		return _success_response(activity.to_dict(), "Activity logged successfully", 201)
        
	except ActivityLogError as e:
		logger.error(f"Activity logging failed: {str(e)}")
		return _error_response(str(e), 422, "ActivityLogError")
	except AnalyticsError as e:
		logger.error(f"Analytics error: {str(e)}")
		return _error_response(str(e), 400, "AnalyticsError")
	except Exception as e:
		logger.exception(f"Unexpected error logging activity: {str(e)}")
		return _error_response("An unexpected error occurred while logging activity", 500, "InternalServerError")
