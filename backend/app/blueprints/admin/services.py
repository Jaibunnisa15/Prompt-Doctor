"""
Admin Service Module
Comprehensive admin management for Prompt Doctor Pro.
Handles user management, system monitoring, analytics overview, and ML model operations.
Production-ready with MongoDB integration, role-based access control, and audit logging.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict

from bson import ObjectId
from bson.errors import InvalidId
from flask import current_app

# Local imports (avoid circular imports)
from app.utils.mongo_client import get_mongo_client

logger = logging.getLogger(__name__)


# ============================================================================
# INDEX MANAGEMENT
# ============================================================================

_indexes_created = False


def _ensure_indexes(db) -> None:
    """Ensure required MongoDB indexes exist. Called once per module lifecycle."""
    global _indexes_created
    if _indexes_created:
        return
    
    try:
        users_collection = db.users
        users_collection.create_index([("status", 1), ("created_at", -1)])
        users_collection.create_index([("role", 1)])
        users_collection.create_index([("created_at", -1)])
        users_collection.create_index([("last_active", -1)])
        users_collection.create_index([("email", 1)], unique=True)
        
        activity_logs = db.activity_logs
        activity_logs.create_index([("user_id", 1), ("timestamp", -1)])
        activity_logs.create_index([("timestamp", -1)])
        activity_logs.create_index([("activity_type", 1), ("timestamp", -1)])
        activity_logs.create_index([("feature", 1), ("timestamp", -1)])
        
        interview_sessions = db.interview_sessions
        interview_sessions.create_index([("user_id", 1), ("created_at", -1)])
        
        _indexes_created = True
        logger.info("Admin indexes ensured")
    except Exception as e:
        logger.warning(f"Failed to create admin indexes: {str(e)}")


# ============================================================================
# CUSTOM EXCEPTIONS
# ============================================================================

class AdminError(Exception):
    """Base exception for admin service."""
    pass


class UserNotFoundError(AdminError):
    """Raised when a user is not found."""
    pass


class UserAlreadySuspendedError(AdminError):
    """Raised when attempting to suspend an already suspended user."""
    pass


class UserAlreadyActiveError(AdminError):
    """Raised when attempting to activate an already active user."""
    pass


class InvalidRoleError(AdminError):
    """Raised when an invalid role is specified."""
    pass


class InvalidModelTypeError(AdminError):
    """Raised when an invalid ML model type is specified."""
    pass


class SystemOverviewError(AdminError):
    """Raised when system overview retrieval fails."""
    pass


class ActivityLogRetrievalError(AdminError):
    """Raised when activity log retrieval fails."""
    pass


class ModelRetrainingError(AdminError):
    """Raised when ML model retraining fails."""
    pass


class UnauthorizedAdminError(AdminError):
    """Raised when non-admin attempts admin operations."""
    pass


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class UserSummary:
    """Summary representation of a user for admin listing."""
    user_id: str
    email: str
    username: str
    role: str
    status: str  # active, suspended, pending
    created_at: datetime
    last_active: Optional[datetime] = None
    total_activities: int = 0
    total_sessions: int = 0

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        for key in ['created_at', 'last_active']:
            if data[key] is not None and isinstance(data[key], datetime):
                data[key] = data[key].isoformat()
        return data


@dataclass
class UserDetail:
    """Detailed user information for admin review."""
    user_id: str
    email: str
    username: str
    role: str
    status: str
    created_at: datetime
    last_active: Optional[datetime] = None
    profile: Dict[str, Any] = field(default_factory=dict)
    activity_summary: Dict[str, Any] = field(default_factory=dict)
    prompt_stats: Dict[str, Any] = field(default_factory=dict)
    resume_stats: Dict[str, Any] = field(default_factory=dict)
    interview_stats: Dict[str, Any] = field(default_factory=dict)
    login_history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        for key in ['created_at', 'last_active']:
            if data[key] is not None and isinstance(data[key], datetime):
                data[key] = data[key].isoformat()
        return data


@dataclass
class SystemOverview:
    """System-wide overview metrics for admin dashboard."""
    total_users: int = 0
    active_users_today: int = 0
    active_users_this_week: int = 0
    new_users_today: int = 0
    new_users_this_week: int = 0
    suspended_users: int = 0
    total_activities_today: int = 0
    total_activities_this_week: int = 0
    total_prompts_processed: int = 0
    total_resumes_processed: int = 0
    total_interviews_conducted: int = 0
    api_calls_today: int = 0
    api_calls_this_week: int = 0
    average_response_time_ms: float = 0.0
    error_rate: float = 0.0
    groq_api_usage: Dict[str, Any] = field(default_factory=dict)
    database_size_mb: float = 0.0
    system_health: str = "healthy"  # healthy, degraded, critical
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if isinstance(data['timestamp'], datetime):
            data['timestamp'] = data['timestamp'].isoformat()
        return data


@dataclass
class ActivityLogEntry:
    """Single activity log entry for admin review."""
    log_id: str
    user_id: str
    username: str
    activity_type: str
    feature: str
    details: Dict[str, Any]
    timestamp: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if isinstance(data['timestamp'], datetime):
            data['timestamp'] = data['timestamp'].isoformat()
        return data


@dataclass
class ModelRetrainingStatus:
    """ML model retraining status and results."""
    status: str  # queued, running, completed, failed
    model_type: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    training_data_size: int = 0
    accuracy_before: Optional[float] = None
    accuracy_after: Optional[float] = None
    error_message: Optional[str] = None
    job_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        for key in ['started_at', 'completed_at']:
            if data[key] is not None and isinstance(data[key], datetime):
                data[key] = data[key].isoformat()
        return data


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _validate_object_id(id_str: str, field_name: str = "id") -> ObjectId:
    """
    Validate and convert string to ObjectId.
    """
    if not id_str or not isinstance(id_str, str):
        raise AdminError(f"{field_name} must be a non-empty string")

    try:
        return ObjectId(id_str)
    except InvalidId:
        raise AdminError(f"Invalid {field_name} format: {id_str}")


def _get_date_range(period: str) -> Tuple[datetime, datetime]:
    """
    Get start and end dates for a given period.
    """
    now = datetime.now(timezone.utc)
    end_date = now

    if period == 'today':
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == 'week':
        start_date = now - timedelta(days=7)
    elif period == 'month':
        start_date = now - timedelta(days=30)
    else:
        start_date = now - timedelta(days=30)

    return start_date, end_date


# ============================================================================
# CORE ADMIN FUNCTIONS
# ============================================================================

def get_all_users(
    page: int = 1,
    limit: int = 20,
    search_query: Optional[str] = None,
    role_filter: Optional[str] = None,
    status_filter: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc"
) -> Tuple[List[UserSummary], int]:
    """
    Get all users with pagination, search, and filtering.
    """
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20

    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        users_collection = db.users
        activity_logs = db.activity_logs

        # Ensure indexes exist
        _ensure_indexes(db)

        # Build match conditions
        match_conditions = {}
        if role_filter:
            match_conditions['role'] = role_filter
        if status_filter:
            match_conditions['status'] = status_filter
        if search_query:
            match_conditions['$or'] = [
                {'email': {'$regex': search_query, '$options': 'i'}},
                {'username': {'$regex': search_query, '$options': 'i'}}
            ]

        # Get total count
        total_count = users_collection.count_documents(match_conditions)

        # Build sort
        sort_direction = -1 if sort_order == 'desc' else 1

        # Get users with aggregation for activity counts
        pipeline = [
            {'$match': match_conditions},
            {'$sort': {sort_by: sort_direction}},
            {'$skip': (page - 1) * limit},
            {'$limit': limit},
            {
                '$lookup': {
                    'from': 'activity_logs',
                    'let': {'user_id': '$_id'},
                    'pipeline': [
                        {'$match': {'$expr': {'$eq': ['$user_id', {'$toString': '$$user_id'}]}}},
                        {'$count': 'count'}
                    ],
                    'as': 'activity_count'
                }
            },
            {
                '$lookup': {
                    'from': 'interview_sessions',
                    'let': {'user_id': '$_id'},
                    'pipeline': [
                        {'$match': {'$expr': {'$eq': ['$user_id', '$$user_id']}}},
                        {'$count': 'count'}
                    ],
                    'as': 'session_count'
                }
            },
            {
                '$project': {
                    'user_id': {'$toString': '$_id'},
                    'email': 1,
                    'username': 1,
                    'role': 1,
                    'status': {'$ifNull': ['$status', 'active']},
                    'created_at': 1,
                    'last_active': 1,
                    'total_activities': {'$arrayElemAt': ['$activity_count.count', 0]},
                    'total_sessions': {'$arrayElemAt': ['$session_count.count', 0]}
                }
            }
        ]

        users_data = list(users_collection.aggregate(pipeline))

        users = []
        for user_data in users_data:
            users.append(UserSummary(
                user_id=user_data.get('user_id', ''),
                email=user_data.get('email', ''),
                username=user_data.get('username', ''),
                role=user_data.get('role', 'user'),
                status=user_data.get('status', 'active'),
                created_at=user_data.get('created_at', datetime.now(timezone.utc)),
                last_active=user_data.get('last_active'),
                total_activities=user_data.get('total_activities', 0) or 0,
                total_sessions=user_data.get('total_sessions', 0) or 0
            ))

        logger.info(f"Retrieved {len(users)} users (page {page}, total {total_count})")
        return users, total_count

    except AdminError:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve users: {str(e)}")
        raise AdminError(f"Failed to retrieve users: {str(e)}")


def get_user(user_id: str) -> UserDetail:
    """
    Get detailed information about a specific user.
    """
    if not user_id or not isinstance(user_id, str):
        raise AdminError("user_id is required")

    try:
        user_object_id = _validate_object_id(user_id, "user_id")
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        users_collection = db.users
        activity_logs = db.activity_logs

        # Ensure indexes exist
        _ensure_indexes(db)

        # Get user details
        user_data = users_collection.find_one({'_id': user_object_id})
        if not user_data:
            raise UserNotFoundError(f"User not found: {user_id}")

        # Get activity summary
        today_start, _ = _get_date_range('today')
        week_start, _ = _get_date_range('week')

        activity_summary = {
            'total_activities': activity_logs.count_documents({'user_id': user_id}),
            'activities_today': activity_logs.count_documents({
                'user_id': user_id,
                'timestamp': {'$gte': today_start}
            }),
            'activities_this_week': activity_logs.count_documents({
                'user_id': user_id,
                'timestamp': {'$gte': week_start}
            })
        }

        # Get feature breakdown
        feature_pipeline = [
            {'$match': {'user_id': user_id}},
            {
                '$group': {
                    '_id': '$feature',
                    'count': {'$sum': 1}
                }
            }
        ]
        feature_data = list(activity_logs.aggregate(feature_pipeline))
        activity_summary['feature_breakdown'] = {f['_id']: f['count'] for f in feature_data if f['_id']}

        # Get recent login history (last 10)
        login_history = list(activity_logs.find(
            {'user_id': user_id, 'activity_type': 'login'}
        ).sort('timestamp', -1).limit(10))

        login_history_clean = []
        for entry in login_history:
            login_history_clean.append({
                'timestamp': entry.get('timestamp').isoformat() if isinstance(entry.get('timestamp'), datetime) else None,
                'ip_address': entry.get('ip_address'),
                'user_agent': entry.get('user_agent')
            })

        # Get prompt stats
        prompt_stats = {
            'total_analyzed': activity_logs.count_documents({
                'user_id': user_id,
                'activity_type': 'prompt_analyze'
            }),
            'total_rewritten': activity_logs.count_documents({
                'user_id': user_id,
                'activity_type': 'prompt_rewrite'
            }),
            'total_generated': activity_logs.count_documents({
                'user_id': user_id,
                'activity_type': 'prompt_generate'
            })
        }

        # Get resume stats
        resume_stats = {
            'total_analyzed': activity_logs.count_documents({
                'user_id': user_id,
                'activity_type': 'resume_analyze'
            }),
            'total_built': activity_logs.count_documents({
                'user_id': user_id,
                'activity_type': 'resume_build'
            })
        }

        # Get interview stats
        interview_collection = db.interview_sessions
        interview_stats = {
            'total_sessions': interview_collection.count_documents({'user_id': user_object_id}),
            'total_questions': 0,
            'average_score': 0.0
        }

        # Calculate average score if sessions exist
        score_pipeline = [
            {'$match': {'user_id': user_object_id}},
            {'$unwind': '$evaluations'},
            {
                '$group': {
                    '_id': None,
                    'total_questions': {'$sum': 1},
                    'average_score': {'$avg': '$evaluations.score'}
                }
            }
        ]
        score_result = list(interview_collection.aggregate(score_pipeline))
        if score_result:
            interview_stats['total_questions'] = score_result[0].get('total_questions', 0)
            interview_stats['average_score'] = round(score_result[0].get('average_score', 0), 2)

        user_detail = UserDetail(
            user_id=user_id,
            email=user_data.get('email', ''),
            username=user_data.get('username', ''),
            role=user_data.get('role', 'user'),
            status=user_data.get('status', 'active'),
            created_at=user_data.get('created_at', datetime.now(timezone.utc)),
            last_active=user_data.get('last_active'),
            profile=user_data.get('profile', {}),
            activity_summary=activity_summary,
            prompt_stats=prompt_stats,
            resume_stats=resume_stats,
            interview_stats=interview_stats,
            login_history=login_history_clean
        )

        logger.info(f"Retrieved user details for {user_id}")
        return user_detail

    except UserNotFoundError:
        raise
    except AdminError:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve user {user_id}: {str(e)}")
        raise AdminError(f"Failed to retrieve user: {str(e)}")


def suspend_user(user_id: str, reason: Optional[str] = None, suspended_by: Optional[str] = None) -> Dict[str, Any]:
    """
    Suspend a user account.
    """
    if not user_id or not isinstance(user_id, str):
        raise AdminError("user_id is required")

    try:
        user_object_id = _validate_object_id(user_id, "user_id")
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        users_collection = db.users

        # Check if user exists
        user = users_collection.find_one({'_id': user_object_id})
        if not user:
            raise UserNotFoundError(f"User not found: {user_id}")

        # Check if already suspended
        if user.get('status') == 'suspended':
            raise UserAlreadySuspendedError(f"User {user_id} is already suspended")

        # Update user status
        update_data = {
            'status': 'suspended',
            'suspended_at': datetime.now(timezone.utc),
            'suspension_reason': reason,
            'suspended_by': suspended_by
        }

        result = users_collection.update_one(
            {'_id': user_object_id},
            {'$set': update_data}
        )

        if result.modified_count == 0:
            raise AdminError(f"Failed to suspend user {user_id}")

        # Audit logging
        try:
            from app.blueprints.analytics.services import get_analytics_service
            audit_service = get_analytics_service()
            audit_service.log_activity(
                user_id=suspended_by or 'system',
                activity_type='admin_action',
                feature='user_suspend',
                details={
                    'target_user_id': user_id,
                    'reason': reason,
                    'previous_status': user.get('status', 'active')
                }
            )
        except Exception as audit_error:
            logger.warning(f"Audit logging failed for suspend_user: {str(audit_error)}")

        logger.info(f"User {user_id} suspended by {suspended_by}. Reason: {reason}")
        return {
            'user_id': user_id,
            'status': 'suspended',
            'suspended_at': update_data['suspended_at'].isoformat(),
            'reason': reason,
            'suspended_by': suspended_by
        }

    except UserNotFoundError:
        raise
    except UserAlreadySuspendedError:
        raise
    except AdminError:
        raise
    except Exception as e:
        logger.error(f"Failed to suspend user {user_id}: {str(e)}")
        raise AdminError(f"Failed to suspend user: {str(e)}")


def activate_user(user_id: str, activated_by: Optional[str] = None) -> Dict[str, Any]:
    """
    Activate a suspended user account.
    """
    if not user_id or not isinstance(user_id, str):
        raise AdminError("user_id is required")

    try:
        user_object_id = _validate_object_id(user_id, "user_id")
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        users_collection = db.users

        # Check if user exists
        user = users_collection.find_one({'_id': user_object_id})
        if not user:
            raise UserNotFoundError(f"User not found: {user_id}")

        # Check if already active
        if user.get('status') != 'suspended':
            raise UserAlreadyActiveError(f"User {user_id} is already active")

        # Update user status
        update_data = {
            'status': 'active',
            'activated_at': datetime.now(timezone.utc),
            'activated_by': activated_by
        }

        # Remove suspension fields
        unset_data = {
            'suspended_at': '',
            'suspension_reason': '',
            'suspended_by': ''
        }

        result = users_collection.update_one(
            {'_id': user_object_id},
            {
                '$set': update_data,
                '$unset': unset_data
            }
        )

        if result.modified_count == 0:
            raise AdminError(f"Failed to activate user {user_id}")

        # Audit logging
        try:
            from app.blueprints.analytics.services import get_analytics_service
            audit_service = get_analytics_service()
            audit_service.log_activity(
                user_id=activated_by or 'system',
                activity_type='admin_action',
                feature='user_activate',
                details={
                    'target_user_id': user_id,
                    'previous_status': 'suspended'
                }
            )
        except Exception as audit_error:
            logger.warning(f"Audit logging failed for activate_user: {str(audit_error)}")

        logger.info(f"User {user_id} activated by {activated_by}")
        return {
            'user_id': user_id,
            'status': 'active',
            'activated_at': update_data['activated_at'].isoformat(),
            'activated_by': activated_by
        }

    except UserNotFoundError:
        raise
    except UserAlreadyActiveError:
        raise
    except AdminError:
        raise
    except Exception as e:
        logger.error(f"Failed to activate user {user_id}: {str(e)}")
        raise AdminError(f"Failed to activate user: {str(e)}")


def update_role(user_id: str, new_role: str, updated_by: Optional[str] = None) -> Dict[str, Any]:
    """
    Update a user's role.
    """
    valid_roles = ['user', 'admin', 'moderator']
    if new_role not in valid_roles:
        raise InvalidRoleError(f"Invalid role: {new_role}. Must be one of: {', '.join(valid_roles)}")

    if not user_id or not isinstance(user_id, str):
        raise AdminError("user_id is required")

    try:
        user_object_id = _validate_object_id(user_id, "user_id")
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        users_collection = db.users

        # Check if user exists
        user = users_collection.find_one({'_id': user_object_id})
        if not user:
            raise UserNotFoundError(f"User not found: {user_id}")

        old_role = user.get('role', 'user')

        # Update role
        update_data = {
            'role': new_role,
            'role_updated_at': datetime.now(timezone.utc),
            'role_updated_by': updated_by
        }

        result = users_collection.update_one(
            {'_id': user_object_id},
            {'$set': update_data}
        )

        if result.modified_count == 0:
            raise AdminError(f"Failed to update role for user {user_id}")

        # Audit logging
        try:
            from app.blueprints.analytics.services import get_analytics_service
            audit_service = get_analytics_service()
            audit_service.log_activity(
                user_id=updated_by or 'system',
                activity_type='admin_action',
                feature='user_role_update',
                details={
                    'target_user_id': user_id,
                    'old_role': old_role,
                    'new_role': new_role
                }
            )
        except Exception as audit_error:
            logger.warning(f"Audit logging failed for update_role: {str(audit_error)}")

        logger.info(f"User {user_id} role changed from {old_role} to {new_role} by {updated_by}")
        return {
            'user_id': user_id,
            'old_role': old_role,
            'new_role': new_role,
            'updated_at': update_data['role_updated_at'].isoformat(),
            'updated_by': updated_by
        }

    except UserNotFoundError:
        raise
    except InvalidRoleError:
        raise
    except AdminError:
        raise
    except Exception as e:
        logger.error(f"Failed to update role for user {user_id}: {str(e)}")
        raise AdminError(f"Failed to update role: {str(e)}")


def get_system_overview() -> SystemOverview:
    """
    Get comprehensive system overview for admin dashboard.
    """
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        users_collection = db.users
        activity_logs = db.activity_logs
        interview_sessions = db.interview_sessions

        # Ensure indexes exist
        _ensure_indexes(db)

        today_start, _ = _get_date_range('today')
        week_start, _ = _get_date_range('week')

        # User statistics
        total_users = users_collection.count_documents({})
        active_users_today = users_collection.count_documents({
            'last_active': {'$gte': today_start}
        })
        active_users_this_week = users_collection.count_documents({
            'last_active': {'$gte': week_start}
        })
        new_users_today = users_collection.count_documents({
            'created_at': {'$gte': today_start}
        })
        new_users_this_week = users_collection.count_documents({
            'created_at': {'$gte': week_start}
        })
        suspended_users = users_collection.count_documents({'status': 'suspended'})

        # Activity statistics
        total_activities_today = activity_logs.count_documents({
            'timestamp': {'$gte': today_start}
        })
        total_activities_this_week = activity_logs.count_documents({
            'timestamp': {'$gte': week_start}
        })

        # Feature usage
        total_prompts_processed = activity_logs.count_documents({
            'feature': {'$regex': '^prompt', '$options': 'i'}
        })
        total_resumes_processed = activity_logs.count_documents({
            'feature': {'$regex': '^resume', '$options': 'i'}
        })
        total_interviews_conducted = interview_sessions.count_documents({})

        # API usage
        api_calls_today = activity_logs.count_documents({
            'timestamp': {'$gte': today_start}
        })
        api_calls_this_week = activity_logs.count_documents({
            'timestamp': {'$gte': week_start}
        })

        # Error rate
        total_recent = activity_logs.count_documents({
            'timestamp': {'$gte': today_start}
        })
        error_count = activity_logs.count_documents({
            'timestamp': {'$gte': today_start},
            'details.error': {'$exists': True}
        })
        error_rate = round((error_count / total_recent * 100), 2) if total_recent > 0 else 0.0

        # Groq API usage
        groq_pipeline = [
            {
                '$match': {
                    'timestamp': {'$gte': week_start},
                    'details.tokens_used': {'$exists': True}
                }
            },
            {
                '$group': {
                    '_id': None,
                    'total_tokens': {'$sum': '$details.tokens_used'},
                    'total_calls': {'$sum': 1},
                    'avg_tokens_per_call': {'$avg': '$details.tokens_used'}
                }
            }
        ]
        groq_result = list(activity_logs.aggregate(groq_pipeline))
        groq_api_usage = {
            'total_tokens': groq_result[0]['total_tokens'] if groq_result else 0,
            'total_calls': groq_result[0]['total_calls'] if groq_result else 0,
            'avg_tokens_per_call': round(groq_result[0]['avg_tokens_per_call'], 2) if groq_result else 0
        }

        # Database size
        try:
            db_stats = db.command('dbStats')
            db_size_mb = round(db_stats.get('dataSize', 0) / (1024 * 1024), 2)
        except Exception:
            db_size_mb = 0.0

        # Determine system health
        system_health = "healthy"
        if error_rate > 10:
            system_health = "degraded"
        if error_rate > 25:
            system_health = "critical"

        overview = SystemOverview(
            total_users=total_users,
            active_users_today=active_users_today,
            active_users_this_week=active_users_this_week,
            new_users_today=new_users_today,
            new_users_this_week=new_users_this_week,
            suspended_users=suspended_users,
            total_activities_today=total_activities_today,
            total_activities_this_week=total_activities_this_week,
            total_prompts_processed=total_prompts_processed,
            total_resumes_processed=total_resumes_processed,
            total_interviews_conducted=total_interviews_conducted,
            api_calls_today=api_calls_today,
            api_calls_this_week=api_calls_this_week,
            average_response_time_ms=0.0,
            error_rate=error_rate,
            groq_api_usage=groq_api_usage,
            database_size_mb=db_size_mb,
            system_health=system_health
        )

        logger.info("System overview retrieved successfully")
        return overview

    except Exception as e:
        logger.error(f"Failed to retrieve system overview: {str(e)}")
        raise SystemOverviewError(f"Failed to retrieve system overview: {str(e)}")


def get_activity_logs(
    page: int = 1,
    limit: int = 50,
    user_id: Optional[str] = None,
    activity_type: Optional[str] = None,
    feature: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
) -> Tuple[List[ActivityLogEntry], int]:
    """
    Get activity logs with filtering and pagination.
    """
    if page < 1:
        page = 1
    if limit < 1 or limit > 200:
        limit = 50

    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        activity_logs = db.activity_logs
        users_collection = db.users

        # Ensure indexes exist
        _ensure_indexes(db)
        
        # Validate user_id format if provided to prevent $toObjectId errors
        if user_id and not ObjectId.is_valid(user_id):
            raise AdminError(f"Invalid user_id format for activity log query: {user_id}")

        # Build match conditions
        match_conditions = {}
        if user_id:
            match_conditions['user_id'] = user_id
        if activity_type:
            match_conditions['activity_type'] = activity_type
        if feature:
            match_conditions['feature'] = feature
        if start_date or end_date:
            date_range = {}
            if start_date:
                date_range['$gte'] = start_date
            if end_date:
                date_range['$lte'] = end_date
            match_conditions['timestamp'] = date_range

        # Get total count
        total_count = activity_logs.count_documents(match_conditions)

        # Get logs with user details - production-safe $lookup with error handling
        pipeline = [
            {'$match': match_conditions},
            {'$sort': {'timestamp': -1}},
            {'$skip': (page - 1) * limit},
            {'$limit': limit},
            {
                '$lookup': {
                    'from': 'users',
                    'let': {'uid_str': '$user_id'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {
                                    '$and': [
                                        {'$ne': ['$$uid_str', None]},
                                        {'$ne': ['$$uid_str', '']},
                                        {'$ne': ['$$uid_str', 'system']},
                                        {
                                            '$eq': [
                                                '$_id',
                                                {
                                                    '$convert': {
                                                        'input': '$$uid_str',
                                                        'to': 'objectId',
                                                        'onError': None,
                                                        'onNull': None
                                                    }
                                                }
                                            ]
                                        }
                                    ]
                                }
                            }
                        },
                        {'$project': {'username': 1, 'email': 1}}
                    ],
                    'as': 'user_info'
                }
            },
            {
                '$project': {
                    'log_id': {'$toString': '$_id'},
                    'user_id': 1,
                    'username': {'$ifNull': [{'$arrayElemAt': ['$user_info.username', 0]}, 'Unknown']},
                    'activity_type': 1,
                    'feature': 1,
                    'details': 1,
                    'timestamp': 1,
                    'ip_address': 1,
                    'user_agent': 1
                }
            }
        ]

        logs_data = list(activity_logs.aggregate(pipeline))

        logs = []
        for log_data in logs_data:
            logs.append(ActivityLogEntry(
                log_id=log_data.get('log_id', ''),
                user_id=log_data.get('user_id', ''),
                username=log_data.get('username', 'Unknown'),
                activity_type=log_data.get('activity_type', ''),
                feature=log_data.get('feature', ''),
                details=log_data.get('details', {}),
                timestamp=log_data.get('timestamp', datetime.now(timezone.utc)),
                ip_address=log_data.get('ip_address'),
                user_agent=log_data.get('user_agent')
            ))

        logger.info(f"Retrieved {len(logs)} activity logs (page {page}, total {total_count})")
        return logs, total_count

    except Exception as e:
        logger.error(f"Failed to retrieve activity logs: {str(e)}")
        raise ActivityLogRetrievalError(f"Failed to retrieve activity logs: {str(e)}")


def retrain_models(model_types: List[str]) -> List[ModelRetrainingStatus]:
    """
    Trigger ML model retraining for specified model types.
    """
    valid_models = ['prompt', 'resume', 'interview']
    invalid_models = [m for m in model_types if m not in valid_models]
    if invalid_models:
        raise InvalidModelTypeError(f"Invalid model types: {', '.join(invalid_models)}. Must be one of: {', '.join(valid_models)}")

    try:
        statuses = []
        for model_type in model_types:
            # In production, this would trigger an async job (Celery, RQ, etc.)
            # For now, return a queued status
            status = ModelRetrainingStatus(
                status='queued',
                model_type=model_type,
                started_at=datetime.now(timezone.utc),
                job_id=f"retrain_{model_type}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
            )

            # TODO: Integrate with actual ML training pipeline
            # Example: celery_app.send_task('ml.retrain', args=[model_type])

            logger.info(f"Model retraining queued for {model_type}")
            statuses.append(status)

        return statuses

    except Exception as e:
        logger.error(f"Failed to queue model retraining: {str(e)}")
        raise ModelRetrainingError(f"Failed to queue model retraining: {str(e)}")


# ============================================================================
# SERVICE FACTORY
# ============================================================================

class AdminService:
    """
    Main service class that encapsulates all admin functionality.
    Provides a clean interface for routes and avoids circular imports.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def get_all_users(self, *args, **kwargs) -> Tuple[List[UserSummary], int]:
        return get_all_users(*args, **kwargs)

    def get_user(self, *args, **kwargs) -> UserDetail:
        return get_user(*args, **kwargs)

    def suspend_user(self, *args, **kwargs) -> Dict[str, Any]:
        return suspend_user(*args, **kwargs)

    def activate_user(self, *args, **kwargs) -> Dict[str, Any]:
        return activate_user(*args, **kwargs)

    def update_role(self, *args, **kwargs) -> Dict[str, Any]:
        return update_role(*args, **kwargs)

    def get_system_overview(self, *args, **kwargs) -> SystemOverview:
        return get_system_overview(*args, **kwargs)

    def get_activity_logs(self, *args, **kwargs) -> Tuple[List[ActivityLogEntry], int]:
        return get_activity_logs(*args, **kwargs)

    def retrain_models(self, *args, **kwargs) -> List[ModelRetrainingStatus]:
        return retrain_models(*args, **kwargs)


# Singleton instance
_admin_service_instance: Optional[AdminService] = None


def get_admin_service() -> AdminService:
    """
    Get or create the admin service singleton.

    Returns:
        AdminService instance
    """
    global _admin_service_instance
    if _admin_service_instance is None:
        _admin_service_instance = AdminService()
    return _admin_service_instance