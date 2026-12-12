"""
Prompt Doctor Pro - Resume Builder Services Module

This module provides production-ready resume creation, management, and
export functionality with MongoDB persistence, ATS-optimized templates,
and multi-format output (PDF, DOCX).

Features:
    1. Create Resume (structured data entry)
    2. Update Resume (partial or full updates with versioning)
    3. Delete Resume (soft/hard delete)
    4. Get Resume (retrieve by ID)
    5. List Resumes (paginated user resumes)
    6. Resume Versioning (automatic version tracking)
    7. ATS-Friendly Templates (optimized layouts)
    8. PDF Export (reportlab generation)
    9. DOCX Export (python-docx generation)
    10. Resume Duplication (clone existing resume)

Methods:
    - create_resume(): Create new resume from structured data
    - update_resume(): Update existing resume with version increment
    - delete_resume(): Remove resume (soft or hard delete)
    - get_resume(): Retrieve single resume by ID
    - list_resumes(): List user's resumes with pagination
    - duplicate_resume(): Clone existing resume with new ID
    - export_pdf(): Generate ATS-optimized PDF
    - export_docx(): Generate editable DOCX

Database Collection:
    - resume_builder (resume documents with version history)

Dependencies:
    - app.extensions (MongoDB via PyMongo)
    - reportlab (PDF generation)
    - python-docx (DOCX generation)

Author: Prompt Doctor Pro Team
"""

import logging
import uuid
import io
import re
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field as dataclass_field
from datetime import datetime, timezone
from enum import Enum

from app.extensions import mongo

# Optional document generation libraries with graceful degradation
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT, TA_CENTER
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    letter = None
    TA_LEFT = TA_CENTER = None

try:
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    PYTHON_DOCX_AVAILABLE = True
except ImportError:
    PYTHON_DOCX_AVAILABLE = False
    Document = None
    Pt = Inches = RGBColor = WD_ALIGN_PARAGRAPH = None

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
# CUSTOM EXCEPTIONS
# =============================================================================

class ResumeBuilderError(Exception):
    """Base exception for resume builder errors."""
    def __init__(self, message: str, code: str = 'BUILDER_ERROR', details: Optional[Dict] = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)


class ResumeNotFoundError(ResumeBuilderError):
    """Raised when a resume does not exist."""
    pass


class UnauthorizedAccessError(ResumeBuilderError):
    """Raised when user attempts to access another user's resume."""
    pass


class ValidationError(ResumeBuilderError):
    """Raised when resume data validation fails."""
    pass


class ExportError(ResumeBuilderError):
    """Raised when document export fails."""
    pass


class DuplicateError(ResumeBuilderError):
    """Raised when resume duplication fails."""
    pass


# =============================================================================
# ENUMERATIONS
# =============================================================================

class ResumeStatus(Enum):
    """Resume lifecycle states."""
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class ExportFormat(Enum):
    """Supported export formats."""
    PDF = "pdf"
    DOCX = "docx"


class TemplateType(Enum):
    """ATS-optimized template types."""
    MODERN = "modern"
    CLASSIC = "classic"
    MINIMAL = "minimal"
    TECHNICAL = "technical"


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class ContactInfo:
    """Contact information section."""
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    portfolio: str = ""
    github: str = ""
    
    def to_dict(self) -> Dict[str, str]:
        return {
            'full_name': self.full_name,
            'email': self.email,
            'phone': self.phone,
            'location': self.location,
            'linkedin': self.linkedin,
            'portfolio': self.portfolio,
            'github': self.github
        }


@dataclass
class ExperienceEntry:
    """Single work experience entry."""
    company: str = ""
    title: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    current: bool = False
    description: List[str] = dataclass_field(default_factory=list)
    achievements: List[str] = dataclass_field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'company': self.company,
            'title': self.title,
            'location': self.location,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'current': self.current,
            'description': self.description,
            'achievements': self.achievements
        }


@dataclass
class EducationEntry:
    """Single education entry."""
    institution: str = ""
    degree: str = ""
    study_field: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    gpa: Optional[str] = None
    honors: List[str] = dataclass_field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'institution': self.institution,
            'degree': self.degree,
            'study_field': self.study_field,
            'location': self.location,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'gpa': self.gpa,
            'honors': self.honors
        }


@dataclass
class ResumeData:
    """Complete resume structured data."""
    contact: ContactInfo = dataclass_field(default_factory=ContactInfo)
    summary: str = ""
    experience: List[ExperienceEntry] = dataclass_field(default_factory=list)
    education: List[EducationEntry] = dataclass_field(default_factory=list)
    skills: List[str] = dataclass_field(default_factory=list)
    certifications: List[str] = dataclass_field(default_factory=list)
    projects: List[Dict[str, Any]] = dataclass_field(default_factory=list)
    languages: List[str] = dataclass_field(default_factory=list)
    interests: List[str] = dataclass_field(default_factory=list)
    publications: List[str] = dataclass_field(default_factory=list)
    references: List[Dict[str, str]] = dataclass_field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'contact': self.contact.to_dict(),
            'summary': self.summary,
            'experience': [e.to_dict() for e in self.experience],
            'education': [e.to_dict() for e in self.education],
            'skills': self.skills,
            'certifications': self.certifications,
            'projects': self.projects,
            'languages': self.languages,
            'interests': self.interests,
            'publications': self.publications,
            'references': self.references
        }


@dataclass
class ResumeVersion:
    """Version metadata for resume history."""
    version: int = 1
    created_at: str = ""
    updated_at: str = ""
    change_summary: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'version': self.version,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'change_summary': self.change_summary
        }


# =============================================================================
# VALIDATION
# =============================================================================

class ResumeValidator:
    """Resume data validation and sanitization utilities."""
    
    EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    PHONE_PATTERN = r'^[\+\d\-\(\)\s]{10,}$'
    
    @classmethod
    def sanitize_text(cls, text: Any) -> str:
        """Sanitize text input to safe string."""
        if not isinstance(text, str):
            return ""
        # Remove potentially dangerous characters but keep basic punctuation
        sanitized = re.sub(r'[^\w\s.,;:!?@#&\-/()\[\]{}]', '', text)
        return sanitized.strip()
    
    @classmethod
    def validate_contact(cls, contact: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate contact information."""
        errors = []
        
        if not contact.get('full_name', '').strip():
            errors.append("Full name is required.")
        
        email = str(contact.get('email', '')).strip()
        if not email:
            errors.append("Email is required.")
        elif not re.match(cls.EMAIL_PATTERN, email):
            errors.append("Invalid email format.")
        
        return len(errors) == 0, errors
    
    @classmethod
    def validate_data(cls, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate complete resume data structure."""
        errors = []
        
        contact = data.get('contact', {})
        valid, contact_errors = cls.validate_contact(contact)
        errors.extend(contact_errors)
        
        experience = data.get('experience', [])
        if not experience:
            errors.append("At least one experience entry is recommended.")
        
        education = data.get('education', [])
        if not education:
            errors.append("At least one education entry is recommended.")
        
        skills = data.get('skills', [])
        if len(skills) < 3:
            errors.append("At least 3 skills are recommended.")
        
        return len(errors) == 0, errors
    
    @classmethod
    def sanitize_nested_list(cls, data_list: List[Any], allowed_keys: List[str]) -> List[Dict[str, Any]]:
        """Sanitize list of dictionaries to allowed keys only."""
        sanitized = []
        for item in data_list:
            if isinstance(item, dict):
                clean = {
                    k: cls.sanitize_text(v) if isinstance(v, str) else v
                    for k, v in item.items()
                    if k in allowed_keys
                }
                sanitized.append(clean)
        return sanitized
    
    @classmethod
    def validate_projects(cls, projects: List[Any]) -> List[Dict[str, Any]]:
        """Validate and sanitize project entries."""
        allowed = ['name', 'description', 'url', 'technologies', 'start_date', 'end_date']
        return cls.sanitize_nested_list(projects, allowed)
    
    @classmethod
    def validate_references(cls, references: List[Any]) -> List[Dict[str, Any]]:
        """Validate and sanitize reference entries."""
        allowed = ['name', 'title', 'company', 'email', 'phone', 'relationship']
        return cls.sanitize_nested_list(references, allowed)


# =============================================================================
# MAIN SERVICE CLASS
# =============================================================================

class ResumeBuilderService:
    """
    Main service orchestrating resume builder operations.
    
    Provides CRUD operations, versioning, template management,
    MongoDB index management, and multi-format export capabilities.
    """
    
    COLLECTION = 'resume_builder'
    MAX_RESUMES_PER_USER = 20
    MAX_TITLE_LENGTH = 100
    
    # ATS section weights for scoring
    ATS_WEIGHTS = {
        'contact': 10,
        'summary': 15,
        'experience': 25,
        'education': 15,
        'skills': 20,
        'certifications': 10,
        'projects': 5
    }
    
    def __init__(self):
        """Initialize resume builder service."""
        pass
    
    def _generate_id(self) -> str:
        """Generate unique UUID string identifier."""
        return str(uuid.uuid4())
    
    def _now(self) -> str:
        """Get current UTC timestamp in ISO format."""
        return datetime.now(timezone.utc).isoformat()
    
    def _validate_user_id(self, user_id: str) -> str:
        """Validate user ID format."""
        if not user_id or not isinstance(user_id, str):
            raise ValidationError(
                "Valid user ID is required.",
                code='INVALID_USER_ID'
            )
        return user_id
    
    def _get_resume_doc(self, resume_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve resume document from MongoDB by UUID string."""
        try:
            return mongo.db[self.COLLECTION].find_one({'_id': resume_id})
        except Exception:
            return None
    
    def _validate_ownership(self, resume: Dict[str, Any], user_id: str):
        """Verify user owns the resume document."""
        if resume.get('user_id') != user_id:
            raise UnauthorizedAccessError(
                "You do not have permission to access this resume.",
                code='UNAUTHORIZED_ACCESS'
            )
    
    def _count_user_resumes(self, user_id: str) -> int:
        """Count active resumes for user."""
        return mongo.db[self.COLLECTION].count_documents({
            'user_id': user_id,
            'status': {'$ne': ResumeStatus.DELETED.value}
        })
    
    def ensure_indexes(self):
        """
        Ensure required MongoDB indexes exist for optimal query performance.
        Call once at application startup.
        """
        try:
            collection = mongo.db[self.COLLECTION]
            collection.create_index('user_id')
            collection.create_index('status')
            collection.create_index('updated_at')
            collection.create_index('is_default')
            collection.create_index([('user_id', 1), ('status', 1)])
            collection.create_index([('user_id', 1), ('updated_at', -1)])
            collection.create_index([('user_id', 1), ('is_default', 1)])
            logger.info("Resume builder indexes ensured")
        except Exception as e:
            logger.warning(f"Index creation failed (may already exist): {str(e)}")
    
    def _calculate_ats_score(self, data: Dict[str, Any]) -> float:
        """
        Calculate ATS score for resume data.
        
        Evaluates completeness and optimization of resume sections.
        Returns score from 0.0 to 100.0.
        """
        score = 0.0
        
        # Contact section (10 points)
        contact = data.get('contact', {})
        if contact.get('email') and contact.get('full_name'):
            score += self.ATS_WEIGHTS['contact']
        
        # Summary (15 points)
        summary = data.get('summary', '').strip()
        if summary:
            summary_len = len(summary.split())
            if 50 <= summary_len <= 200:
                score += self.ATS_WEIGHTS['summary']
            else:
                score += self.ATS_WEIGHTS['summary'] * 0.7
        
        # Experience (25 points)
        experience = data.get('experience', [])
        if experience:
            has_metrics = any(
                re.search(r'\d+%|\d+x|\$\d+', ' '.join(entry.get('description', [])))
                for entry in experience
            )
            if has_metrics:
                score += self.ATS_WEIGHTS['experience']
            else:
                score += self.ATS_WEIGHTS['experience'] * 0.8
        
        # Education (15 points)
        if data.get('education', []):
            score += self.ATS_WEIGHTS['education']
        
        # Skills (20 points)
        skills = data.get('skills', [])
        if len(skills) >= 5:
            score += self.ATS_WEIGHTS['skills']
        elif skills:
            score += self.ATS_WEIGHTS['skills'] * (len(skills) / 5)
        
        # Certifications (10 points)
        if data.get('certifications', []):
            score += self.ATS_WEIGHTS['certifications']
        
        # Projects (5 points)
        if data.get('projects', []):
            score += self.ATS_WEIGHTS['projects']
        
        return round(score, 2)
    
    def _build_resume_data(self, data_dict: Dict[str, Any]) -> ResumeData:
        """Build ResumeData from dictionary with full sanitization."""
        # Sanitize contact
        contact_raw = data_dict.get('contact', {})
        contact = ContactInfo(**{
            k: ResumeValidator.sanitize_text(v)
            for k, v in contact_raw.items()
            if k in ['full_name', 'email', 'phone', 'location', 'linkedin', 'portfolio', 'github']
        })
        
        # Sanitize experience
        experience = []
        for entry in data_dict.get('experience', []):
            if isinstance(entry, dict):
                exp = ExperienceEntry(**{
                    k: ResumeValidator.sanitize_text(v) if isinstance(v, str) else v
                    for k, v in entry.items()
                    if k in ['company', 'title', 'location', 'start_date', 'end_date', 'current', 'description', 'achievements']
                })
                experience.append(exp)
        
        # Sanitize education
        education = []
        for entry in data_dict.get('education', []):
            if isinstance(entry, dict):
                edu = EducationEntry(**{
                    k: ResumeValidator.sanitize_text(v) if isinstance(v, str) else v
                    for k, v in entry.items()
                    if k in ['institution', 'degree', 'study_field', 'location', 'start_date', 'end_date', 'gpa', 'honors']
                })
                education.append(edu)
        
        # Sanitize nested structures
        projects = ResumeValidator.validate_projects(data_dict.get('projects', []))
        references = ResumeValidator.validate_references(data_dict.get('references', []))
        
        return ResumeData(
            contact=contact,
            summary=ResumeValidator.sanitize_text(data_dict.get('summary', '')),
            experience=experience,
            education=education,
            skills=[ResumeValidator.sanitize_text(s) for s in data_dict.get('skills', [])],
            certifications=[ResumeValidator.sanitize_text(c) for c in data_dict.get('certifications', [])],
            projects=projects,
            languages=[ResumeValidator.sanitize_text(l) for l in data_dict.get('languages', [])],
            interests=[ResumeValidator.sanitize_text(i) for i in data_dict.get('interests', [])],
            publications=[ResumeValidator.sanitize_text(p) for p in data_dict.get('publications', [])],
            references=references
        )
    
    # =============================================================================
    # CRUD OPERATIONS
    # =============================================================================
    
    def create_resume(
        self,
        user_id: str,
        title: str,
        data: Dict[str, Any],
        template: str = "modern",
        tags: Optional[List[str]] = None,
        is_default: bool = False
    ) -> Dict[str, Any]:
        """
        Create a new resume document.
        
        Args:
            user_id: MongoDB user ID
            title: Resume title
            data: Structured resume data
            template: Template type (modern, classic, minimal, technical)
            tags: Optional tags for organization
            is_default: Whether this is the default resume
        
        Returns:
            dict: Created resume metadata
        
        Raises:
            ValidationError: If data is invalid
            ResumeBuilderError: If limit reached or creation fails
        """
        user_id = self._validate_user_id(user_id)
        
        # Validate title
        title = ResumeValidator.sanitize_text(title)
        if not title:
            raise ValidationError("Resume title is required.", code='MISSING_TITLE')
        if len(title) > self.MAX_TITLE_LENGTH:
            raise ValidationError(
                f"Title exceeds maximum length of {self.MAX_TITLE_LENGTH} characters.",
                code='TITLE_TOO_LONG'
            )
        
        # Validate template
        template = template.lower().strip()
        valid_templates = [t.value for t in TemplateType]
        if template not in valid_templates:
            raise ValidationError(
                f"Invalid template '{template}'. Valid: {', '.join(valid_templates)}",
                code='INVALID_TEMPLATE'
            )
        
        # Check resume limit
        current_count = self._count_user_resumes(user_id)
        if current_count >= self.MAX_RESUMES_PER_USER:
            raise ResumeBuilderError(
                f"Maximum {self.MAX_RESUMES_PER_USER} resumes allowed. "
                "Delete or archive existing resumes.",
                code='RESUME_LIMIT_REACHED'
            )
        
        # Validate data
        valid, errors = ResumeValidator.validate_data(data)
        if not valid:
            raise ValidationError(
                f"Validation failed: {'; '.join(errors)}",
                code='VALIDATION_FAILED',
                details={'errors': errors}
            )
        
        # Build document
        resume_id = self._generate_id()
        now = self._now()
        
        resume_data = self._build_resume_data(data)
        ats_score = self._calculate_ats_score(data)
        
        # Unset previous default if this is default
        if is_default:
            mongo.db[self.COLLECTION].update_many(
                {'user_id': user_id, 'is_default': True},
                {'$set': {'is_default': False}}
            )
        
        document = {
            '_id': resume_id,
            'user_id': user_id,
            'title': title,
            'status': ResumeStatus.ACTIVE.value,
            'template': template,
            'data': resume_data.to_dict(),
            'version': {
                'version': 1,
                'created_at': now,
                'updated_at': now,
                'change_summary': 'Initial creation'
            },
            'tags': [ResumeValidator.sanitize_text(t) for t in (tags or [])],
            'is_default': is_default,
            'ats_score': ats_score,
            'created_at': now,
            'updated_at': now
        }
        
        try:
            mongo.db[self.COLLECTION].insert_one(document)
            
            logger.info(f"Created resume: id={resume_id}, user={user_id}, title={title}")
            
            return {
                'success': True,
                'resume': {
                    'id': resume_id,
                    'title': title,
                    'template': template,
                    'version': 1,
                    'ats_score': ats_score,
                    'created_at': now
                }
            }
        
        except Exception as e:
            logger.error(f"Create failed: {str(e)}")
            raise ResumeBuilderError(
                f"Failed to create resume: {str(e)}",
                code='CREATE_FAILED'
            ) from e
    
    def update_resume(
        self,
        user_id: str,
        resume_id: str,
        updates: Dict[str, Any],
        change_summary: str = ""
    ) -> Dict[str, Any]:
        """
        Update existing resume with version increment.
        
        Args:
            user_id: Requesting user ID
            resume_id: Resume UUID string
            updates: Partial or full data updates
            change_summary: Description of changes
        
        Returns:
            dict: Updated resume metadata
        
        Raises:
            ResumeNotFoundError: If resume doesn't exist
            UnauthorizedAccessError: If user doesn't own resume
            ValidationError: If updates are invalid
        """
        user_id = self._validate_user_id(user_id)
        
        resume = self._get_resume_doc(resume_id)
        if not resume:
            raise ResumeNotFoundError(
                f"Resume '{resume_id}' not found.",
                code='RESUME_NOT_FOUND'
            )
        
        self._validate_ownership(resume, user_id)
        
        if resume['status'] != ResumeStatus.ACTIVE.value:
            raise ResumeBuilderError(
                "Cannot update inactive resume.",
                code='RESUME_INACTIVE'
            )
        
        now = self._now()
        update_fields = {'updated_at': now}
        
        # Update title if provided
        if 'title' in updates:
            new_title = ResumeValidator.sanitize_text(updates['title'])
            if new_title:
                if len(new_title) > self.MAX_TITLE_LENGTH:
                    raise ValidationError(
                        f"Title exceeds {self.MAX_TITLE_LENGTH} characters.",
                        code='TITLE_TOO_LONG'
                    )
                update_fields['title'] = new_title
        
        # Update template if provided
        if 'template' in updates:
            template = updates['template'].lower().strip()
            valid_templates = [t.value for t in TemplateType]
            if template not in valid_templates:
                raise ValidationError(
                    f"Invalid template. Valid: {', '.join(valid_templates)}",
                    code='INVALID_TEMPLATE'
                )
            update_fields['template'] = template
        
        # Update data if provided
        if 'data' in updates:
            existing_data = resume.get('data', {})
            new_data = {**existing_data, **updates['data']}
            
            valid, errors = ResumeValidator.validate_data(new_data)
            if not valid:
                raise ValidationError(
                    f"Validation failed: {'; '.join(errors)}",
                    code='VALIDATION_FAILED',
                    details={'errors': errors}
                )
            
            update_fields['data'] = self._build_resume_data(new_data).to_dict()
            update_fields['ats_score'] = self._calculate_ats_score(new_data)
        
        # Update tags if provided
        if 'tags' in updates:
            update_fields['tags'] = [ResumeValidator.sanitize_text(t) for t in updates['tags']]
        
        # Handle default flag
        if 'is_default' in updates and updates['is_default']:
            mongo.db[self.COLLECTION].update_many(
                {'user_id': user_id, 'is_default': True},
                {'$set': {'is_default': False}}
            )
            update_fields['is_default'] = True
        
        # Increment version
        current_version = resume.get('version', {}).get('version', 1)
        new_version = current_version + 1
        update_fields['version'] = {
            'version': new_version,
            'created_at': resume.get('version', {}).get('created_at', now),
            'updated_at': now,
            'change_summary': change_summary or 'General update'
        }
        
        try:
            mongo.db[self.COLLECTION].update_one(
                {'_id': resume_id},
                {'$set': update_fields}
            )
            
            logger.info(f"Updated resume: id={resume_id}, version={new_version}")
            
            return {
                'success': True,
                'resume': {
                    'id': resume_id,
                    'title': update_fields.get('title', resume['title']),
                    'version': new_version,
                    'updated_at': now,
                    'ats_score': update_fields.get('ats_score', resume.get('ats_score'))
                }
            }
        
        except Exception as e:
            logger.error(f"Update failed: {str(e)}")
            raise ResumeBuilderError(
                f"Failed to update resume: {str(e)}",
                code='UPDATE_FAILED'
            ) from e
    
    def get_resume(self, user_id: str, resume_id: str) -> Dict[str, Any]:
        """
        Retrieve a single resume by ID.
        
        Args:
            user_id: Requesting user ID
            resume_id: Resume UUID string
        
        Returns:
            dict: Complete resume document
        
        Raises:
            ResumeNotFoundError: If resume doesn't exist
            UnauthorizedAccessError: If user doesn't own resume
        """
        user_id = self._validate_user_id(user_id)
        
        resume = self._get_resume_doc(resume_id)
        if not resume:
            raise ResumeNotFoundError(
                f"Resume '{resume_id}' not found.",
                code='RESUME_NOT_FOUND'
            )
        
        self._validate_ownership(resume, user_id)
        
        return {
            'success': True,
            'resume': {
                'id': resume['_id'],
                'user_id': resume['user_id'],
                'title': resume['title'],
                'status': resume['status'],
                'template': resume['template'],
                'data': resume.get('data', {}),
                'version': resume.get('version', {}),
                'tags': resume.get('tags', []),
                'is_default': resume.get('is_default', False),
                'ats_score': resume.get('ats_score'),
                'created_at': resume.get('created_at'),
                'updated_at': resume.get('updated_at')
            }
        }
    
    def list_resumes(
        self,
        user_id: str,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        List user's resumes with pagination.
        
        Args:
            user_id: Requesting user ID
            status: Optional status filter
            limit: Maximum results per page
            offset: Pagination offset
        
        Returns:
            dict: Paginated resume list
        """
        user_id = self._validate_user_id(user_id)
        
        limit = min(max(1, limit), 50)
        offset = max(0, offset)
        
        query = {'user_id': user_id}
        if status:
            query['status'] = status
        else:
            query['status'] = {'$ne': ResumeStatus.DELETED.value}
        
        total = mongo.db[self.COLLECTION].count_documents(query)
        
        resumes = mongo.db[self.COLLECTION].find(
            query
        ).sort('updated_at', -1).skip(offset).limit(limit)
        
        results = []
        for resume in resumes:
            results.append({
                'id': resume['_id'],
                'title': resume['title'],
                'status': resume['status'],
                'template': resume['template'],
                'version': resume.get('version', {}).get('version', 1),
                'ats_score': resume.get('ats_score'),
                'tags': resume.get('tags', []),
                'is_default': resume.get('is_default', False),
                'created_at': resume.get('created_at'),
                'updated_at': resume.get('updated_at')
            })
        
        return {
            'success': True,
            'resumes': results,
            'pagination': {
                'total': total,
                'limit': limit,
                'offset': offset,
                'has_more': (offset + len(results)) < total
            }
        }
    
    def delete_resume(
        self,
        user_id: str,
        resume_id: str,
        hard_delete: bool = False
    ) -> Dict[str, Any]:
        """
        Delete a resume (soft or hard delete).
        
        Args:
            user_id: Requesting user ID
            resume_id: Resume UUID string
            hard_delete: Whether to permanently delete
        
        Returns:
            dict: Deletion confirmation
        
        Raises:
            ResumeNotFoundError: If resume doesn't exist
            UnauthorizedAccessError: If user doesn't own resume
        """
        user_id = self._validate_user_id(user_id)
        
        resume = self._get_resume_doc(resume_id)
        if not resume:
            raise ResumeNotFoundError(
                f"Resume '{resume_id}' not found.",
                code='RESUME_NOT_FOUND'
            )
        
        self._validate_ownership(resume, user_id)
        
        try:
            if hard_delete:
                mongo.db[self.COLLECTION].delete_one({'_id': resume_id})
                logger.info(f"Hard deleted resume: id={resume_id}")
                return {
                    'success': True,
                    'deleted': True,
                    'resume_id': resume_id,
                    'method': 'hard_delete'
                }
            else:
                now = self._now()
                mongo.db[self.COLLECTION].update_one(
                    {'_id': resume_id},
                    {'$set': {
                        'status': ResumeStatus.DELETED.value,
                        'updated_at': now
                    }}
                )
                logger.info(f"Soft deleted resume: id={resume_id}")
                return {
                    'success': True,
                    'deleted': True,
                    'resume_id': resume_id,
                    'method': 'soft_delete',
                    'updated_at': now
                }
        
        except Exception as e:
            logger.error(f"Delete failed: {str(e)}")
            raise ResumeBuilderError(
                f"Failed to delete resume: {str(e)}",
                code='DELETE_FAILED'
            ) from e
    
    def duplicate_resume(
        self,
        user_id: str,
        resume_id: str,
        new_title: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Duplicate an existing resume with new ID.
        
        Args:
            user_id: Requesting user ID
            resume_id: Source resume UUID string
            new_title: Optional new title (defaults to "Copy of ...")
        
        Returns:
            dict: Duplicated resume metadata
        
        Raises:
            ResumeNotFoundError: If source doesn't exist
            DuplicateError: If duplication fails
        """
        user_id = self._validate_user_id(user_id)
        
        source = self._get_resume_doc(resume_id)
        if not source:
            raise ResumeNotFoundError(
                f"Source resume '{resume_id}' not found.",
                code='RESUME_NOT_FOUND'
            )
        
        self._validate_ownership(source, user_id)
        
        # Check limit
        current_count = self._count_user_resumes(user_id)
        if current_count >= self.MAX_RESUMES_PER_USER:
            raise ResumeBuilderError(
                f"Maximum {self.MAX_RESUMES_PER_USER} resumes allowed.",
                code='RESUME_LIMIT_REACHED'
            )
        
        new_id = self._generate_id()
        now = self._now()
        
        title = new_title or f"Copy of {source['title']}"
        if len(title) > self.MAX_TITLE_LENGTH:
            title = title[:self.MAX_TITLE_LENGTH]
        
        document = {
            '_id': new_id,
            'user_id': user_id,
            'title': title,
            'status': ResumeStatus.ACTIVE.value,
            'template': source.get('template', 'modern'),
            'data': source.get('data', {}),
            'version': {
                'version': 1,
                'created_at': now,
                'updated_at': now,
                'change_summary': f"Duplicated from {resume_id}"
            },
            'tags': source.get('tags', []),
            'is_default': False,
            'ats_score': source.get('ats_score'),
            'created_at': now,
            'updated_at': now
        }
        
        try:
            mongo.db[self.COLLECTION].insert_one(document)
            
            logger.info(f"Duplicated resume: new_id={new_id}, source={resume_id}")
            
            return {
                'success': True,
                'resume': {
                    'id': new_id,
                    'title': title,
                    'source_id': resume_id,
                    'version': 1,
                    'created_at': now
                }
            }
        
        except Exception as e:
            logger.error(f"Duplicate failed: {str(e)}")
            raise DuplicateError(
                f"Failed to duplicate resume: {str(e)}",
                code='DUPLICATE_FAILED'
            ) from e
    
    # =============================================================================
    # EXPORT OPERATIONS
    # =============================================================================
    
    def export_pdf(self, user_id: str, resume_id: str) -> Dict[str, Any]:
        """
        Generate ATS-optimized PDF from resume data.
        
        Returns Flask send_file compatible buffer.
        
        Args:
            user_id: Requesting user ID
            resume_id: Resume UUID string
        
        Returns:
            dict: PDF buffer and metadata
        
        Raises:
            ExportError: If PDF generation fails
            ResumeNotFoundError: If resume doesn't exist
        """
        if not REPORTLAB_AVAILABLE:
            raise ExportError(
                "PDF generation not available. Install reportlab.",
                code='PDF_LIBRARY_MISSING'
            )
        
        user_id = self._validate_user_id(user_id)
        
        resume = self._get_resume_doc(resume_id)
        if not resume:
            raise ResumeNotFoundError(
                f"Resume '{resume_id}' not found.",
                code='RESUME_NOT_FOUND'
            )
        
        self._validate_ownership(resume, user_id)
        
        data = resume.get('data', {})
        contact = data.get('contact', {})
        template = resume.get('template', 'modern')
        
        try:
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer,
                pagesize=letter,
                rightMargin=0.6*inch,
                leftMargin=0.6*inch,
                topMargin=0.6*inch,
                bottomMargin=0.6*inch
            )
            
            styles = getSampleStyleSheet()
            
            # Template-based styles
            if template == 'modern':
                name_style = ParagraphStyle(
                    'ModernName',
                    parent=styles['Heading1'],
                    fontSize=24,
                    textColor=colors.HexColor('#1a1a2e'),
                    spaceAfter=12,
                    alignment=TA_LEFT
                )
                section_style = ParagraphStyle(
                    'ModernSection',
                    parent=styles['Heading2'],
                    fontSize=14,
                    textColor=colors.HexColor('#16213e'),
                    spaceAfter=8,
                    spaceBefore=12,
                    borderWidth=1,
                    borderColor=colors.HexColor('#e94560'),
                    borderPadding=5
                )
            else:
                name_style = ParagraphStyle(
                    'ClassicName',
                    parent=styles['Heading1'],
                    fontSize=20,
                    alignment=TA_CENTER
                )
                section_style = ParagraphStyle(
                    'ClassicSection',
                    parent=styles['Heading2'],
                    fontSize=12,
                    spaceAfter=6,
                    spaceBefore=10
                )
            
            body_style = ParagraphStyle(
                'Body',
                parent=styles['BodyText'],
                fontSize=10,
                leading=14
            )
            
            # Build document elements
            elements = []
            
            # Name and contact
            elements.append(Paragraph(contact.get('full_name', ''), name_style))
            elements.append(Spacer(1, 6))
            
            contact_line = []
            if contact.get('email'):
                contact_line.append(contact['email'])
            if contact.get('phone'):
                contact_line.append(contact['phone'])
            if contact.get('linkedin'):
                contact_line.append(contact['linkedin'])
            if contact.get('location'):
                contact_line.append(contact['location'])
            
            if contact_line:
                elements.append(Paragraph(' | '.join(contact_line), body_style))
                elements.append(Spacer(1, 12))
            
            # Summary
            summary = data.get('summary', '')
            if summary:
                elements.append(Paragraph('PROFESSIONAL SUMMARY', section_style))
                elements.append(Paragraph(summary, body_style))
                elements.append(Spacer(1, 6))
            
            # Experience
            experience = data.get('experience', [])
            if experience:
                elements.append(Paragraph('EXPERIENCE', section_style))
                for entry in experience:
                    title_text = f"<b>{entry.get('title', '')}</b> | {entry.get('company', '')}"
                    elements.append(Paragraph(title_text, body_style))
                    
                    date_text = f"{entry.get('start_date', '')} - {entry.get('end_date', 'Present') if not entry.get('current') else 'Present'}"
                    elements.append(Paragraph(f"<i>{date_text}</i>", body_style))
                    
                    for desc in entry.get('description', []):
                        elements.append(Paragraph(f"• {desc}", body_style))
                    
                    for achievement in entry.get('achievements', []):
                        elements.append(Paragraph(f"★ {achievement}", body_style))
                    
                    elements.append(Spacer(1, 6))
            
            # Education
            education = data.get('education', [])
            if education:
                elements.append(Paragraph('EDUCATION', section_style))
                for entry in education:
                    edu_text = f"<b>{entry.get('degree', '')}</b> | {entry.get('institution', '')}"
                    elements.append(Paragraph(edu_text, body_style))
                    date_text = f"{entry.get('start_date', '')} - {entry.get('end_date', '')}"
                    elements.append(Paragraph(f"<i>{date_text}</i>", body_style))
                    if entry.get('gpa'):
                        elements.append(Paragraph(f"GPA: {entry['gpa']}", body_style))
                    elements.append(Spacer(1, 4))
            
            # Skills
            skills = data.get('skills', [])
            if skills:
                elements.append(Paragraph('SKILLS', section_style))
                elements.append(Paragraph(', '.join(skills), body_style))
                elements.append(Spacer(1, 6))
            
            # Certifications
            certifications = data.get('certifications', [])
            if certifications:
                elements.append(Paragraph('CERTIFICATIONS', section_style))
                for cert in certifications:
                    elements.append(Paragraph(f"• {cert}", body_style))
                elements.append(Spacer(1, 6))
            
            # Projects
            projects = data.get('projects', [])
            if projects:
                elements.append(Paragraph('PROJECTS', section_style))
                for project in projects:
                    name = project.get('name', '')
                    desc = project.get('description', '')
                    elements.append(Paragraph(f"<b>{name}</b>: {desc}", body_style))
                elements.append(Spacer(1, 6))
            
            # Build PDF
            doc.build(elements)
            pdf_bytes = buffer.getvalue()
            buffer.close()
            
            # Return Flask-compatible buffer
            file_buffer = io.BytesIO(pdf_bytes)
            
            logger.info(f"PDF exported: resume={resume_id}, size={len(pdf_bytes)} bytes")
            
            return {
                'success': True,
                'file_name': f"{contact.get('full_name', 'resume').replace(' ', '_')}_resume.pdf",
                'content_type': 'application/pdf',
                'file_size': len(pdf_bytes),
                'file_buffer': file_buffer,
                'extension': 'pdf'
            }
        
        except Exception as e:
            logger.error(f"PDF export failed: {str(e)}")
            raise ExportError(
                f"PDF generation failed: {str(e)}",
                code='PDF_EXPORT_FAILED',
                details={'error_type': type(e).__name__}
            ) from e
    
    def export_docx(self, user_id: str, resume_id: str) -> Dict[str, Any]:
        """
        Generate editable DOCX from resume data.
        
        Returns Flask send_file compatible buffer.
        
        Args:
            user_id: Requesting user ID
            resume_id: Resume UUID string
        
        Returns:
            dict: DOCX buffer and metadata
        
        Raises:
            ExportError: If DOCX generation fails
            ResumeNotFoundError: If resume doesn't exist
        """
        if not PYTHON_DOCX_AVAILABLE:
            raise ExportError(
                "DOCX generation not available. Install python-docx.",
                code='DOCX_LIBRARY_MISSING'
            )
        
        user_id = self._validate_user_id(user_id)
        
        resume = self._get_resume_doc(resume_id)
        if not resume:
            raise ResumeNotFoundError(
                f"Resume '{resume_id}' not found.",
                code='RESUME_NOT_FOUND'
            )
        
        self._validate_ownership(resume, user_id)
        
        data = resume.get('data', {})
        contact = data.get('contact', {})
        template = resume.get('template', 'modern')
        
        try:
            doc = Document()
            
            # Set margins
            for section in doc.sections:
                section.top_margin = Inches(0.6)
                section.bottom_margin = Inches(0.6)
                section.left_margin = Inches(0.6)
                section.right_margin = Inches(0.6)
            
            # Name
            name = doc.add_heading(contact.get('full_name', ''), level=0)
            if template == 'modern':
                name.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for run in name.runs:
                    run.font.color.rgb = RGBColor(26, 26, 46)
                    run.font.size = Pt(24)
            else:
                name.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Contact info
            contact_para = doc.add_paragraph()
            contact_parts = []
            if contact.get('email'):
                contact_parts.append(contact['email'])
            if contact.get('phone'):
                contact_parts.append(contact['phone'])
            if contact.get('linkedin'):
                contact_parts.append(contact['linkedin'])
            if contact.get('location'):
                contact_parts.append(contact['location'])
            
            if contact_parts:
                contact_para.add_run(' | '.join(contact_parts))
                contact_para.alignment = WD_ALIGN_PARAGRAPH.CENTER if template != 'modern' else WD_ALIGN_PARAGRAPH.LEFT
            
            doc.add_paragraph()
            
            # Summary
            summary = data.get('summary', '')
            if summary:
                heading = doc.add_heading('PROFESSIONAL SUMMARY', level=1)
                if template == 'modern':
                    for run in heading.runs:
                        run.font.color.rgb = RGBColor(22, 33, 62)
                        run.font.size = Pt(14)
                doc.add_paragraph(summary)
                doc.add_paragraph()
            
            # Experience
            experience = data.get('experience', [])
            if experience:
                heading = doc.add_heading('EXPERIENCE', level=1)
                if template == 'modern':
                    for run in heading.runs:
                        run.font.color.rgb = RGBColor(22, 33, 62)
                        run.font.size = Pt(14)
                
                for entry in experience:
                    title_para = doc.add_paragraph()
                    title_run = title_para.add_run(f"{entry.get('title', '')} | {entry.get('company', '')}")
                    title_run.bold = True
                    
                    date_para = doc.add_paragraph()
                    date_run = date_para.add_run(
                        f"{entry.get('start_date', '')} - "
                        f"{'Present' if entry.get('current') else entry.get('end_date', '')}"
                    )
                    date_run.italic = True
                    
                    for desc in entry.get('description', []):
                        doc.add_paragraph(desc, style='List Bullet')
                    
                    for achievement in entry.get('achievements', []):
                        p = doc.add_paragraph(achievement, style='List Bullet')
                        p.runs[0].font.color.rgb = RGBColor(233, 69, 96)
                    
                    doc.add_paragraph()
            
            # Education
            education = data.get('education', [])
            if education:
                heading = doc.add_heading('EDUCATION', level=1)
                if template == 'modern':
                    for run in heading.runs:
                        run.font.color.rgb = RGBColor(22, 33, 62)
                        run.font.size = Pt(14)
                
                for entry in education:
                    title_para = doc.add_paragraph()
                    title_run = title_para.add_run(
                        f"{entry.get('degree', '')} | {entry.get('institution', '')}"
                    )
                    title_run.bold = True
                    
                    date_para = doc.add_paragraph()
                    date_run = date_para.add_run(
                        f"{entry.get('start_date', '')} - {entry.get('end_date', '')}"
                    )
                    date_run.italic = True
                    
                    if entry.get('gpa'):
                        doc.add_paragraph(f"GPA: {entry['gpa']}")
                    
                    doc.add_paragraph()
            
            # Skills
            skills = data.get('skills', [])
            if skills:
                heading = doc.add_heading('SKILLS', level=1)
                if template == 'modern':
                    for run in heading.runs:
                        run.font.color.rgb = RGBColor(22, 33, 62)
                        run.font.size = Pt(14)
                doc.add_paragraph(', '.join(skills))
                doc.add_paragraph()
            
            # Certifications
            certifications = data.get('certifications', [])
            if certifications:
                heading = doc.add_heading('CERTIFICATIONS', level=1)
                if template == 'modern':
                    for run in heading.runs:
                        run.font.color.rgb = RGBColor(22, 33, 62)
                        run.font.size = Pt(14)
                for cert in certifications:
                    doc.add_paragraph(cert, style='List Bullet')
                doc.add_paragraph()
            
            # Save to buffer
            buffer = io.BytesIO()
            doc.save(buffer)
            docx_bytes = buffer.getvalue()
            buffer.close()
            
            # Return Flask-compatible buffer
            file_buffer = io.BytesIO(docx_bytes)
            
            logger.info(f"DOCX exported: resume={resume_id}, size={len(docx_bytes)} bytes")
            
            return {
                'success': True,
                'file_name': f"{contact.get('full_name', 'resume').replace(' ', '_')}_resume.docx",
                'content_type': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'file_size': len(docx_bytes),
                'file_buffer': file_buffer,
                'extension': 'docx'
            }
        
        except Exception as e:
            logger.error(f"DOCX export failed: {str(e)}")
            raise ExportError(
                f"DOCX generation failed: {str(e)}",
                code='DOCX_EXPORT_FAILED',
                details={'error_type': type(e).__name__}
            ) from e


# =============================================================================
# MODULE-LEVEL SERVICE INSTANCE (Singleton Pattern with Index Management)
# =============================================================================

_builder_service_instance: Optional[ResumeBuilderService] = None


def get_builder_service() -> ResumeBuilderService:
    """
    Retrieve or initialize the singleton ResumeBuilderService instance.
    Ensures MongoDB indexes on first initialization.
    
    Returns:
        ResumeBuilderService: Singleton service instance
    """
    global _builder_service_instance
    
    if _builder_service_instance is None:
        _builder_service_instance = ResumeBuilderService()
        _builder_service_instance.ensure_indexes()
        logger.info("ResumeBuilderService singleton instance created with indexes")
    
    return _builder_service_instance

def get_service():
    """
    Compatibility wrapper for routes.py
    """
    return get_builder_service()

def reset_builder_service():
    """
    Reset the singleton service instance.
    
    Useful for testing or when configuration changes require re-initialization.
    """
    global _builder_service_instance
    _builder_service_instance = None
    logger.info("ResumeBuilderService singleton instance reset")