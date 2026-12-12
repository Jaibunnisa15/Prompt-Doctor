# -----------------------------------------------------------------------------
# PUT /api/v1/resume-builder/<resume_id>
# -----------------------------------------------------------------------------
from flask import Blueprint, request, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.blueprints.resume_builder.services import (
    get_service,
    ResumeBuilderError
)
import logging

logger = logging.getLogger(__name__)
from flask import Blueprint

resume_builder_bp = Blueprint(
    "resume_builder",
    __name__,
    url_prefix="/api/v1/resume-builder"
)

@resume_builder_bp.route('/<resume_id>', methods=['PUT'])
@jwt_required()
def update_resume(resume_id):
    """
    PUT /api/v1/resume-builder/<resume_id>

    Update an existing resume with version increment.

    Path Parameters:
        resume_id: string (required) - UUID of the resume

    Authentication:
        Bearer <access_token>

    Request Body:
        {
            "title": "string (optional) - New title",
            "data": "object (optional) - Partial or full data updates",
            "template": "string (optional) - Template type",
            "tags": ["string"],
            "is_default": "boolean (optional)",
            "change_summary": "string (optional) - Description of changes"
        }

    Success Response (200):
        {
            "success": true,
            "data": {
                "resume": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "title": "Updated Resume",
                    "version": 2,
                    "updated_at": "2026-06-11T19:11:00+00:00",
                    "ats_score": 88.0
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-11T19:11:00+00:00",
                "request_id": "def67890"
            }
        }

    Error Responses:
        400: Invalid update data
        403: Resume inactive or unauthorized
        404: Resume not found
        401: Invalid or expired JWT token
        500: Update failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()

    logger.info(f"[{request_id}] Update request: id={resume_id}, user={user_id}")

    try:
        body = get_json_body()
        updates = {}

        if 'title' in body:
            updates['title'] = body['title']
        if 'data' in body:
            updates['data'] = body['data']
        if 'template' in body:
            updates['template'] = body['template']
        if 'tags' in body:
            updates['tags'] = body['tags']
        if 'is_default' in body:
            updates['is_default'] = body['is_default']

        if not updates:
            raise ValueError("No valid fields provided for update.")

        change_summary = get_optional_string(body, 'change_summary', '')

        logger.info(f"[{request_id}] Updating: fields={list(updates.keys())}")

        service = get_service()
        result = service.update_resume(
            user_id=user_id,
            resume_id=resume_id,
            updates=updates,
            change_summary=change_summary
        )

        logger.info(f"[{request_id}] Updated: version={result['resume']['version']}")

        return success_response(result, request_id=request_id)

    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )

    except ResumeBuilderError as e:
        logger.error(f"[{request_id}] Update error: {e.code} - {e.message}")
        return handle_builder_error(e, request_id)

    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while updating resume.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# DELETE /api/v1/resume-builder/<resume_id>
# -----------------------------------------------------------------------------
@resume_builder_bp.route('/<resume_id>', methods=['DELETE'])
@jwt_required()
def delete_resume(resume_id):
    """
    DELETE /api/v1/resume-builder/<resume_id>

    Delete a resume (soft delete by default).

    Path Parameters:
        resume_id: string (required) - UUID of the resume

    Query Parameters:
        hard: boolean (optional, default: false) - Permanently delete if true

    Authentication:
        Bearer <access_token>

    Success Response (200):
        {
            "success": true,
            "data": {
                "deleted": true,
                "resume_id": "550e8400-e29b-41d4-a716-446655440000",
                "method": "soft_delete",
                "updated_at": "2026-06-11T19:11:00+00:00"
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-11T19:11:00+00:00",
                "request_id": "ghi11122"
            }
        }

    Error Responses:
        403: Unauthorized access
        404: Resume not found
        401: Invalid or expired JWT token
        500: Delete failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()

    logger.info(f"[{request_id}] Delete request: id={resume_id}, user={user_id}")

    try:
        hard_delete = request.args.get('hard', 'false').lower() in ('true', '1', 'yes', 'on')

        logger.info(f"[{request_id}] Deleting: hard={hard_delete}")

        service = get_service()
        result = service.delete_resume(
            user_id=user_id,
            resume_id=resume_id,
            hard_delete=hard_delete
        )

        logger.info(f"[{request_id}] Deleted: method={result.get('method')}")

        return success_response(result, request_id=request_id)

    except ResumeBuilderError as e:
        logger.error(f"[{request_id}] Delete error: {e.code} - {e.message}")
        return handle_builder_error(e, request_id)

    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while deleting resume.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# GET /api/v1/resume-builder/<resume_id>
# -----------------------------------------------------------------------------
@resume_builder_bp.route('/<resume_id>', methods=['GET'])
@jwt_required()
def get_resume(resume_id):
    """
    GET /api/v1/resume-builder/<resume_id>

    Retrieve a single resume by ID.

    Path Parameters:
        resume_id: string (required) - UUID of the resume

    Authentication:
        Bearer <access_token>

    Success Response (200):
        {
            "success": true,
            "data": {
                "resume": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "user_id": "user_123",
                    "title": "Software Engineer Resume",
                    "status": "active",
                    "template": "modern",
                    "data": { ... },
                    "version": {
                        "version": 1,
                        "created_at": "2026-06-11T19:11:00+00:00",
                        "updated_at": "2026-06-11T19:11:00+00:00",
                        "change_summary": "Initial creation"
                    },
                    "tags": ["tech", "senior"],
                    "is_default": true,
                    "ats_score": 85.5,
                    "created_at": "2026-06-11T19:11:00+00:00",
                    "updated_at": "2026-06-11T19:11:00+00:00"
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-11T19:11:00+00:00",
                "request_id": "jkl33344"
            }
        }

    Error Responses:
        403: Unauthorized access
        404: Resume not found
        401: Invalid or expired JWT token
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()

    logger.info(f"[{request_id}] Get request: id={resume_id}, user={user_id}")

    try:
        service = get_service()
        result = service.get_resume(user_id=user_id, resume_id=resume_id)

        logger.info(f"[{request_id}] Retrieved: {resume_id}")

        return success_response(result, request_id=request_id)

    except ResumeBuilderError as e:
        logger.error(f"[{request_id}] Get error: {e.code} - {e.message}")
        return handle_builder_error(e, request_id)

    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while retrieving resume.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# GET /api/v1/resume-builder/list
# -----------------------------------------------------------------------------
@resume_builder_bp.route('/list', methods=['GET'])
@jwt_required()
def list_resumes():
    """
    GET /api/v1/resume-builder/list

    List all resumes for the authenticated user.

    Query Parameters:
        status: string (optional) - Filter by status: active|archived|deleted
        limit: integer (optional, default: 20) - Max results per page
        offset: integer (optional, default: 0) - Pagination offset

    Authentication:
        Bearer <access_token>

    Success Response (200):
        {
            "success": true,
            "data": {
                "resumes": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "title": "Software Engineer Resume",
                        "status": "active",
                        "template": "modern",
                        "version": 1,
                        "ats_score": 85.5,
                        "tags": ["tech"],
                        "is_default": true,
                        "created_at": "2026-06-11T19:11:00+00:00",
                        "updated_at": "2026-06-11T19:11:00+00:00"
                    }
                ],
                "pagination": {
                    "total": 5,
                    "limit": 20,
                    "offset": 0,
                    "has_more": false
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-11T19:11:00+00:00",
                "request_id": "mno55566"
            }
        }

    Error Responses:
        401: Invalid or expired JWT token
        500: List retrieval failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()

    logger.info(f"[{request_id}] List request from user={user_id}")

    try:
        status = request.args.get('status', '').strip() or None
        limit = int(request.args.get('limit', 20))
        offset = int(request.args.get('offset', 0))

        limit = min(max(1, limit), 50)
        offset = max(0, offset)

        service = get_service()
        result = service.list_resumes(
            user_id=user_id,
            status=status,
            limit=limit,
            offset=offset
        )

        logger.info(f"[{request_id}] Listed: {len(result['resumes'])} resumes")

        return success_response(result, request_id=request_id)

    except ResumeBuilderError as e:
        logger.error(f"[{request_id}] List error: {e.code} - {e.message}")
        return handle_builder_error(e, request_id)

    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while listing resumes.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# POST /api/v1/resume-builder/<resume_id>/duplicate
# -----------------------------------------------------------------------------
@resume_builder_bp.route('/<resume_id>/duplicate', methods=['POST'])
@jwt_required()
def duplicate_resume(resume_id):
    """
    POST /api/v1/resume-builder/<resume_id>/duplicate

    Duplicate an existing resume with a new ID.

    Path Parameters:
        resume_id: string (required) - UUID of the source resume

    Request Body:
        {
            "title": "string (optional) - New title for duplicated resume"
        }

    Authentication:
        Bearer <access_token>

    Success Response (200):
        {
            "success": true,
            "data": {
                "resume": {
                    "id": "660e8400-e29b-41d4-a716-446655440001",
                    "title": "Copy of Software Engineer Resume",
                    "source_id": "550e8400-e29b-41d4-a716-446655440000",
                    "version": 1,
                    "created_at": "2026-06-11T19:11:00+00:00"
                }
            },
            "error": null,
            "meta": {
                "timestamp": "2026-06-11T19:11:00+00:00",
                "request_id": "pqr77788"
            }
        }

    Error Responses:
        400: Invalid title
        403: Resume limit reached or unauthorized
        404: Source resume not found
        401: Invalid or expired JWT token
        500: Duplication failure
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()

    logger.info(f"[{request_id}] Duplicate request: source={resume_id}, user={user_id}")

    try:
        body = request.get_json(silent=True) or {}
        new_title = get_optional_string(body, 'title') or None

        if new_title and len(new_title) > 100:
            raise ValueError("Title exceeds maximum length of 100 characters.")

        logger.info(f"[{request_id}] Duplicating: new_title={new_title or 'auto'}")

        service = get_service()
        result = service.duplicate_resume(
            user_id=user_id,
            resume_id=resume_id,
            new_title=new_title
        )

        logger.info(f"[{request_id}] Duplicated: new_id={result['resume']['id']}")

        return success_response(result, request_id=request_id)

    except ValueError as e:
        logger.warning(f"[{request_id}] Validation error: {str(e)}")
        return error_response(
            code='BAD_REQUEST',
            message=str(e),
            status_code=400,
            request_id=request_id
        )

    except ResumeBuilderError as e:
        logger.error(f"[{request_id}] Duplicate error: {e.code} - {e.message}")
        return handle_builder_error(e, request_id)

    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred while duplicating resume.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# GET /api/v1/resume-builder/<resume_id>/export/pdf
# -----------------------------------------------------------------------------
@resume_builder_bp.route('/<resume_id>/export/pdf', methods=['GET'])
@jwt_required()
def export_pdf(resume_id):
    """
    GET /api/v1/resume-builder/<resume_id>/export/pdf

    Export resume as ATS-optimized PDF.

    Path Parameters:
        resume_id: string (required) - UUID of the resume

    Authentication:
        Bearer <access_token>

    Response:
        Binary PDF file with Content-Disposition: attachment
        Content-Type: application/pdf

    Success Response: 200 with file download

    Error Responses:
        403: Unauthorized access
        404: Resume not found
        500: PDF generation library missing or export failure
        401: Invalid or expired JWT token
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()

    logger.info(f"[{request_id}] PDF export request: id={resume_id}, user={user_id}")

    try:
        service = get_service()
        result = service.export_pdf(user_id=user_id, resume_id=resume_id)

        file_buffer = result['file_buffer']
        file_name = result['file_name']

        logger.info(f"[{request_id}] PDF exported: {file_name}, size={result['file_size']}")

        return send_file(
            file_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=file_name
        )

    except ResumeBuilderError as e:
        logger.error(f"[{request_id}] PDF export error: {e.code} - {e.message}")
        return handle_builder_error(e, request_id)

    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during PDF export.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )


# -----------------------------------------------------------------------------
# GET /api/v1/resume-builder/<resume_id>/export/docx
# -----------------------------------------------------------------------------
@resume_builder_bp.route('/<resume_id>/export/docx', methods=['GET'])
@jwt_required()
def export_docx(resume_id):
    """
    GET /api/v1/resume-builder/<resume_id>/export/docx

    Export resume as editable DOCX.

    Path Parameters:
        resume_id: string (required) - UUID of the resume

    Authentication:
        Bearer <access_token>

    Response:
        Binary DOCX file with Content-Disposition: attachment
        Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document

    Success Response: 200 with file download

    Error Responses:
        403: Unauthorized access
        404: Resume not found
        500: DOCX generation library missing or export failure
        401: Invalid or expired JWT token
    """
    request_id = generate_request_id()
    user_id = get_jwt_identity()

    logger.info(f"[{request_id}] DOCX export request: id={resume_id}, user={user_id}")

    try:
        service = get_service()
        result = service.export_docx(user_id=user_id, resume_id=resume_id)

        file_buffer = result['file_buffer']
        file_name = result['file_name']

        logger.info(f"[{request_id}] DOCX exported: {file_name}, size={result['file_size']}")

        return send_file(
            file_buffer,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=True,
            download_name=file_name
        )

    except ResumeBuilderError as e:
        logger.error(f"[{request_id}] DOCX export error: {e.code} - {e.message}")
        return handle_builder_error(e, request_id)

    except Exception as e:
        logger.error(f"[{request_id}] Unexpected error: {str(e)}")
        return error_response(
            code='INTERNAL_ERROR',
            message='An unexpected error occurred during DOCX export.',
            status_code=500,
            details={'error_type': type(e).__name__},
            request_id=request_id
        )