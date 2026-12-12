from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.ai.service import analyze_text_document, analyze_resume_for_job, score_resume_against_job
from app.database.sql_db import init_db, save_analysis_log, get_dashboard_snapshot

analysis_bp = Blueprint("analysis", __name__, url_prefix="/api/v1")


@analysis_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"success": True, "status": "ok", "service": "Prompt Doctor 2.0"}), 200


@analysis_bp.route("/analyze/document", methods=["POST"])
@jwt_required()
def analyze_document():
    payload = request.get_json(silent=True) or {}
    text = payload.get("text") or payload.get("content") or ""
    if not text.strip():
        return jsonify({"success": False, "error": {"code": "BAD_REQUEST", "message": "Text is required."}}), 400

    result = analyze_text_document(text)
    save_analysis_log(get_jwt_identity(), "document_analysis", text, result)
    return jsonify({"success": True, "data": result}), 200


@analysis_bp.route("/analyze/resume", methods=["POST"])
@jwt_required()
def analyze_resume():
    payload = request.get_json(silent=True) or {}
    resume = payload.get("resume") or ""
    job = payload.get("job_description") or payload.get("job") or ""
    if not resume.strip() or not job.strip():
        return jsonify({"success": False, "error": {"code": "BAD_REQUEST", "message": "Resume and job description are required."}}), 400

    result = analyze_resume_for_job(resume, job)
    save_analysis_log(get_jwt_identity(), "resume_analysis", resume, result)
    return jsonify({"success": True, "data": result}), 200


@analysis_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard():
    init_db()
    return jsonify({"success": True, "data": get_dashboard_snapshot()}), 200


@analysis_bp.route("/powerbi/config", methods=["GET"])
@jwt_required()
def powerbi_config():
    init_db()
    return jsonify({
        "success": True,
        "data": {
            "embedUrl": "https://app.powerbi.com/reportEmbed?reportId=demo-report",
            "reportId": "demo-report",
            "datasetId": "demo-dataset",
            "dashboard": get_dashboard_snapshot(),
        },
    }), 200
