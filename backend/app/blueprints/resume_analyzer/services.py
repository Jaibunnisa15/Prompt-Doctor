"""
Resume Analyzer Service Module for Prompt Doctor Pro.

Provides production-ready resume analysis using Groq AI, MongoDB persistence,
and comprehensive scoring algorithms. Implements the Singleton Service Pattern
with full type safety, structured logging, and custom exception handling.

Author: Prompt Doctor Pro Team
"""

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

from bson import ObjectId
from flask import current_app

from app.utils.groq_client import get_groq_client
from app.utils.mongo_client import get_mongo_client

# ---------------------------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class ResumeAnalyzerError(Exception):
    """Base exception for all resume analyzer service errors."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ResumeAnalysisNotFoundError(ResumeAnalyzerError):
    """Raised when a requested resume analysis does not exist in MongoDB."""

    def __init__(
        self,
        analysis_id: str,
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        msg = message or f"Resume analysis with id '{analysis_id}' not found."
        super().__init__(msg, details)
        self.analysis_id = analysis_id


class InvalidResumeError(ResumeAnalyzerError):
    """Raised when the provided resume text is invalid or empty."""

    def __init__(
        self,
        message: str = "Invalid resume text provided.",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message, details)


class ParseError(ResumeAnalyzerError):
    """Raised when resume parsing fails."""

    def __init__(
        self,
        message: str = "Failed to parse resume.",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message, details)


class UnsupportedFormatError(ResumeAnalyzerError):
    """Raised when file format is not supported."""

    def __init__(
        self,
        message: str = "Unsupported file format.",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message, details)


class MissingDataError(ResumeAnalyzerError):
    """Raised when required resume data is missing."""

    def __init__(
        self,
        message: str = "Required resume data is missing.",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message, details)


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class ResumeAnalysis:
    """Domain model representing a resume analysis result."""

    user_id: str
    resume_text: str
    overall_score: float = 0.0
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    ats_score: float = 0.0
    keyword_score: float = 0.0
    formatting_score: float = 0.0
    experience_score: float = 0.0
    education_score: float = 0.0
    skills_score: float = 0.0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    _id: Optional[Union[str, ObjectId]] = None

    def __post_init__(self) -> None:
        """Ensure timestamps are set and normalize score ranges."""
        now = datetime.now(timezone.utc)
        if self.created_at is None:
            self.created_at = now
        if self.updated_at is None:
            self.updated_at = now

        # Clamp all scores to [0.0, 100.0]
        score_fields = [
            "overall_score",
            "ats_score",
            "keyword_score",
            "formatting_score",
            "experience_score",
            "education_score",
            "skills_score",
        ]
        for field_name in score_fields:
            value = getattr(self, field_name)
            clamped = max(0.0, min(100.0, float(value)))
            setattr(self, field_name, round(clamped, 2))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the dataclass to a MongoDB-compatible dictionary."""
        data: Dict[str, Any] = {
            "user_id": self.user_id,
            "resume_text": self.resume_text,
            "overall_score": self.overall_score,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "recommendations": self.recommendations,
            "ats_score": self.ats_score,
            "keyword_score": self.keyword_score,
            "formatting_score": self.formatting_score,
            "experience_score": self.experience_score,
            "education_score": self.education_score,
            "skills_score": self.skills_score,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
        if self._id is not None:
            data["_id"] = str(self._id) if isinstance(self._id, ObjectId) else self._id
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResumeAnalysis":
        """Deserialize a MongoDB document into a ResumeAnalysis instance."""
        # Convert string _id back to ObjectId if valid
        raw_id = data.get("_id")
        doc_id: Optional[Union[str, ObjectId]] = None
        if raw_id is not None:
            if isinstance(raw_id, ObjectId):
                doc_id = raw_id
            elif isinstance(raw_id, str) and ObjectId.is_valid(raw_id):
                doc_id = ObjectId(raw_id)
            else:
                doc_id = str(raw_id)

        # Parse datetime fields safely
        def _parse_dt(value: Any) -> Optional[datetime]:
            if isinstance(value, datetime):
                return value
            if isinstance(value, str):
                try:
                    return datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError:
                    return None
            return None

        return cls(
            _id=doc_id,
            user_id=str(data.get("user_id", "")),
            resume_text=str(data.get("resume_text", "")),
            overall_score=float(data.get("overall_score", 0.0)),
            strengths=list(data.get("strengths", [])),
            weaknesses=list(data.get("weaknesses", [])),
            recommendations=list(data.get("recommendations", [])),
            ats_score=float(data.get("ats_score", 0.0)),
            keyword_score=float(data.get("keyword_score", 0.0)),
            formatting_score=float(data.get("formatting_score", 0.0)),
            experience_score=float(data.get("experience_score", 0.0)),
            education_score=float(data.get("education_score", 0.0)),
            skills_score=float(data.get("skills_score", 0.0)),
            created_at=_parse_dt(data.get("created_at")),
            updated_at=_parse_dt(data.get("updated_at")),
        )


# ---------------------------------------------------------------------------
# Service Class
# ---------------------------------------------------------------------------

class ResumeAnalyzerService:
    """
    Singleton service for resume analysis operations.

    Handles AI-powered resume evaluation, MongoDB persistence, ATS scoring,
    keyword extraction, and CRUD operations for analysis documents.
    """

    # -----------------------------------------------------------------------
    # Internal Helpers
    # -----------------------------------------------------------------------

    def _get_collection(self) -> Any:
        """Return the MongoDB collection for resume analyses."""
        db_name = current_app.config["MONGO_DB_NAME"]
        return get_mongo_client()[db_name]["resume_analyses"]

    def _validate_object_id(self, oid: str) -> ObjectId:
        """Validate a string as a valid MongoDB ObjectId.

        Args:
            oid: The candidate ObjectId string.

        Returns:
            A valid ObjectId instance.

        Raises:
            ResumeAnalyzerError: If the string is not a valid ObjectId.
        """
        if not ObjectId.is_valid(oid):
            raise ResumeAnalyzerError(
                f"Invalid ObjectId format: '{oid}'",
                {"provided_id": oid},
            )
        return ObjectId(oid)

    def _validate_resume_text(self, resume_text: str) -> str:
        """Sanitize and validate resume text input.

        Args:
            resume_text: Raw resume text from the user.

        Returns:
            Cleaned resume text.

        Raises:
            InvalidResumeError: If the text is empty or too short.
        """
        if not isinstance(resume_text, str):
            raise InvalidResumeError(
                "Resume text must be a string.",
                {"type_received": type(resume_text).__name__},
            )

        cleaned = resume_text.strip()
        if len(cleaned) < 50:
            raise InvalidResumeError(
                "Resume text is too short. Minimum 50 characters required.",
                {"length": len(cleaned)},
            )
        return cleaned

    def _build_groq_prompt(self, resume_text: str) -> str:
        """Construct the structured prompt for Groq AI analysis.

        Args:
            resume_text: The cleaned resume text.

        Returns:
            A formatted prompt string requesting JSON output.
        """
        return (
            "You are an expert resume reviewer and ATS (Applicant Tracking System) "
            "specialist. Analyze the following resume and provide a structured evaluation."
            "Resume Text:"
            "---"
            f"{resume_text}"
            "---"
            "Return ONLY a valid JSON object with the following exact structure (no markdown, no extra text):"
            '{'
            '  "strengths": ["string", ...],'
            '  "weaknesses": ["string", ...],'
            '  "recommendations": ["string", ...],'
            '  "ats_score": number (0-100),'
            '  "keyword_score": number (0-100),'
            '  "formatting_score": number (0-100),'
            '  "experience_score": number (0-100),'
            '  "education_score": number (0-100),'
            '  "skills_score": number (0-100),'
            '  "overall_score": number (0-100)'
            '}'
            "Guidelines:"
            "- strengths: List 3-5 specific strong points."
            "- weaknesses: List 3-5 specific areas for improvement."
            "- recommendations: List 3-5 actionable improvement steps."
            "- All scores must be integers or floats between 0 and 100."
            "- ats_score: Evaluate ATS compatibility (keywords, formatting, standard sections)."
            "- keyword_score: Evaluate presence and relevance of industry keywords."
            "- formatting_score: Evaluate layout, readability, and structure."
            "- experience_score: Evaluate depth, relevance, and quantification of experience."
            "- education_score: Evaluate clarity and completeness of education section."
            "- skills_score: Evaluate relevance and organization of skills."
            "- overall_score: Weighted composite of all scores."
        )

    def _parse_groq_response(self, response_text: str) -> Dict[str, Any]:
        """Parse and validate the JSON response from Groq AI.

        Args:
            response_text: Raw text returned by the Groq API.

        Returns:
            A dictionary containing structured analysis data.

        Raises:
            ResumeAnalyzerError: If JSON parsing fails or required fields are missing.
        """
        # Strip markdown code fences if present
        cleaned = response_text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.error("Failed to parse Groq response as JSON: %s", exc)
            raise ResumeAnalyzerError(
                "Invalid JSON response from AI analysis engine.",
                {"raw_response": response_text[:500], "error": str(exc)},
            ) from exc

        required_fields = {
            "strengths",
            "weaknesses",
            "recommendations",
            "ats_score",
            "keyword_score",
            "formatting_score",
            "experience_score",
            "education_score",
            "skills_score",
            "overall_score",
        }
        missing = required_fields - set(data.keys())
        if missing:
            raise ResumeAnalyzerError(
                f"AI response missing required fields: {sorted(missing)}",
                {"missing_fields": sorted(missing), "received_keys": list(data.keys())},
            )

        # Normalize list fields
        for list_field in ("strengths", "weaknesses", "recommendations"):
            if not isinstance(data[list_field], list):
                data[list_field] = [str(data[list_field])] if data[list_field] else []
            else:
                data[list_field] = [str(item) for item in data[list_field] if item]

        # Normalize numeric fields
        for score_field in (
            "ats_score",
            "keyword_score",
            "formatting_score",
            "experience_score",
            "education_score",
            "skills_score",
            "overall_score",
        ):
            try:
                data[score_field] = float(data[score_field])
            except (TypeError, ValueError):
                data[score_field] = 0.0

        return data

    def _calculate_composite_scores(self, resume_text: str) -> Dict[str, float]:
        """Calculate supplementary algorithmic scores for the resume.

        These scores serve as a fallback baseline and are blended with AI scores
        to ensure robustness.

        Args:
            resume_text: The cleaned resume text.

        Returns:
            Dictionary of algorithmic scores.
        """
        text_lower = resume_text.lower()
        word_count = len(resume_text.split())

        # --- Formatting Score ---
        formatting_score = 50.0
        if "\n" in resume_text or "\n\n" in resume_text:
            formatting_score += 10.0
        if re.search(r"[•\-\*]", resume_text):
            formatting_score += 10.0
        if re.search(r"(\d{4}\s*[-—]\s*(\d{4}|present|current))", resume_text, re.IGNORECASE):
            formatting_score += 10.0
        if word_count > 300:
            formatting_score += 10.0
        formatting_score = min(100.0, formatting_score)

        # --- Keyword Score ---
        common_keywords = [
            "python", "javascript", "java", "c++", "sql", "aws", "azure",
            "docker", "kubernetes", "react", "node", "django", "flask",
            "machine learning", "data analysis", "agile", "scrum", "ci/cd",
            "rest api", "graphql", "microservices", "leadership", "team",
            "project management", "communication", "problem solving",
        ]
        found_keywords = [kw for kw in common_keywords if kw in text_lower]
        keyword_score = min(100.0, (len(found_keywords) / max(1, len(common_keywords) // 3)) * 100)
        keyword_score = min(100.0, keyword_score)

        # --- Experience Score ---
        experience_score = 30.0
        if re.search(r"\b(\d+)\+?\s*years?\b", text_lower):
            experience_score += 20.0
        if re.search(r"(increased|decreased|improved|reduced|saved|generated|led|managed)", text_lower):
            experience_score += 20.0
        if re.search(r"\$?\d+[kmb]?\s*(million|billion|%)?", text_lower):
            experience_score += 15.0
        if len(re.findall(r"\b(20\d{2}|19\d{2})\b", resume_text)) >= 2:
            experience_score += 15.0
        experience_score = min(100.0, experience_score)

        # --- Education Score ---
        education_score = 20.0
        edu_keywords = ["bachelor", "master", "phd", "degree", "university", "college", "certification", "certified"]
        for kw in edu_keywords:
            if kw in text_lower:
                education_score += 10.0
        if re.search(r"(gpa|cgpa)\s*[:]?\s*\d\.\d", text_lower):
            education_score += 10.0
        education_score = min(100.0, education_score)

        # --- Skills Score ---
        skills_score = 20.0
        if re.search(r"(skills|technical skills|core competencies|proficiencies)", text_lower):
            skills_score += 30.0
        if len(re.findall(r"[•\-\*]\s*\w+", resume_text)) >= 5:
            skills_score += 25.0
        if word_count > 200:
            skills_score += 25.0
        skills_score = min(100.0, skills_score)

        # --- ATS Score ---
        ats_score = (
            formatting_score * 0.25
            + keyword_score * 0.30
            + experience_score * 0.20
            + education_score * 0.10
            + skills_score * 0.15
        )

        # --- Overall Score ---
        overall_score = (
            ats_score * 0.30
            + keyword_score * 0.20
            + formatting_score * 0.15
            + experience_score * 0.15
            + education_score * 0.10
            + skills_score * 0.10
        )

        return {
            "overall_score": round(overall_score, 2),
            "ats_score": round(ats_score, 2),
            "keyword_score": round(keyword_score, 2),
            "formatting_score": round(formatting_score, 2),
            "experience_score": round(experience_score, 2),
            "education_score": round(education_score, 2),
            "skills_score": round(skills_score, 2),
        }

    def _blend_scores(
        self,
        ai_scores: Dict[str, float],
        algo_scores: Dict[str, float],
    ) -> Dict[str, float]:
        """Blend AI-generated scores with algorithmic baseline scores.

        Uses a 70/30 weighting favoring AI scores when they are present and valid.

        Args:
            ai_scores: Scores returned by the Groq AI model.
            algo_scores: Algorithmically computed baseline scores.

        Returns:
            Blended score dictionary.
        """
        blended: Dict[str, float] = {}
        for key in algo_scores:
            ai_val = ai_scores.get(key, 0.0)
            algo_val = algo_scores[key]
            # If AI returned 0 or suspiciously low, lean more on algorithmic
            if ai_val < 5.0:
                blended[key] = round(algo_val, 2)
            else:
                blended[key] = round((ai_val * 0.70) + (algo_val * 0.30), 2)
        return blended

    # -----------------------------------------------------------------------
    # Public API Methods
    # -----------------------------------------------------------------------

    def analyze_resume(self, user_id: str, resume_text: str) -> ResumeAnalysis:
        """Perform a full AI-powered resume analysis and persist the result.

        Args:
            user_id: The authenticated user's identifier.
            resume_text: The raw resume text to analyze.

        Returns:
            A ResumeAnalysis dataclass containing all scores and feedback.

        Raises:
            InvalidResumeError: If resume_text is empty or too short.
            ResumeAnalyzerError: If AI analysis or persistence fails.
        """
        logger.info("Starting resume analysis for user_id=%s", user_id)

        # Validate inputs
        cleaned_text = self._validate_resume_text(resume_text)
        if not user_id or not isinstance(user_id, str):
            raise ResumeAnalyzerError(
                "Invalid user_id provided.",
                {"user_id": user_id},
            )

        # Compute algorithmic baseline scores
        algo_scores = self._calculate_composite_scores(cleaned_text)
        logger.debug("Algorithmic baseline scores computed: %s", algo_scores)

        # Call Groq AI for structured analysis
        groq = get_groq_client()
        model = current_app.config.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        prompt = self._build_groq_prompt(cleaned_text)

        try:
            chat_completion = groq.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a professional resume reviewer. "
                            "You must return ONLY valid JSON with no markdown formatting."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=2048,
                response_format={"type": "json_object"},
            )
            raw_response = chat_completion.choices[0].message.content or "{}"
            logger.debug("Groq raw response received (truncated): %s", raw_response[:200])
        except Exception as exc:
            logger.error("Groq API call failed: %s", exc)
            raise ResumeAnalyzerError(
                "AI analysis engine unavailable. Please try again later.",
                {"error": str(exc)},
            ) from exc

        # Parse AI response
        try:
            ai_data = self._parse_groq_response(raw_response)
        except ResumeAnalyzerError:
            # Fallback: use algorithmic scores and empty lists if AI parsing fails
            logger.warning("AI response parsing failed, using algorithmic fallback.")
            ai_data = {
                "strengths": [],
                "weaknesses": [],
                "recommendations": [],
                "overall_score": 0.0,
                "ats_score": 0.0,
                "keyword_score": 0.0,
                "formatting_score": 0.0,
                "experience_score": 0.0,
                "education_score": 0.0,
                "skills_score": 0.0,
            }

        # Extract AI scores for blending
        ai_scores = {
            "overall_score": ai_data.get("overall_score", 0.0),
            "ats_score": ai_data.get("ats_score", 0.0),
            "keyword_score": ai_data.get("keyword_score", 0.0),
            "formatting_score": ai_data.get("formatting_score", 0.0),
            "experience_score": ai_data.get("experience_score", 0.0),
            "education_score": ai_data.get("education_score", 0.0),
            "skills_score": ai_data.get("skills_score", 0.0),
        }

        final_scores = self._blend_scores(ai_scores, algo_scores)

        # Build domain model
        analysis = ResumeAnalysis(
            user_id=user_id,
            resume_text=cleaned_text,
            overall_score=final_scores["overall_score"],
            strengths=ai_data.get("strengths", []),
            weaknesses=ai_data.get("weaknesses", []),
            recommendations=ai_data.get("recommendations", []),
            ats_score=final_scores["ats_score"],
            keyword_score=final_scores["keyword_score"],
            formatting_score=final_scores["formatting_score"],
            experience_score=final_scores["experience_score"],
            education_score=final_scores["education_score"],
            skills_score=final_scores["skills_score"],
        )

        # Persist to MongoDB
        try:
            collection = self._get_collection()
            doc = analysis.to_dict()
            # Remove _id so MongoDB generates it
            doc.pop("_id", None)
            result = collection.insert_one(doc)
            analysis._id = result.inserted_id
            logger.info(
                "Resume analysis persisted successfully. analysis_id=%s user_id=%s",
                result.inserted_id,
                user_id,
            )
        except Exception as exc:
            logger.error("MongoDB insert failed: %s", exc)
            raise ResumeAnalyzerError(
                "Failed to save analysis result. Database error.",
                {"error": str(exc)},
            ) from exc

        return analysis

    def get_analysis(self, analysis_id: str) -> ResumeAnalysis:
        """Retrieve a single resume analysis by its MongoDB ObjectId.

        Args:
            analysis_id: The string representation of the analysis document _id.

        Returns:
            A ResumeAnalysis dataclass.

        Raises:
            ResumeAnalysisNotFoundError: If the document does not exist.
            ResumeAnalyzerError: If the provided id is not a valid ObjectId.
        """
        oid = self._validate_object_id(analysis_id)
        logger.debug("Fetching analysis_id=%s", analysis_id)

        try:
            collection = self._get_collection()
            doc = collection.find_one({"_id": oid})
        except Exception as exc:
            logger.error("MongoDB query failed for analysis_id=%s: %s", analysis_id, exc)
            raise ResumeAnalyzerError(
                "Database query failed.",
                {"analysis_id": analysis_id, "error": str(exc)},
            ) from exc

        if doc is None:
            raise ResumeAnalysisNotFoundError(analysis_id)

        return ResumeAnalysis.from_dict(doc)

    def get_user_analyses(
        self,
        user_id: str,
        limit: int = 20,
        skip: int = 0,
    ) -> List[ResumeAnalysis]:
        """Retrieve paginated resume analyses for a specific user.

        Args:
            user_id: The user's identifier.
            limit: Maximum number of documents to return (default 20).
            skip: Number of documents to skip for pagination (default 0).

        Returns:
            A list of ResumeAnalysis dataclasses, ordered by created_at descending.

        Raises:
            ResumeAnalyzerError: If database query fails.
        """
        if not isinstance(user_id, str) or not user_id:
            raise ResumeAnalyzerError(
                "Invalid user_id provided.",
                {"user_id": user_id},
            )

        # Sanitize pagination params
        limit = max(1, min(100, int(limit)))
        skip = max(0, int(skip))

        logger.debug("Fetching analyses for user_id=%s limit=%s skip=%s", user_id, limit, skip)

        try:
            collection = self._get_collection()
            cursor = (
                collection.find({"user_id": user_id})
                .sort("created_at", -1)
                .skip(skip)
                .limit(limit)
            )
            analyses = [ResumeAnalysis.from_dict(doc) for doc in cursor]
        except Exception as exc:
            logger.error("MongoDB query failed for user_id=%s: %s", user_id, exc)
            raise ResumeAnalyzerError(
                "Failed to retrieve user analyses.",
                {"user_id": user_id, "error": str(exc)},
            ) from exc

        logger.info("Retrieved %d analyses for user_id=%s", len(analyses), user_id)
        return analyses

    def delete_analysis(self, analysis_id: str) -> bool:
        """Delete a resume analysis document by its ObjectId.

        Args:
            analysis_id: The string representation of the analysis document _id.

        Returns:
            True if a document was deleted, False otherwise.

        Raises:
            ResumeAnalyzerError: If the id is invalid or the database operation fails.
        """
        oid = self._validate_object_id(analysis_id)
        logger.info("Deleting analysis_id=%s", analysis_id)

        try:
            collection = self._get_collection()
            result = collection.delete_one({"_id": oid})
        except Exception as exc:
            logger.error("MongoDB delete failed for analysis_id=%s: %s", analysis_id, exc)
            raise ResumeAnalyzerError(
                "Failed to delete analysis.",
                {"analysis_id": analysis_id, "error": str(exc)},
            ) from exc

        if result.deleted_count == 0:
            logger.warning("No document found to delete for analysis_id=%s", analysis_id)
            return False

        logger.info("Successfully deleted analysis_id=%s", analysis_id)
        return True

    def calculate_ats_score(self, resume_text: str) -> float:
        """Calculate a standalone ATS compatibility score for a resume.

        This method performs a lightweight algorithmic evaluation without
        calling the AI engine. Useful for quick checks and real-time feedback.

        Args:
            resume_text: The raw resume text.

        Returns:
            ATS score as a float between 0.0 and 100.0.

        Raises:
            InvalidResumeError: If the resume text is invalid.
        """
        cleaned_text = self._validate_resume_text(resume_text)
        scores = self._calculate_composite_scores(cleaned_text)
        return scores["ats_score"]

    def extract_keywords(self, resume_text: str) -> List[str]:
        """Extract relevant industry keywords found in the resume text.

        Performs a keyword matching against a curated technical and soft-skill
        keyword list. Returns deduplicated, sorted matches.

        Args:
            resume_text: The raw resume text.

        Returns:
            A sorted list of unique matched keywords.

        Raises:
            InvalidResumeError: If the resume text is invalid.
        """
        cleaned_text = self._validate_resume_text(resume_text)
        text_lower = cleaned_text.lower()

        keyword_pool = [
            # Programming Languages
            "python", "javascript", "typescript", "java", "c++", "c#", "go",
            "rust", "ruby", "php", "swift", "kotlin", "scala", "r", "matlab",
            # Web / Frameworks
            "react", "vue", "angular", "svelte", "next.js", "nuxt", "django",
            "flask", "fastapi", "spring", "express", "nest.js", "laravel",
            # Data & ML
            "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
            "pandas", "numpy", "scipy", "scikit-learn", "tensorflow", "pytorch",
            "keras", "xgboost", "lightgbm", "spark", "hadoop", "kafka",
            "machine learning", "deep learning", "nlp", "computer vision",
            "data analysis", "data engineering", "data science", "etl", "bi",
            # Cloud & DevOps
            "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
            "ansible", "jenkins", "github actions", "gitlab ci", "circleci",
            "ci/cd", "microservices", "serverless", "lambda", "ec2", "s3",
            # Methodologies & Soft Skills
            "agile", "scrum", "kanban", "lean", "devops", "sre",
            "leadership", "team management", "project management", "pmp",
            "communication", "problem solving", "critical thinking",
            "collaboration", "mentoring", "stakeholder management",
            # Other Technical
            "rest api", "graphql", "grpc", "websocket", "oauth", "jwt",
            "linux", "unix", "bash", "powershell", "git", "svn",
            "blockchain", "solidity", "smart contracts",
        ]

        matches = {kw for kw in keyword_pool if kw in text_lower}
        return sorted(matches)


# ---------------------------------------------------------------------------
# Singleton Accessors
# ---------------------------------------------------------------------------

_analyzer_service_instance: Optional[ResumeAnalyzerService] = None


def get_analyzer_service() -> ResumeAnalyzerService:
    """Return the singleton instance of ResumeAnalyzerService.

    Lazily initializes the service on first call. Thread-safe in the context
    of Flask's single-process model; for multi-threaded deployments, consider
    wrapping initialization with a threading.Lock.
    """
    global _analyzer_service_instance
    if _analyzer_service_instance is None:
        _analyzer_service_instance = ResumeAnalyzerService()
        logger.info("ResumeAnalyzerService singleton initialized.")
    return _analyzer_service_instance


def get_service() -> ResumeAnalyzerService:
    """Alias for get_analyzer_service().

    Maintains compatibility with route imports that expect get_service().
    """
    return get_analyzer_service()