"""
Analytics Service Module
Comprehensive analytics and metrics for Prompt Doctor Pro.
Handles user dashboards, usage trends, quality metrics, and system statistics.
Production-ready with MongoDB aggregation pipelines, caching, and error handling.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from collections import defaultdict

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
        activity_logs = db.activity_logs
        activity_logs.create_index([("user_id", 1), ("timestamp", -1)])
        activity_logs.create_index([("feature", 1), ("timestamp", -1)])
        activity_logs.create_index([("timestamp", -1)])
        
        interview_sessions = db.interview_sessions
        interview_sessions.create_index([("user_id", 1), ("created_at", -1)])
        
        _indexes_created = True
        logger.info("Analytics indexes ensured")
    except Exception as e:
        logger.warning(f"Failed to create indexes: {str(e)}")


# ============================================================================
# CUSTOM EXCEPTIONS
# ============================================================================

class AnalyticsError(Exception):
    """Base exception for analytics service."""
    pass


class DashboardMetricsError(AnalyticsError):
    """Raised when dashboard metrics retrieval fails."""
    pass


class PromptAnalyticsError(AnalyticsError):
    """Raised when prompt analytics retrieval fails."""
    pass


class ResumeAnalyticsError(AnalyticsError):
    """Raised when resume analytics retrieval fails."""
    pass


class InterviewAnalyticsError(AnalyticsError):
    """Raised when interview analytics retrieval fails."""
    pass


class UsageTrendsError(AnalyticsError):
    """Raised when usage trends retrieval fails."""
    pass


class ActivityLogError(AnalyticsError):
    """Raised when activity logging fails."""
    pass


class SystemMetricsError(AnalyticsError):
    """Raised when system metrics retrieval fails."""
    pass


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class DashboardMetrics:
    """Comprehensive dashboard metrics for a user."""
    user_id: str
    total_prompts_analyzed: int = 0
    total_prompts_rewritten: int = 0
    total_prompts_generated: int = 0
    total_prompts_compared: int = 0
    total_resumes_analyzed: int = 0
    total_resumes_built: int = 0
    total_interview_sessions: int = 0
    total_interview_questions_answered: int = 0
    average_interview_score: float = 0.0
    total_activities_today: int = 0
    total_activities_this_week: int = 0
    total_activities_this_month: int = 0
    favorite_feature: Optional[str] = None
    streak_days: int = 0
    last_active: Optional[datetime] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        data = asdict(self)
        for key in ['created_at', 'last_active']:
            if data[key] is not None and isinstance(data[key], datetime):
                data[key] = data[key].isoformat()
        return data


@dataclass
class PromptAnalytics:
    """Analytics data for prompt operations."""
    user_id: str
    total_prompts: int = 0
    prompts_by_category: Dict[str, int] = field(default_factory=dict)
    average_prompt_length: Optional[float] = None
    average_quality_score: float = 0.0
    quality_trend: List[Dict[str, Any]] = field(default_factory=list)
    most_used_templates: List[Dict[str, Any]] = field(default_factory=list)
    top_improvement_areas: List[str] = field(default_factory=list)
    weekly_activity: List[Dict[str, Any]] = field(default_factory=list)
    monthly_activity: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ResumeAnalytics:
    """Analytics data for resume operations."""
    user_id: str
    total_resumes_analyzed: int = 0
    total_resumes_built: int = 0
    average_resume_score: float = 0.0
    score_trend: List[Dict[str, Any]] = field(default_factory=list)
    common_issues: List[Dict[str, Any]] = field(default_factory=list)
    top_skills: List[str] = field(default_factory=list)
    resume_build_count: int = 0
    weekly_activity: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class InterviewAnalytics:
    """Analytics data for interview preparation."""
    user_id: str
    total_sessions: int = 0
    total_questions_answered: int = 0
    average_score: float = 0.0
    highest_score: float = 0.0
    lowest_score: float = 0.0
    score_trend: List[Dict[str, Any]] = field(default_factory=list)
    category_performance: Dict[str, float] = field(default_factory=dict)
    strongest_categories: List[str] = field(default_factory=list)
    weakest_categories: List[str] = field(default_factory=list)
    weekly_activity: List[Dict[str, Any]] = field(default_factory=list)
    improvement_rate: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class UsageTrends:
    """System-wide usage trends and statistics."""
    total_users: int = 0
    active_users_today: int = 0
    active_users_this_week: int = 0
    active_users_this_month: int = 0
    total_requests_today: int = 0
    total_requests_this_week: int = 0
    total_requests_this_month: int = 0
    feature_usage: Dict[str, int] = field(default_factory=dict)
    daily_requests: List[Dict[str, Any]] = field(default_factory=list)
    weekly_requests: List[Dict[str, Any]] = field(default_factory=list)
    monthly_requests: List[Dict[str, Any]] = field(default_factory=list)
    peak_usage_hour: Optional[int] = None
    average_response_time: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SystemMetrics:
    """System health and performance metrics."""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    total_users: int = 0
    total_prompts_processed: int = 0
    total_resumes_processed: int = 0
    total_interview_sessions: int = 0
    api_requests_per_minute: Optional[float] = None
    average_response_time_ms: Optional[float] = None
    error_rate: float = 0.0
    groq_api_usage: Dict[str, Any] = field(default_factory=dict)
    database_size_mb: float = 0.0
    uptime_hours: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if isinstance(data['timestamp'], datetime):
            data['timestamp'] = data['timestamp'].isoformat()
        return data


@dataclass
class ActivityLog:
    """Single activity log entry."""
    user_id: str
    activity_type: str
    feature: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    session_id: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if isinstance(data['timestamp'], datetime):
            data['timestamp'] = data['timestamp'].isoformat()
        return data


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _validate_object_id(id_str: str, field_name: str = "id") -> ObjectId:
    """
    Validate and convert string to ObjectId.
    """
    if not id_str or not isinstance(id_str, str):
        raise AnalyticsError(f"{field_name} must be a non-empty string")
    
    try:
        return ObjectId(id_str)
    except InvalidId:
        raise AnalyticsError(f"Invalid {field_name} format: {id_str}")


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
    elif period == 'year':
        start_date = now - timedelta(days=365)
    else:
        start_date = now - timedelta(days=30)
    
    return start_date, end_date


# ============================================================================
# CORE ANALYTICS FUNCTIONS
# ============================================================================

def log_activity(
    user_id: str,
    activity_type: str,
    feature: str,
    details: Optional[Dict[str, Any]] = None,
    session_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
) -> ActivityLog:
    """
    Log a user activity for analytics tracking.
    """
    if not user_id or not isinstance(user_id, str) or not user_id.strip():
        raise ActivityLogError("user_id is required")
    
    if not activity_type or not isinstance(activity_type, str) or not activity_type.strip():
        raise ActivityLogError("activity_type is required")
    
    if not feature or not isinstance(feature, str) or not feature.strip():
        raise ActivityLogError("feature is required")
    
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        activity_logs = db.activity_logs
        
        # Ensure indexes exist (called once per module lifecycle)
        _ensure_indexes(db)
        
        activity = ActivityLog(
            user_id=user_id,
            activity_type=activity_type.strip(),
            feature=feature.strip(),
            details=details or {},
            session_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        activity_data = activity.to_dict()
        activity_data['timestamp'] = datetime.now(timezone.utc)
        
        result = activity_logs.insert_one(activity_data)
        
        if not result.inserted_id:
            raise ActivityLogError("Failed to insert activity log")
        
        logger.info(f"Activity logged: {activity_type} - {feature} for user {user_id}")
        return activity
        
    except AnalyticsError:
        raise
    except Exception as e:
        logger.error(f"Activity logging failed: {str(e)}")
        raise ActivityLogError(f"Failed to log activity: {str(e)}")


def get_dashboard_metrics(user_id: str) -> DashboardMetrics:
    """
    Get comprehensive dashboard metrics for a user.
    """
    if not user_id or not isinstance(user_id, str) or not user_id.strip():
        raise DashboardMetricsError("user_id is required")
    
    try:
        # Validate user_id format for MongoDB ObjectId matching
        user_object_id = _validate_object_id(user_id, "user_id")
        
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        activity_logs = db.activity_logs
        
        # Ensure indexes exist
        _ensure_indexes(db)
        
        # Get date ranges
        today_start, _ = _get_date_range('today')
        week_start, _ = _get_date_range('week')
        month_start, _ = _get_date_range('month')
        
        # Aggregate activity counts using pipeline
        pipeline = [
            {'$match': {'user_id': user_id}},
            {
                '$facet': {
                    'today': [
                        {'$match': {'timestamp': {'$gte': today_start}}},
                        {'$count': 'count'}
                    ],
                    'this_week': [
                        {'$match': {'timestamp': {'$gte': week_start}}},
                        {'$count': 'count'}
                    ],
                    'this_month': [
                        {'$match': {'timestamp': {'$gte': month_start}}},
                        {'$count': 'count'}
                    ],
                    'by_feature': [
                        {
                            '$group': {
                                '_id': '$feature',
                                'count': {'$sum': 1}
                            }
                        },
                        {'$sort': {'count': -1}},
                        {'$limit': 1}
                    ],
                    'by_activity': [
                        {
                            '$group': {
                                '_id': '$activity_type',
                                'count': {'$sum': 1}
                            }
                        }
                    ],
                    'last_active': [
                        {'$sort': {'timestamp': -1}},
                        {'$limit': 1},
                        {'$project': {'timestamp': 1}}
                    ]
                }
            }
        ]
        
        result = list(activity_logs.aggregate(pipeline))
        
        if not result:
            metrics = DashboardMetrics(user_id=user_id)
            logger.info(f"No activity found for user {user_id}, returning empty metrics")
            return metrics
        
        data = result[0]
        
        # Extract counts
        today_count = data['today'][0]['count'] if data['today'] else 0
        week_count = data['this_week'][0]['count'] if data['this_week'] else 0
        month_count = data['this_month'][0]['count'] if data['this_month'] else 0
        
        # Extract favorite feature
        favorite_feature = data['by_feature'][0]['_id'] if data['by_feature'] else None
        
        # Extract activity counts by type
        activity_counts = {}
        for act in data['by_activity']:
            activity_counts[act['_id']] = act['count']
        
        # Get last active timestamp
        last_active = None
        if data['last_active']:
            last_active_ts = data['last_active'][0].get('timestamp')
            if isinstance(last_active_ts, datetime):
                last_active = last_active_ts
        
        # Calculate streak (consecutive days with activity)
        streak_pipeline = [
            {'$match': {'user_id': user_id}},
            {
                '$group': {
                    '_id': {
                        'year': {'$year': '$timestamp'},
                        'month': {'$month': '$timestamp'},
                        'day': {'$dayOfMonth': '$timestamp'}
                    },
                    'date': {'$first': '$timestamp'}
                }
            },
            {'$sort': {'date': -1}}
        ]
        
        daily_activity = list(activity_logs.aggregate(streak_pipeline))
        streak_days = 0
        
        if daily_activity:
            today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
            for i, day in enumerate(daily_activity):
                day_date = day['date'].replace(hour=0, minute=0, second=0, microsecond=0) if isinstance(day['date'], datetime) else today
                expected_date = today - timedelta(days=i)
                if day_date.date() == expected_date.date():
                    streak_days += 1
                else:
                    break
        
        # Get interview analytics using ObjectId for matching
        interview_score = 0.0
        interview_sessions = 0
        interview_questions = 0
        
        try:
            interview_collection = db.interview_sessions
            
            interview_pipeline = [
                {'$match': {'user_id': user_object_id}},
                {
                    '$facet': {
                        'total_sessions': [{'$count': 'count'}],
                        'total_evaluations': [
                            {'$unwind': '$evaluations'},
                            {'$count': 'count'}
                        ],
                        'average_score': [
                            {'$unwind': '$evaluations'},
                            {
                                '$group': {
                                    '_id': None,
                                    'avg_score': {'$avg': '$evaluations.score'}
                                }
                            }
                        ]
                    }
                }
            ]
            
            interview_result = list(interview_collection.aggregate(interview_pipeline))
            if interview_result:
                interview_data = interview_result[0]
                interview_sessions = interview_data['total_sessions'][0]['count'] if interview_data['total_sessions'] else 0
                interview_questions = interview_data['total_evaluations'][0]['count'] if interview_data['total_evaluations'] else 0
                interview_score = round(interview_data['average_score'][0]['avg_score'], 2) if interview_data['average_score'] else 0.0
        except Exception as e:
            logger.warning(f"Could not retrieve interview analytics: {str(e)}")
        
        metrics = DashboardMetrics(
            user_id=user_id,
            total_prompts_analyzed=activity_counts.get('prompt_analyze', 0),
            total_prompts_rewritten=activity_counts.get('prompt_rewrite', 0),
            total_prompts_generated=activity_counts.get('prompt_generate', 0),
            total_prompts_compared=activity_counts.get('prompt_compare', 0),
            total_resumes_analyzed=activity_counts.get('resume_analyze', 0),
            total_resumes_built=activity_counts.get('resume_build', 0),
            total_interview_sessions=interview_sessions,
            total_interview_questions_answered=interview_questions,
            average_interview_score=interview_score,
            total_activities_today=today_count,
            total_activities_this_week=week_count,
            total_activities_this_month=month_count,
            favorite_feature=favorite_feature,
            streak_days=streak_days,
            last_active=last_active
        )
        
        logger.info(f"Dashboard metrics retrieved for user {user_id}")
        return metrics
        
    except AnalyticsError:
        raise
    except Exception as e:
        logger.error(f"Dashboard metrics retrieval failed: {str(e)}")
        raise DashboardMetricsError(f"Failed to retrieve dashboard metrics: {str(e)}")


def get_prompt_analytics(user_id: str, period: str = 'month') -> PromptAnalytics:
    """
    Get prompt usage and quality analytics for a user.
    """
    if not user_id or not isinstance(user_id, str) or not user_id.strip():
        raise PromptAnalyticsError("user_id is required")
    
    if period not in ['week', 'month', 'year']:
        period = 'month'
    
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        activity_logs = db.activity_logs
        
        start_date, end_date = _get_date_range(period)
        
        # Get prompt-related activities
        pipeline = [
            {
                '$match': {
                    'user_id': user_id,
                    'feature': {'$regex': '^prompt'},
                    'timestamp': {'$gte': start_date}
                }
            },
            {
                '$facet': {
                    'total': [{'$count': 'count'}],
                    'by_type': [
                        {
                            '$group': {
                                '_id': '$activity_type',
                                'count': {'$sum': 1}
                            }
                        }
                    ],
                    'by_category': [
                        {
                            '$group': {
                                '_id': '$details.category',
                                'count': {'$sum': 1}
                            }
                        }
                    ],
                    'daily': [
                        {
                            '$group': {
                                '_id': {
                                    'year': {'$year': '$timestamp'},
                                    'month': {'$month': '$timestamp'},
                                    'day': {'$dayOfMonth': '$timestamp'}
                                },
                                'count': {'$sum': 1},
                                'avg_quality': {'$avg': '$details.quality_score'}
                            }
                        },
                        {'$sort': {'_id': 1}}
                    ],
                    'quality_scores': [
                        {'$match': {'details.quality_score': {'$exists': True}}},
                        {
                            '$group': {
                                '_id': None,
                                'avg_score': {'$avg': '$details.quality_score'},
                                'scores': {'$push': '$details.quality_score'}
                            }
                        }
                    ],
                    'templates': [
                        {'$match': {'details.template': {'$exists': True}}},
                        {
                            '$group': {
                                '_id': '$details.template',
                                'count': {'$sum': 1}
                            }
                        },
                        {'$sort': {'count': -1}},
                        {'$limit': 5}
                    ]
                }
            }
        ]
        
        result = list(activity_logs.aggregate(pipeline))
        
        if not result or not result[0]['total']:
            return PromptAnalytics(user_id=user_id)
        
        data = result[0]
        total_prompts = data['total'][0]['count'] if data['total'] else 0
        
        # Build category counts
        prompts_by_category = {}
        for cat in data['by_category']:
            if cat['_id']:
                prompts_by_category[str(cat['_id'])] = cat['count']
        
        # Calculate average quality score
        avg_quality = 0.0
        if data['quality_scores']:
            avg_quality = round(data['quality_scores'][0]['avg_score'], 2)
        
        # Build quality trend
        quality_trend = []
        for day in data['daily']:
            if day['avg_quality']:
                quality_trend.append({
                    'date': f"{day['_id']['year']}-{day['_id']['month']:02d}-{day['_id']['day']:02d}",
                    'score': round(day['avg_quality'], 2),
                    'count': day['count']
                })
        
        # Build weekly activity
        weekly_activity = []
        for day in data['daily']:
            weekly_activity.append({
                'date': f"{day['_id']['year']}-{day['_id']['month']:02d}-{day['_id']['day']:02d}",
                'count': day['count']
            })
        
        # Build monthly activity (aggregate by month)
        monthly_activity = defaultdict(int)
        for day in data['daily']:
            month_key = f"{day['_id']['year']}-{day['_id']['month']:02d}"
            monthly_activity[month_key] += day['count']
        
        monthly_activity_list = [
            {'month': k, 'count': v} for k, v in sorted(monthly_activity.items())
        ]
        
        # Most used templates
        templates = []
        for t in data['templates']:
            templates.append({
                'template': t['_id'],
                'usage_count': t['count']
            })
        
        # Calculate average prompt length from details if available
        avg_length = None
        
        analytics = PromptAnalytics(
            user_id=user_id,
            total_prompts=total_prompts,
            prompts_by_category=prompts_by_category,
            average_prompt_length=avg_length,
            average_quality_score=avg_quality,
            quality_trend=quality_trend,
            most_used_templates=templates,
            top_improvement_areas=[],
            weekly_activity=weekly_activity,
            monthly_activity=monthly_activity_list
        )
        
        logger.info(f"Prompt analytics retrieved for user {user_id}")
        return analytics
        
    except AnalyticsError:
        raise
    except Exception as e:
        logger.error(f"Prompt analytics retrieval failed: {str(e)}")
        raise PromptAnalyticsError(f"Failed to retrieve prompt analytics: {str(e)}")


def get_resume_analytics(user_id: str) -> ResumeAnalytics:
    """
    Get resume analytics for a user.
    """
    if not user_id or not isinstance(user_id, str) or not user_id.strip():
        raise ResumeAnalyticsError("user_id is required")
    
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        activity_logs = db.activity_logs
        
        # Resume-related activities
        pipeline = [
            {
                '$match': {
                    'user_id': user_id,
                    'feature': {'$regex': '^resume'}
                }
            },
            {
                '$facet': {
                    'total_analyzed': [
                        {'$match': {'activity_type': 'resume_analyze'}},
                        {'$count': 'count'}
                    ],
                    'total_built': [
                        {'$match': {'activity_type': 'resume_build'}},
                        {'$count': 'count'}
                    ],
                    'scores': [
                        {'$match': {'details.score': {'$exists': True}}},
                        {
                            '$group': {
                                '_id': None,
                                'avg_score': {'$avg': '$details.score'},
                                'scores': {'$push': '$details.score'}
                            }
                        }
                    ],
                    'issues': [
                        {'$match': {'details.issues': {'$exists': True}}},
                        {'$unwind': '$details.issues'},
                        {
                            '$group': {
                                '_id': '$details.issues',
                                'count': {'$sum': 1}
                            }
                        },
                        {'$sort': {'count': -1}},
                        {'$limit': 5}
                    ],
                    'skills': [
                        {'$match': {'details.skills': {'$exists': True}}},
                        {'$unwind': '$details.skills'},
                        {
                            '$group': {
                                '_id': '$details.skills',
                                'count': {'$sum': 1}
                            }
                        },
                        {'$sort': {'count': -1}},
                        {'$limit': 10}
                    ],
                    'weekly': [
                        {
                            '$group': {
                                '_id': {
                                    'year': {'$year': '$timestamp'},
                                    'month': {'$month': '$timestamp'},
                                    'day': {'$dayOfMonth': '$timestamp'}
                                },
                                'count': {'$sum': 1}
                            }
                        },
                        {'$sort': {'_id': 1}}
                    ]
                }
            }
        ]
        
        result = list(activity_logs.aggregate(pipeline))
        
        if not result:
            return ResumeAnalytics(user_id=user_id)
        
        data = result[0]
        
        total_analyzed = data['total_analyzed'][0]['count'] if data['total_analyzed'] else 0
        total_built = data['total_built'][0]['count'] if data['total_built'] else 0
        
        # Calculate average score
        avg_score = 0.0
        score_trend = []
        if data['scores']:
            avg_score = round(data['scores'][0]['avg_score'], 2)
            scores = data['scores'][0]['scores']
            score_trend = [
                {'attempt': i+1, 'score': round(s, 2)} 
                for i, s in enumerate(scores[-10:])  # Last 10 scores
            ]
        
        # Common issues
        common_issues = []
        for issue in data['issues']:
            common_issues.append({
                'issue': issue['_id'],
                'frequency': issue['count']
            })
        
        # Top skills
        top_skills = [skill['_id'] for skill in data['skills']]
        
        # Weekly activity
        weekly_activity = []
        for day in data['weekly']:
            weekly_activity.append({
                'date': f"{day['_id']['year']}-{day['_id']['month']:02d}-{day['_id']['day']:02d}",
                'count': day['count']
            })
        
        analytics = ResumeAnalytics(
            user_id=user_id,
            total_resumes_analyzed=total_analyzed,
            total_resumes_built=total_built,
            average_resume_score=avg_score,
            score_trend=score_trend,
            common_issues=common_issues,
            top_skills=top_skills,
            resume_build_count=total_built,
            weekly_activity=weekly_activity
        )
        
        logger.info(f"Resume analytics retrieved for user {user_id}")
        return analytics
        
    except AnalyticsError:
        raise
    except Exception as e:
        logger.error(f"Resume analytics retrieval failed: {str(e)}")
        raise ResumeAnalyticsError(f"Failed to retrieve resume analytics: {str(e)}")


def get_interview_analytics(user_id: str) -> InterviewAnalytics:
    """
    Get interview preparation analytics for a user.
    """
    if not user_id or not isinstance(user_id, str) or not user_id.strip():
        raise InterviewAnalyticsError("user_id is required")
    
    try:
        # Validate and convert user_id to ObjectId for MongoDB matching
        user_object_id = _validate_object_id(user_id, "user_id")
        
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        interview_sessions = db.interview_sessions
        
        # Ensure indexes exist
        _ensure_indexes(db)
        
        # Fixed aggregation pipeline - uses $reduce instead of broken $let/$arrayElemAt
        pipeline = [
            {'$match': {'user_id': user_object_id}},
            {
                '$facet': {
                    'total_sessions': [{'$count': 'count'}],
                    'session_stats': [
                        {
                            '$group': {
                                '_id': None,
                                'total_questions': {'$sum': {'$size': {'$ifNull': ['$questions', []]}}},
                                'total_answers': {'$sum': {'$size': {'$ifNull': ['$answers', []]}}}
                            }
                        }
                    ],
                    'score_trend': [
                        {'$sort': {'created_at': 1}},
                        {
                            '$project': {
                                'session_id': 1,
                                'created_at': 1,
                                'eval_scores': {
                                    '$map': {
                                        'input': {'$objectToArray': '$evaluations'},
                                        'as': 'eval',
                                        'in': '$$eval.v.score'
                                    }
                                }
                            }
                        }
                    ],
                    'category_scores': [
                        {'$unwind': '$questions'},
                        {
                            '$project': {
                                'question_id': '$questions.id',
                                'category': '$questions.category',
                                'eval_score': {
                                    '$let': {
                                        'vars': {
                                            'eval_array': {'$objectToArray': '$evaluations'},
                                            'qid': '$questions.id'
                                        },
                                        'in': {
                                            '$reduce': {
                                                'input': '$$eval_array',
                                                'initialValue': 0,
                                                'in': {
                                                    '$cond': {
                                                        'if': {'$eq': ['$$this.k', '$$qid']},
                                                        'then': {'$ifNull': ['$$this.v.score', 0]},
                                                        'else': '$$value'
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        {
                            '$group': {
                                '_id': '$category',
                                'avg_score': {'$avg': '$eval_score'}
                            }
                        }
                    ],
                    'weekly': [
                        {
                            '$group': {
                                '_id': {
                                    'year': {'$year': '$created_at'},
                                    'month': {'$month': '$created_at'},
                                    'day': {'$dayOfMonth': '$created_at'}
                                },
                                'count': {'$sum': 1},
                                'avg_score': {'$avg': '$overall_score'}
                            }
                        },
                        {'$sort': {'_id': 1}}
                    ]
                }
            }
        ]
        
        result = list(interview_sessions.aggregate(pipeline))
        
        if not result or not result[0]['total_sessions']:
            return InterviewAnalytics(user_id=user_id)
        
        data = result[0]
        total_sessions = data['total_sessions'][0]['count'] if data['total_sessions'] else 0
        
        # Calculate statistics from score_trend
        all_scores = []
        total_questions = 0
        
        for session_data in data.get('score_trend', []):
            scores = session_data.get('eval_scores', [])
            if scores:  # Guard against empty evaluations
                all_scores.extend(scores)
                total_questions += len(scores)
        
        avg_score = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0
        highest_score = max(all_scores) if all_scores else 0.0
        lowest_score = min(all_scores) if all_scores else 0.0
        
        # Build score trend with safe date handling
        score_trend = []
        for i, session_data in enumerate(data.get('score_trend', [])):
            scores = session_data.get('eval_scores', [])
            if scores:
                created_at = session_data.get('created_at')
                date_str = None
                if isinstance(created_at, datetime):
                    date_str = created_at.isoformat()
                
                score_trend.append({
                    'session': i + 1,
                    'average_score': round(sum(scores) / len(scores), 2),
                    'date': date_str
                })
        
        # Category performance from proper aggregation
        category_performance = {}
        for cat in data.get('category_scores', []):
            if cat['_id']:
                category_performance[cat['_id']] = round(cat.get('avg_score', 0), 2)
        
        # Determine strongest and weakest categories
        sorted_categories = sorted(category_performance.items(), key=lambda x: x[1], reverse=True)
        strongest = [cat[0] for cat in sorted_categories[:3]]
        weakest = [cat[0] for cat in sorted_categories[-3:]] if len(sorted_categories) > 3 else []
        
        # Weekly activity
        weekly_activity = []
        for day in data.get('weekly', []):
            weekly_activity.append({
                'date': f"{day['_id']['year']}-{day['_id']['month']:02d}-{day['_id']['day']:02d}",
                'sessions': day['count'],
                'average_score': round(day.get('avg_score', 0), 2)
            })
        
        # Calculate improvement rate (comparing first half to second half)
        improvement_rate = 0.0
        if len(score_trend) >= 4:
            mid = len(score_trend) // 2
            first_half = sum(s['average_score'] for s in score_trend[:mid]) / mid if mid > 0 else 0
            second_half = sum(s['average_score'] for s in score_trend[mid:]) / (len(score_trend) - mid) if len(score_trend) > mid else 0
            improvement_rate = round(second_half - first_half, 2)
        
        analytics = InterviewAnalytics(
            user_id=user_id,
            total_sessions=total_sessions,
            total_questions_answered=total_questions,
            average_score=avg_score,
            highest_score=highest_score,
            lowest_score=lowest_score,
            score_trend=score_trend,
            category_performance=category_performance,
            strongest_categories=strongest,
            weakest_categories=weakest,
            weekly_activity=weekly_activity,
            improvement_rate=improvement_rate
        )
        
        logger.info(f"Interview analytics retrieved for user {user_id}")
        return analytics
        
    except AnalyticsError:
        raise
    except Exception as e:
        logger.error(f"Interview analytics retrieval failed: {str(e)}")
        raise InterviewAnalyticsError(f"Failed to retrieve interview analytics: {str(e)}")


def get_usage_trends(period: str = 'month') -> UsageTrends:
    """
    Get system-wide usage trends and statistics.
    """
    if period not in ['week', 'month', 'year']:
        period = 'month'
    
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        activity_logs = db.activity_logs
        users_collection = db.users
        
        start_date, end_date = _get_date_range(period)
        today_start, _ = _get_date_range('today')
        week_start, _ = _get_date_range('week')
        
        # Count total users
        total_users = users_collection.count_documents({})
        
        # Active users counts
        active_users_today = len(activity_logs.distinct('user_id', {'timestamp': {'$gte': today_start}}))
        active_users_week = len(activity_logs.distinct('user_id', {'timestamp': {'$gte': week_start}}))
        active_users_month = len(activity_logs.distinct('user_id', {'timestamp': {'$gte': start_date}}))
        
        # Request counts
        requests_today = activity_logs.count_documents({'timestamp': {'$gte': today_start}})
        requests_week = activity_logs.count_documents({'timestamp': {'$gte': week_start}})
        requests_month = activity_logs.count_documents({'timestamp': {'$gte': start_date}})
        
        # Feature usage breakdown
        feature_pipeline = [
            {'$match': {'timestamp': {'$gte': start_date}}},
            {
                '$group': {
                    '_id': '$feature',
                    'count': {'$sum': 1}
                }
            },
            {'$sort': {'count': -1}}
        ]
        
        feature_results = list(activity_logs.aggregate(feature_pipeline))
        feature_usage = {f['_id']: f['count'] for f in feature_results if f['_id']}
        
        # Daily breakdown with proper user tracking
        daily_pipeline = [
            {'$match': {'timestamp': {'$gte': start_date}}},
            {
                '$group': {
                    '_id': {
                        'year': {'$year': '$timestamp'},
                        'month': {'$month': '$timestamp'},
                        'day': {'$dayOfMonth': '$timestamp'}
                    },
                    'count': {'$sum': 1},
                    'unique_users': {'$addToSet': '$user_id'}
                }
            },
            {'$sort': {'_id': 1}}
        ]
        
        daily_results = list(activity_logs.aggregate(daily_pipeline))
        daily_requests = []
        for day in daily_results:
            daily_requests.append({
                'date': f"{day['_id']['year']}-{day['_id']['month']:02d}-{day['_id']['day']:02d}",
                'requests': day['count'],
                'unique_users': len(day['unique_users'])
            })
        
        # Weekly aggregation
        weekly_requests = []
        if daily_requests:
            current_week = []
            for day in daily_requests:
                current_week.append(day)
                if len(current_week) == 7:
                    weekly_requests.append({
                        'week_start': current_week[0]['date'],
                        'week_end': current_week[-1]['date'],
                        'total_requests': sum(d['requests'] for d in current_week),
                        'unique_users': sum(d['unique_users'] for d in current_week) // len(current_week)
                    })
                    current_week = []
            if current_week:
                weekly_requests.append({
                    'week_start': current_week[0]['date'],
                    'week_end': current_week[-1]['date'],
                    'total_requests': sum(d['requests'] for d in current_week),
                    'unique_users': sum(d['unique_users'] for d in current_week) // len(current_week) if current_week else 0
                })
        
        # Monthly breakdown
        monthly_pipeline = [
            {'$match': {'timestamp': {'$gte': start_date}}},
            {
                '$group': {
                    '_id': {
                        'year': {'$year': '$timestamp'},
                        'month': {'$month': '$timestamp'}
                    },
                    'count': {'$sum': 1},
                    'unique_users': {'$addToSet': '$user_id'}
                }
            },
            {'$sort': {'_id': 1}}
        ]
        
        monthly_results = list(activity_logs.aggregate(monthly_pipeline))
        monthly_requests = []
        for month in monthly_results:
            monthly_requests.append({
                'month': f"{month['_id']['year']}-{month['_id']['month']:02d}",
                'requests': month['count'],
                'unique_users': len(month['unique_users'])
            })
        
        # Calculate peak usage hour from activity logs
        peak_hour_pipeline = [
            {'$match': {'timestamp': {'$gte': start_date}}},
            {
                '$group': {
                    '_id': {'$hour': '$timestamp'},
                    'count': {'$sum': 1}
                }
            },
            {'$sort': {'count': -1}},
            {'$limit': 1}
        ]
        
        peak_result = list(activity_logs.aggregate(peak_hour_pipeline))
        peak_hour = peak_result[0]['_id'] if peak_result else None
        
        # Calculate average response time if tracked in details
        response_time_pipeline = [
            {
                '$match': {
                    'timestamp': {'$gte': start_date},
                    'details.response_time_ms': {'$exists': True}
                }
            },
            {
                '$group': {
                    '_id': None,
                    'avg_response_time': {'$avg': '$details.response_time_ms'}
                }
            }
        ]
        
        response_time_result = list(activity_logs.aggregate(response_time_pipeline))
        avg_response_time = round(response_time_result[0]['avg_response_time'], 2) if response_time_result else None
        
        # Calculate API requests per minute (last hour)
        hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
        recent_requests = activity_logs.count_documents({'timestamp': {'$gte': hour_ago}})
        requests_per_minute = round(recent_requests / 60, 2) if recent_requests > 0 else None
        
        trends = UsageTrends(
            total_users=total_users,
            active_users_today=active_users_today,
            active_users_this_week=active_users_week,
            active_users_this_month=active_users_month,
            total_requests_today=requests_today,
            total_requests_this_week=requests_week,
            total_requests_this_month=requests_month,
            feature_usage=feature_usage,
            daily_requests=daily_requests,
            weekly_requests=weekly_requests,
            monthly_requests=monthly_requests,
            peak_usage_hour=peak_hour,
            average_response_time=avg_response_time
        )
        
        logger.info(f"Usage trends retrieved for period: {period}")
        return trends
        
    except Exception as e:
        logger.error(f"Usage trends retrieval failed: {str(e)}")
        raise UsageTrendsError(f"Failed to retrieve usage trends: {str(e)}")


def get_system_metrics() -> SystemMetrics:
    """
    Get system health and performance metrics.
    """
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        
        # Count totals from various collections
        total_users = db.users.count_documents({})
        total_prompts = db.activity_logs.count_documents({'feature': {'$regex': '^prompt'}})
        total_resumes = db.activity_logs.count_documents({'feature': {'$regex': '^resume'}})
        total_interviews = db.interview_sessions.count_documents({})
        
        # Calculate database size (approximate)
        try:
            db_stats = db.command('dbStats')
            db_size_mb = round(db_stats.get('dataSize', 0) / (1024 * 1024), 2)
        except Exception:
            db_size_mb = 0.0
        
        # Error rate (last 24 hours)
        today_start = datetime.now(timezone.utc) - timedelta(days=1)
        total_recent = db.activity_logs.count_documents({'timestamp': {'$gte': today_start}})
        error_count = db.activity_logs.count_documents({
            'timestamp': {'$gte': today_start},
            'details.error': {'$exists': True}
        })
        
        error_rate = round((error_count / total_recent * 100), 2) if total_recent > 0 else 0.0
        
        # Groq API usage (from activity logs with API calls)
        groq_pipeline = [
            {
                '$match': {
                    'timestamp': {'$gte': today_start},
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
        
        groq_result = list(db.activity_logs.aggregate(groq_pipeline))
        groq_usage = {
            'total_tokens': groq_result[0]['total_tokens'] if groq_result else 0,
            'total_calls': groq_result[0]['total_calls'] if groq_result else 0,
            'avg_tokens_per_call': round(groq_result[0]['avg_tokens_per_call'], 2) if groq_result else 0
        }
        
        metrics = SystemMetrics(
            total_users=total_users,
            total_prompts_processed=total_prompts,
            total_resumes_processed=total_resumes,
            total_interview_sessions=total_interviews,
            api_requests_per_minute=None,
            average_response_time_ms=None,
            error_rate=error_rate,
            groq_api_usage=groq_usage,
            database_size_mb=db_size_mb,
            uptime_hours=None
        )
        
        logger.info("System metrics retrieved successfully")
        return metrics
        
    except Exception as e:
        logger.error(f"System metrics retrieval failed: {str(e)}")
        raise SystemMetricsError(f"Failed to retrieve system metrics: {str(e)}")


# ============================================================================
# SERVICE FACTORY
# ============================================================================

class AnalyticsService:
    """
    Main service class that encapsulates all analytics functionality.
    Provides a clean interface for routes and avoids circular imports.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def log_activity(self, *args, **kwargs) -> ActivityLog:
        return log_activity(*args, **kwargs)

    def get_dashboard_metrics(self, *args, **kwargs) -> DashboardMetrics:
        return get_dashboard_metrics(*args, **kwargs)

    def get_prompt_analytics(self, *args, **kwargs) -> PromptAnalytics:
        return get_prompt_analytics(*args, **kwargs)

    def get_resume_analytics(self, *args, **kwargs) -> ResumeAnalytics:
        return get_resume_analytics(*args, **kwargs)

    def get_interview_analytics(self, *args, **kwargs) -> InterviewAnalytics:
        return get_interview_analytics(*args, **kwargs)

    def get_usage_trends(self, *args, **kwargs) -> UsageTrends:
        return get_usage_trends(*args, **kwargs)

    def get_system_metrics(self, *args, **kwargs) -> SystemMetrics:
        return get_system_metrics(*args, **kwargs)


# Singleton instance
_analytics_service_instance: Optional[AnalyticsService] = None


def get_analytics_service() -> AnalyticsService:
    """
    Get or create the analytics service singleton.

    Returns:
        AnalyticsService instance
    """
    global _analytics_service_instance
    if _analytics_service_instance is None:
        _analytics_service_instance = AnalyticsService()
    return _analytics_service_instance