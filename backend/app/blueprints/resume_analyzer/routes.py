"""
Prompt Doctor Pro - Resume Analyzer Routes Module (API v1)

This module defines HTTP endpoints for resume intelligence operations:
document upload and parsing, comprehensive analysis, job description matching,
ATS scoring, skill extraction, and analysis history management.

All routes are prefixed with /api/v1/resume as part of the API versioning strategy.
All endpoints require JWT authentication for secure access.

Endpoints:
    POST   /api/v1/resume/analyze          - Upload and analyze resume
    POST   /api/v1/resume/match-job        - Match resume against job description
    POST   /api/v1/resume/ats-score        - Calculate ATS compatibility score
    POST   /api/v1/resume/extract-skills    - Extract skills from resume
    GET    /api/v1/resume/history           - List analysis history
    GET    /api/v1/resume/history/<id>      - Get specific analysis record
    DELETE /api/v1/resume/history/<id>      - Delete analysis record

Authentication:
    All endpoints require a valid JWT access token in the Authorization header.
    Format: Bearer <access_token>

File Upload:
    The /analyze endpoint accepts multipart/form-data with:
    - file: Resume file (PDF, DOCX, TXT)
    - job_description: Optional text for job matching

Response Format:
    {
        "success": true|false,
        "data": { ... } | null,
        "error": { "code": "...", "message": "...", "details": {} } | null,
        "meta": {
            "timestamp": "2026-06-10T21:40:00+00:00",
            "request_id": "abc12345"
        }
    }

Author: Prompt Doctor Pro Team
"""

import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import mongo
from app.blueprints.resume_analyzer.services import (
    get_analyzer_service,
    ResumeAnalyzerService,
    ResumeAnalyzerError,
    ParseError,
    UnsupportedFormatError,
    MissingDataError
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

resume_analyzer_bp = Blueprint(
    'resume_analyzer',
    __name__,
    url_prefix='/api/v1/resume'
)

# =============================================================================
# CONSTANTS
# =============================================================================

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc', 'txt'}
MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_JD_LENGTH = 15000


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
    error: ResumeAnalyzerError,
    request_id: str
) -> Tuple[Dict[str, Any], int]:
    """
    Map ResumeAnalyzerError exceptions to appropriate HTTP responses.
    """
    status_map = {
        'EMPTY_FILE': 400,
        'FILE_TOO_LARGE': 413,
        'UNSUPPORTED_FORMAT': 415,
        'PDF_PARSER_MISSING': 500,
        'DOCX_PARSER_MISSING': 500,
        'PARSE_FAILED': 500,
        'PDF_PARSE_ERROR': 500,
        'DOCX_PARSE_ERROR': 500,
        'MISSING_TEXT': 400,
        'MISSING_DATA': 400,
        'MISSING_USER_ID': 400,
        'ANALYSIS_FAILED': 500,
        'ANALYSIS_EXCEPTION': 500,
        'SAVE_FAILED': 500,
        'RESUME_ERROR': 400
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
# FILE VALIDATION
# =============================================================================

def allowed_file(filename: str) -> bool:
    """
    Check if file extension is allowed.
    """
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def validate_file_upload() -> Tuple[bytes, str, str]:
    """
    Validate and extract file from multipart request.
    
    Returns:
        tuple: (file_bytes, filename, file_type)
    
    Raises:
        ValueError: If file is missing, invalid, or too large
    """
    if 'file' not in request.files:
        raise ValueError("No file provided. Use 'file' field in multipart form.")
    
    file = request.files['file']
    
    if file.filename == '':
        raise ValueError("Empty filename provided.")
    
    if not allowed_file(file.filename):
        raise ValueError(
            f"Invalid file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    
    file_bytes = file.read()
    
    if len(file_bytes) == 0:
        raise ValueError("File is empty.")
    
    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError(
            f"File exceeds maximum size of {MAX_FILE_SIZE / 1024 / 1024:.1f}MB."
        )
    
    file_type = file.filename.rsplit('.', 1)[1].lower()
    
    return file_bytes, file.filename, file_type


def get_job_description_from_request() -> Optional[str]:
    """
    Extract job description from multipart form or JSON body.
    """
    jd = request.form.get('job_description', '').strip()
    
    if not jd and request.is_json:
        body = request.get_json(silent=True) or {}
        jd = body.get('job_description', '').strip()
    
    if not jd:
        return None
    
    if len(jd) > MAX_JD_LENGTH:
        raise ValueError(
            f"Job description exceeds maximum length of {MAX_JD_LENGTH} characters."
        )
    
    return jd


def get_text_from_request() -> str:
    """
    Extract resume text from JSON request body.
    """
    if not request.is_json:
        raise ValueError("Request must be JSON with 'text' field.")
    
    body = request.get_json(silent=True) or {}
    
    if 'text' not in body:
        raise ValueError("Missing required field: 'text'.")
    
    text = body['text']
    
    if not isinstance(text, str):
        raise ValueError("Field 'text' must be a string.")
    
    text = text.strip()
    
    if not text:
        raise ValueError("Field 'text' cannot be empty.")
    
    if len(text) > 20000:
        raise ValueError("Text exceeds maximum length of 20,000 characters.")
    
    return text


# =============================================================================
# SERVICE ACCESSOR
# =============================================================================

def get_service() -> ResumeAnalyzerService:
    """
    Retrieve the singleton analyzer service instance.
    """
    return get_analyzer_service()


# =============================================================================
# API ENDPOINTS
# =============================================================================

# -----------------------------------------------------------------------------
# POST /api/v1/resume/analyze
# -----------------------------------------------------------------------------
@resume_analyzer_bp.route('/analyze', methods=['POST'])
@jwt_required()
def analyze_resume():
    """
    POST /api/v1/resume/analyze
    
    Upload a resume file and receive comprehensive analysis.
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Analyze resume request from user={user_id}")
    
    try:
        # Validate and extract file
        file_bytes, file_name, file_type = validate_file_upload()
        
        # Extract optional job description
        job_description = None
        try:
            job_description = get_job_description_from_request()
        except ValueError as e:
            return error_response(
                code='BAD_REQUEST',
                message=str(e),
                status_code=400,
                request_id=request_id
            )
        
        logger.info(
            f"[{request_id}] Processing: file={file_name}, "
            f"type={file_type}, has_jd={job_description is not None}"
        )
        
        # Parse document
        service = get_service()
        parse_result = service.parse_resume(file_bytes, file_name, file_type)
        
        if not parse_result.get('success'):
            raise ParseError("Document parsing failed.", code='PARSE_FAILED')
        
        resume_text = parse_result.get('full_text', '')
        
        # Perform full analysis
        analysis_result = service.analyze_resume(
            resume_text=resume_text,
            job_description=job_description,
            file_info={'name': file_name, 'type': file_type}
        )
        
        # Save to history
        try:
            service.save_analysis(
                user_id=user_id,
                analysis_result=analysis_result,
                file_name=file_name
            )
        except Exception as e:
            logger.warning(f"[{request_id}] History save failed (non-critical): {str(e)}")
        
        logger.info(
            f"[{request_id}] Analysis complete: "
            f"ats={analysis_result['summary']['ats_score']}, "
            f"skills={analysis_result['summary']['skill_count']}"
        )
        
        return success_response(analysis_result, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except ResumeAnalyzerError as e:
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
# POST /api/v1/resume/match-job
# -----------------------------------------------------------------------------
@resume_analyzer_bp.route('/match-job', methods=['POST'])
@jwt_required()
def match_job_description():
    """
    POST /api/v1/resume/match-job
    
    Match resume text against a job description.
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Job match request from user={user_id}")
    
    try:
        # Extract resume text (from file or JSON)
        resume_text = None
        
        if request.content_type and 'multipart/form-data' in request.content_type:
            file_bytes, file_name, file_type = validate_file_upload()
            service = get_service()
            parse_result = service.parse_resume(file_bytes, file_name, file_type)
            resume_text = parse_result.get('full_text', '')
        else:
            resume_text = get_text_from_request()
        
        # Extract job description
        job_description = None
        try:
            job_description = get_job_description_from_request()
        except ValueError:
            pass
        
        if not job_description:
            if request.is_json:
                body = request.get_json(silent=True) or {}
                job_description = body.get('job_description', '').strip()
            
            if not job_description:
                raise ValueError("Missing required field: 'job_description'.")
        
        logger.info(
            f"[{request_id}] Matching: resume_length={len(resume_text)}, "
            f"jd_length={len(job_description)}"
        )
        
        # Perform matching
        service = get_service()
        match_result = service.match_job_description(resume_text, job_description)
        
        # Extract skills for context
        skills_result = service.extract_skills(resume_text, use_llm=False)
        
        logger.info(
            f"[{request_id}] Match complete: score={match_result['job_match']['match_score']}"
        )
        
        return success_response({
            'job_match': match_result['job_match'],
            'match_level': match_result['match_level'],
            'skills_found': skills_result.get('skills', {})
        }, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except ResumeAnalyzerError as e:
        logger.error(f"[{request_id}] Match error: {e.code} - {e.message}")
        return handle_analyzer_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during job matching.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/resume/ats-score
# -----------------------------------------------------------------------------
@resume_analyzer_bp.route('/ats-score', methods=['POST'])
@jwt_required()
def calculate_ats_score():
    """
    POST /api/v1/resume/ats-score
    
    Calculate ATS (Applicant Tracking System) compatibility score.
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] ATS score request from user={user_id}")
    
    try:
        # Extract resume text
        resume_text = None
        
        if request.content_type and 'multipart/form-data' in request.content_type:
            file_bytes, file_name, file_type = validate_file_upload()
            service = get_service()
            parse_result = service.parse_resume(file_bytes, file_name, file_type)
            resume_text = parse_result.get('full_text', '')
        else:
            resume_text = get_text_from_request()
        
        logger.info(f"[{request_id}] Scoring: length={len(resume_text)}")
        
        # Calculate ATS score
        service = get_service()
        ats_result = service.calculate_ats_score(resume_text)
        
        # Extract additional metadata using public analyze_resume flow
        # instead of calling private _extract_sections
        analysis_meta = service.analyze_resume(resume_text, job_description=None)
        sections = analysis_meta.get('analysis', {}).get('metadata', {}).get('sections_found', [])
        
        words = resume_text.split()
        
        has_metrics = bool(re.search(r'\d+%|\d+x|\$\d+|\d+\s*(million|billion|k)', resume_text.lower()))
        has_dates = bool(re.search(r'(19|20)\d{2}', resume_text))
        has_bullets = bool(re.search(r'^\s*[•\-*]', resume_text, re.MULTILINE))
        
        logger.info(f"[{request_id}] ATS score: overall={ats_result['ats_score']['overall_score']}")
        
        return success_response({
            'ats_score': ats_result['ats_score'],
            'assessment': ats_result['assessment'],
            'sections_found': sections,
            'word_count': len(words),
            'has_metrics': has_metrics,
            'has_dates': has_dates,
            'has_bullets': has_bullets
        }, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except ResumeAnalyzerError as e:
        logger.error(f"[{request_id}] ATS error: {e.code} - {e.message}")
        return handle_analyzer_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during ATS scoring.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/resume/extract-skills
# -----------------------------------------------------------------------------
@resume_analyzer_bp.route('/extract-skills', methods=['POST'])
@jwt_required()
def extract_skills():
    """
    POST /api/v1/resume/extract-skills
    
    Extract and categorize skills from resume text.
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Extract skills request from user={user_id}")
    
    try:
        # Extract resume text
        resume_text = None
        
        if request.content_type and 'multipart/form-data' in request.content_type:
            file_bytes, file_name, file_type = validate_file_upload()
            service = get_service()
            parse_result = service.parse_resume(file_bytes, file_name, file_type)
            resume_text = parse_result.get('full_text', '')
        else:
            resume_text = get_text_from_request()
        
        # Check for LLM flag
        use_llm = True
        if request.is_json:
            body = request.get_json(silent=True) or {}
            if 'use_llm' in body and isinstance(body['use_llm'], bool):
                use_llm = body['use_llm']
        elif request.form.get('use_llm'):
            use_llm = request.form.get('use_llm').lower() in ('true', '1', 'yes')
        
        logger.info(f"[{request_id}] Extracting: length={len(resume_text)}, use_llm={use_llm}")
        
        # Extract skills
        service = get_service()
        skills_result = service.extract_skills(resume_text, use_llm=use_llm)
        
        skills = skills_result.get('skills', {})
        
        logger.info(
            f"[{request_id}] Extraction complete: "
            f"total={skills.get('total_skills', 0)}, "
            f"method={skills_result.get('extraction_method')}"
        )
        
        return success_response({
            'skills': skills,
            'extraction_method': skills_result.get('extraction_method', 'rule-based'),
            'skill_categories_found': sum([
                1 for cat in ['technical_skills', 'soft_skills', 'domain_skills', 
                             'tools_platforms', 'certifications']
                if skills.get(cat)
            ]),
            'top_technical': skills.get('technical_skills', [])[:5],
            'top_soft': skills.get('soft_skills', [])[:5]
        }, request_id=request_id)
    
    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )
    
    except ResumeAnalyzerError as e:
        logger.error(f"[{request_id}] Extraction error: {e.code} - {e.message}")
        return handle_analyzer_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during skill extraction.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# GET /api/v1/resume/history
# -----------------------------------------------------------------------------
@resume_analyzer_bp.route('/history', methods=['GET'])
@jwt_required()
def get_history():
    """
    GET /api/v1/resume/history
    
    Retrieve user's resume analysis history.
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] History request from user={user_id}")
    
    try:
        # Parse pagination
        limit = int(request.args.get('limit', 20))
        offset = int(request.args.get('offset', 0))
        
        limit = min(max(1, limit), 50)
        offset = max(0, offset)
        
        # Retrieve history
        service = get_service()
        result = service.get_history(user_id=user_id, limit=limit, offset=offset)
        
        logger.info(f"[{request_id}] History retrieved: {len(result['history'])} records")
        
        return success_response(result, request_id=request_id)
    
    except ResumeAnalyzerError as e:
        logger.error(f"[{request_id}] History error: {e.code} - {e.message}")
        return handle_analyzer_error(e, request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while retrieving history.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# GET /api/v1/resume/history/<analysis_id>
# -----------------------------------------------------------------------------
@resume_analyzer_bp.route('/history/<analysis_id>', methods=['GET'])
@jwt_required()
def get_history_record(analysis_id):
    """
    GET /api/v1/resume/history/<analysis_id>
    
    Retrieve a specific analysis record by ID.
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Get record request: id={analysis_id}, user={user_id}")
    
    try:
        # Retrieve record
        record = mongo.db['resume_history'].find_one({'_id': analysis_id})
        
        if not record:
            return error_response(
                code='NOT_FOUND',
                message=f"Analysis record '{analysis_id}' not found.",
                status_code=404,
                request_id=request_id
            )
        
        # Verify ownership
        if record.get('user_id') != user_id:
            return error_response(
                code='FORBIDDEN',
                message="You do not have permission to access this record.",
                status_code=403,
                request_id=request_id
            )
        
        logger.info(f"[{request_id}] Record retrieved: {analysis_id}")
        
        return success_response({
            'record': {
                'id': record['_id'],
                'file_name': record.get('file_name', 'unknown'),
                'analysis': record.get('analysis', {}),
                'created_at': record.get('created_at')
            }
        }, request_id=request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while retrieving record.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# DELETE /api/v1/resume/history/<analysis_id>
# -----------------------------------------------------------------------------
@resume_analyzer_bp.route('/history/<analysis_id>', methods=['DELETE'])
@jwt_required()
def delete_history_record(analysis_id):
    """
    DELETE /api/v1/resume/history/<analysis_id>
    
    Delete a specific analysis record.
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()
    
    logger.info(f"[{request_id}] Delete record request: id={analysis_id}, user={user_id}")
    
    try:
        # Verify record exists and belongs to user
        record = mongo.db['resume_history'].find_one({'_id': analysis_id})
        
        if not record:
            return error_response(
                code='NOT_FOUND',
                message=f"Analysis record '{analysis_id}' not found.",
                status_code=404,
                request_id=request_id
            )
        
        if record.get('user_id') != user_id:
            return error_response(
                code='FORBIDDEN',
                message="You do not have permission to delete this record.",
                status_code=403,
                request_id=request_id
            )
        
        # Delete record
        result = mongo.db['resume_history'].delete_one({'_id': analysis_id})
        
        if result.deleted_count == 0:
            return error_response(
                code='DELETE_FAILED',
                message="Failed to delete record.",
                status_code=500,
                request_id=request_id
            )
        
        logger.info(f"[{request_id}] Record deleted: {analysis_id}")
        
        return success_response({
            'deleted': True,
            'record_id': analysis_id,
            'message': 'Analysis record deleted successfully.'
        }, request_id=request_id)
    
    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while deleting record.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )