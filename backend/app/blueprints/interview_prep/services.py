"""
Interview Preparation Service Module
Handles question generation, answer evaluation, feedback, and session management.
Production-ready with comprehensive error handling, logging, and MongoDB integration.
"""

import json
import logging
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field, asdict
from uuid import uuid4

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, request, jsonify

# Local imports (avoid circular imports)
from app.utils.groq_client import get_groq_client
from app.utils.mongo_client import get_mongo_client

logger = logging.getLogger(__name__)


# ============================================================================
# CUSTOM EXCEPTIONS
# ============================================================================

class InterviewPrepError(Exception):
    """Base exception for interview preparation service."""
    pass


class QuestionGenerationError(InterviewPrepError):
    """Raised when question generation fails."""
    pass


class AnswerEvaluationError(InterviewPrepError):
    """Raised when answer evaluation fails."""
    pass


class FeedbackGenerationError(InterviewPrepError):
    """Raised when feedback generation fails."""
    pass


class SessionNotFoundError(InterviewPrepError):
    """Raised when a session is not found."""
    pass


class SessionCreationError(InterviewPrepError):
    """Raised when session creation fails."""
    pass


class UnauthorizedAccessError(InterviewPrepError):
    """Raised when user tries to access another user's session."""
    pass


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class InterviewQuestion:
    """Represents a single interview question."""
    id: str
    question: str
    category: str
    difficulty: str
    expected_keywords: List[str] = field(default_factory=list)
    sample_answer: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class AnswerEvaluation:
    """Represents an evaluation of a user's answer."""
    score: int  # 0-100
    strengths: List[str]
    weaknesses: List[str]
    suggestions: List[str]
    missing_keywords: List[str]
    overall_feedback: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class InterviewFeedback:
    """Represents comprehensive feedback for a session."""
    session_id: str
    overall_score: float
    category_scores: Dict[str, float]
    strengths: List[str]
    areas_for_improvement: List[str]
    recommended_resources: List[str]
    summary: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class InterviewSession:
    """Represents an interview preparation session."""
    session_id: str
    user_id: str
    job_title: str
    company: Optional[str]
    interview_type: str
    questions: List[InterviewQuestion] = field(default_factory=list)
    answers: Dict[str, str] = field(default_factory=dict)
    evaluations: Dict[str, AnswerEvaluation] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "active"  # active, completed, abandoned
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        data['questions'] = [q.to_dict() for q in self.questions]
        data['evaluations'] = {k: v.to_dict() for k, v in self.evaluations.items()}
        return data


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _parse_json_response(response_text: str) -> Optional[Union[Dict, List]]:
    """
    Parse JSON from Groq API response text.
    Handles both dict and list JSON responses.
    """
    if not response_text or not response_text.strip():
        logger.error("Empty response text received from Groq API")
        return None
    
    json_match = re.search(r'```(?:json)?\s*(.*?)\s*```', response_text, re.DOTALL)
    if json_match:
        json_str = json_match.group(1).strip()
    else:
        array_match = re.search(r'(\[.*\])', response_text, re.DOTALL)
        object_match = re.search(r'(\{.*\})', response_text, re.DOTALL)
        if array_match:
            json_str = array_match.group(1).strip()
        elif object_match:
            json_str = object_match.group(1).strip()
        else:
            json_str = response_text.strip()
    
    try:
        parsed = json.loads(json_str)
        if not isinstance(parsed, (dict, list)):
            logger.error(f"Parsed JSON is not dict or list, got: {type(parsed).__name__}")
            return None
        return parsed
    except json.JSONDecodeError as e:
        logger.error(f"JSON parsing failed: {str(e)}. Raw text: {response_text[:200]}...")
        return None
    except Exception as e:
        logger.error(f"Unexpected error parsing JSON: {str(e)}")
        return None


def _validate_object_id(id_str: str, field_name: str = "id") -> ObjectId:
    """
    Validate and convert string to ObjectId.
    """
    if not id_str or not isinstance(id_str, str):
        raise InterviewPrepError(f"{field_name} must be a non-empty string")
    
    try:
        return ObjectId(id_str)
    except InvalidId:
        raise InterviewPrepError(f"Invalid {field_name} format: {id_str}")


# ============================================================================
# CORE SERVICE FUNCTIONS
# ============================================================================

def generate_questions(
    job_title: str,
    interview_type: str = "technical",
    company: Optional[str] = None,
    experience_level: str = "mid",
    num_questions: int = 5,
    categories: Optional[List[str]] = None
) -> List[InterviewQuestion]:
    """
    Generate interview questions using Groq API.
    """
    if not job_title or not job_title.strip():
        raise QuestionGenerationError("Job title is required")
    
    if num_questions < 1 or num_questions > 20:
        raise QuestionGenerationError("Number of questions must be between 1 and 20")
    
    try:
        groq_client = get_groq_client()
        company_context = f" at {company}" if company else ""
        categories_str = f" focusing on: {', '.join(categories)}" if categories else ""
        
        prompt = f"""Generate {num_questions} {interview_type} interview questions for a {experience_level}-level {job_title} position{company_context}{categories_str}.

For each question, provide:
1. A unique ID (q1, q2, etc.)
2. The question text
3. Category (e.g., technical, behavioral, system_design, coding)
4. Difficulty level (easy, medium, hard)
5. Expected keywords in the answer (3-5 keywords)
6. A brief sample answer outline

Return ONLY a JSON array in this exact format:
[
    {{
        "id": "q1",
        "question": "Question text here?",
        "category": "technical",
        "difficulty": "medium",
        "expected_keywords": ["keyword1", "keyword2", "keyword3"],
        "sample_answer": "Brief outline of a good answer"
    }}
]"""
        
        response = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=current_app.config.get('GROQ_MODEL', 'llama-3.1-70b-versatile'),
            temperature=0.7,
            max_tokens=4000,
            timeout=30
        )
        
        response_text = response.choices[0].message.content
        parsed_data = _parse_json_response(response_text)
        
        if parsed_data is None:
            raise QuestionGenerationError("Failed to parse questions from API response")
        
        if isinstance(parsed_data, dict):
            questions_data = parsed_data.get('questions', []) or parsed_data.get('data', [])
            if not questions_data:
                raise QuestionGenerationError("No questions found in API response")
        elif isinstance(parsed_data, list):
            questions_data = parsed_data
        else:
            raise QuestionGenerationError(f"Unexpected response type: {type(parsed_data).__name__}")
        
        questions = []
        for idx, q_data in enumerate(questions_data):
            if not isinstance(q_data, dict):
                logger.warning(f"Skipping invalid question data at index {idx}: {q_data}")
                continue
                
            question = InterviewQuestion(
                id=q_data.get('id', f'q{idx+1}'),
                question=q_data.get('question', 'Unknown question'),
                category=q_data.get('category', 'general'),
                difficulty=q_data.get('difficulty', 'medium'),
                expected_keywords=q_data.get('expected_keywords', []),
                sample_answer=q_data.get('sample_answer')
            )
            questions.append(question)
        
        if not questions:
            raise QuestionGenerationError("No valid questions could be parsed")
        
        logger.info(f"Generated {len(questions)} questions for {job_title}")
        return questions
        
    except InterviewPrepError:
        raise
    except Exception as e:
        logger.error(f"Question generation failed: {str(e)}")
        raise QuestionGenerationError(f"Failed to generate questions: {str(e)}")


def evaluate_answer(
    question: InterviewQuestion,
    user_answer: str,
    job_title: Optional[str] = None
) -> AnswerEvaluation:
    """
    Evaluate a user's answer to an interview question.
    """
    if not user_answer or not user_answer.strip():
        raise AnswerEvaluationError("Answer cannot be empty")
    
    if not question or not question.question:
        raise AnswerEvaluationError("Question is required")
    
    try:
        groq_client = get_groq_client()
        job_context = f" for a {job_title} position" if job_title else ""
        
        prompt = f"""Evaluate this interview answer{job_context}.

Question: {question.question}
Category: {question.category}
Difficulty: {question.difficulty}
Expected keywords: {', '.join(question.expected_keywords)}

User's Answer:
{user_answer}

Provide a detailed evaluation as JSON with these exact fields:
{{
    "score": <number 0-100>,
    "strengths": ["strength1", "strength2"],
    "weaknesses": ["weakness1", "weakness2"],
    "suggestions": ["suggestion1", "suggestion2"],
    "missing_keywords": ["keyword1", "keyword2"],
    "overall_feedback": "Brief overall assessment"
}}

Score criteria:
- 90-100: Excellent, comprehensive answer
- 70-89: Good answer with minor gaps
- 50-69: Adequate but missing key points
- 30-49: Poor, major gaps
- 0-29: Very poor or irrelevant"""
        
        response = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=current_app.config.get('GROQ_MODEL', 'llama-3.1-70b-versatile'),
            temperature=0.3,
            max_tokens=2000,
            timeout=30
        )
        
        response_text = response.choices[0].message.content
        parsed_data = _parse_json_response(response_text)
        
        if parsed_data is None or not isinstance(parsed_data, dict):
            raise AnswerEvaluationError("Failed to parse evaluation from API response")
        
        score = parsed_data.get('score', 0)
        try:
            score = int(score)
            score = max(0, min(100, score))
        except (ValueError, TypeError):
            score = 0
        
        evaluation = AnswerEvaluation(
            score=score,
            strengths=parsed_data.get('strengths', []),
            weaknesses=parsed_data.get('weaknesses', []),
            suggestions=parsed_data.get('suggestions', []),
            missing_keywords=parsed_data.get('missing_keywords', []),
            overall_feedback=parsed_data.get('overall_feedback', 'No feedback available')
        )
        
        logger.info(f"Answer evaluated with score: {evaluation.score}")
        return evaluation
        
    except InterviewPrepError:
        raise
    except Exception as e:
        logger.error(f"Answer evaluation failed: {str(e)}")
        raise AnswerEvaluationError(f"Failed to evaluate answer: {str(e)}")


def generate_feedback(
    session_id: str,
    evaluations: List[AnswerEvaluation],
    questions: List[InterviewQuestion]
) -> InterviewFeedback:
    """
    Generate comprehensive feedback for an interview session.
    """
    if not evaluations:
        raise FeedbackGenerationError("No evaluations provided")
    
    if len(evaluations) != len(questions):
        logger.warning(f"Mismatch: {len(evaluations)} evaluations for {len(questions)} questions")
    
    try:
        category_scores = {}
        total_score = 0
        
        for eval_obj, question in zip(evaluations, questions):
            total_score += eval_obj.score
            cat = question.category
            if cat not in category_scores:
                category_scores[cat] = []
            category_scores[cat].append(eval_obj.score)
        
        for cat in category_scores:
            category_scores[cat] = round(sum(category_scores[cat]) / len(category_scores[cat]), 2)
        
        overall_score = round(total_score / len(evaluations), 2) if evaluations else 0
        
        all_strengths = []
        all_weaknesses = []
        all_suggestions = []
        
        for eval_obj in evaluations:
            all_strengths.extend(eval_obj.strengths)
            all_weaknesses.extend(eval_obj.weaknesses)
            all_suggestions.extend(eval_obj.suggestions)
        
        unique_strengths = list(set(all_strengths))[:5]
        unique_weaknesses = list(set(all_weaknesses))[:5]
        
        groq_client = get_groq_client()
        
        summary_prompt = f"""Create a brief interview performance summary based on:
Overall Score: {overall_score}/100
Category Scores: {json.dumps(category_scores)}
Top Strengths: {', '.join(unique_strengths[:3])}
Top Areas to Improve: {', '.join(unique_weaknesses[:3])}

Provide a 2-3 sentence encouraging but honest summary."""
        
        response = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": summary_prompt}],
            model=current_app.config.get('GROQ_MODEL', 'llama-3.1-70b-versatile'),
            temperature=0.7,
            max_tokens=500,
            timeout=20
        )
        
        summary = response.choices[0].message.content.strip()
        
        resources_prompt = f"""Based on these weak areas: {', '.join(unique_weaknesses[:3])}, 
suggest 3 specific learning resources (books, courses, or websites) to improve.
Return as a JSON array of strings."""
        
        resources_response = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": resources_prompt}],
            model=current_app.config.get('GROQ_MODEL', 'llama-3.1-70b-versatile'),
            temperature=0.7,
            max_tokens=500,
            timeout=20
        )
        
        resources_text = resources_response.choices[0].message.content
        resources_data = _parse_json_response(resources_text)
        
        if isinstance(resources_data, list):
            recommended_resources = [str(r) for r in resources_data[:5]]
        else:
            recommended_resources = [
                "Practice more coding problems on LeetCode",
                "Review system design fundamentals",
                "Study behavioral interview STAR method"
            ]
        
        feedback = InterviewFeedback(
            session_id=session_id,
            overall_score=overall_score,
            category_scores=category_scores,
            strengths=unique_strengths,
            areas_for_improvement=unique_weaknesses,
            recommended_resources=recommended_resources,
            summary=summary
        )
        
        logger.info(f"Feedback generated for session {session_id}")
        return feedback
        
    except InterviewPrepError:
        raise
    except Exception as e:
        logger.error(f"Feedback generation failed: {str(e)}")
        raise FeedbackGenerationError(f"Failed to generate feedback: {str(e)}")


# ============================================================================
# SESSION MANAGEMENT
# ============================================================================

def create_session(
    user_id: str,
    job_title: str,
    interview_type: str,
    company: Optional[str] = None,
    questions: Optional[List[InterviewQuestion]] = None
) -> InterviewSession:
    """
    Create a new interview preparation session.
    """
    if not user_id or not user_id.strip():
        raise SessionCreationError("User ID is required")
    
    if not job_title or not job_title.strip():
        raise SessionCreationError("Job title is required")
    
    try:
        user_object_id = _validate_object_id(user_id, "user_id")
        
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        sessions_collection = db.interview_sessions
        
        session_id = str(uuid4())
        
        session = InterviewSession(
            session_id=session_id,
            user_id=user_id,
            job_title=job_title.strip(),
            company=company.strip() if company else None,
            interview_type=interview_type.strip(),
            questions=questions or []
        )
        
        session_data = session.to_dict()
        session_data['user_id'] = user_object_id
        
        result = sessions_collection.insert_one(session_data)
        
        if not result.inserted_id:
            raise SessionCreationError("Failed to insert session into database")
        
        logger.info(f"Session created: {session_id} for user {user_id}")
        return session
        
    except InterviewPrepError:
        raise
    except Exception as e:
        logger.error(f"Session creation failed: {str(e)}")
        raise SessionCreationError(f"Failed to create session: {str(e)}")


def get_session(session_id: str, user_id: str) -> InterviewSession:
    """
    Retrieve a session by ID with user ownership verification.
    """
    if not session_id or not session_id.strip():
        raise SessionNotFoundError("Session ID is required")
    
    if not user_id or not user_id.strip():
        raise InterviewPrepError("User ID is required")
    
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        sessions_collection = db.interview_sessions
        
        session_data = sessions_collection.find_one({"session_id": session_id})
        
        if not session_data:
            raise SessionNotFoundError(f"Session not found: {session_id}")
        
        stored_user_id = session_data.get('user_id')
        if isinstance(stored_user_id, ObjectId):
            stored_user_id = str(stored_user_id)
        
        if stored_user_id != user_id:
            logger.warning(f"Unauthorized access attempt: user {user_id} tried to access session {session_id}")
            raise UnauthorizedAccessError("You do not have permission to access this session")
        
        questions = [
            InterviewQuestion(
                id=q.get('id', ''),
                question=q.get('question', ''),
                category=q.get('category', 'general'),
                difficulty=q.get('difficulty', 'medium'),
                expected_keywords=q.get('expected_keywords', []),
                sample_answer=q.get('sample_answer')
            )
            for q in session_data.get('questions', [])
        ]
        
        evaluations = {}
        evals_data = session_data.get('evaluations', {})
        for q_id, eval_data in evals_data.items():
            if isinstance(eval_data, dict):
                evaluations[q_id] = AnswerEvaluation(
                    score=eval_data.get('score', 0),
                    strengths=eval_data.get('strengths', []),
                    weaknesses=eval_data.get('weaknesses', []),
                    suggestions=eval_data.get('suggestions', []),
                    missing_keywords=eval_data.get('missing_keywords', []),
                    overall_feedback=eval_data.get('overall_feedback', '')
                )
        
        session = InterviewSession(
            session_id=session_data.get('session_id', session_id),
            user_id=user_id,
            job_title=session_data.get('job_title', ''),
            company=session_data.get('company'),
            interview_type=session_data.get('interview_type', 'technical'),
            questions=questions,
            answers=session_data.get('answers', {}),
            evaluations=evaluations,
            status=session_data.get('status', 'active')
        )
        
        created_at = session_data.get('created_at')
        if isinstance(created_at, str):
            session.created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
        elif isinstance(created_at, datetime):
            session.created_at = created_at
        
        updated_at = session_data.get('updated_at')
        if isinstance(updated_at, str):
            session.updated_at = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
        elif isinstance(updated_at, datetime):
            session.updated_at = updated_at
        
        return session
        
    except InterviewPrepError:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve session: {str(e)}")
        raise SessionNotFoundError(f"Failed to retrieve session: {str(e)}")


def update_session_answer(
    session_id: str,
    user_id: str,
    question_id: str,
    answer: str,
    evaluation: Optional[AnswerEvaluation] = None
) -> InterviewSession:
    """
    Update a session with a new answer and optional evaluation.
    """
    session = get_session(session_id, user_id)
    
    session.answers[question_id] = answer
    
    if evaluation:
        session.evaluations[question_id] = evaluation
    
    session.updated_at = datetime.now(timezone.utc)
    
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        sessions_collection = db.interview_sessions
        
        update_data = {
            "answers": session.answers,
            "updated_at": session.updated_at
        }
        
        if evaluation:
            eval_dict = {
                question_id: {
                    "score": evaluation.score,
                    "strengths": evaluation.strengths,
                    "weaknesses": evaluation.weaknesses,
                    "suggestions": evaluation.suggestions,
                    "missing_keywords": evaluation.missing_keywords,
                    "overall_feedback": evaluation.overall_feedback
                }
            }
            update_data["evaluations"] = eval_dict
        
        sessions_collection.update_one(
            {"session_id": session_id},
            {"$set": update_data}
        )
        
        logger.info(f"Session {session_id} updated with answer for question {question_id}")
        return session
        
    except Exception as e:
        logger.error(f"Failed to update session: {str(e)}")
        raise InterviewPrepError(f"Failed to update session: {str(e)}")


def get_session_history(user_id: str, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
    """
    Get session history for a user.
    """
    if not user_id or not user_id.strip():
        raise InterviewPrepError("User ID is required")
    
    if limit < 1 or limit > 100:
        limit = 20
    
    if offset < 0:
        offset = 0
    
    try:
        user_object_id = _validate_object_id(user_id, "user_id")
        
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        sessions_collection = db.interview_sessions
        
        cursor = sessions_collection.find(
            {"user_id": user_object_id}
        ).sort("created_at", -1).skip(offset).limit(limit)
        
        history = []
        for session_data in cursor:
            total_questions = len(session_data.get('questions', []))
            answered_questions = len(session_data.get('answers', {}))
            progress = round((answered_questions / total_questions * 100), 2) if total_questions > 0 else 0
            
            history.append({
                "session_id": session_data.get('session_id'),
                "job_title": session_data.get('job_title'),
                "company": session_data.get('company'),
                "interview_type": session_data.get('interview_type'),
                "status": session_data.get('status', 'active'),
                "progress": progress,
                "total_questions": total_questions,
                "answered_questions": answered_questions,
                "created_at": session_data.get('created_at'),
                "updated_at": session_data.get('updated_at')
            })
        
        return history
        
    except InterviewPrepError:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve session history: {str(e)}")
        raise InterviewPrepError(f"Failed to retrieve history: {str(e)}")


def complete_session(session_id: str, user_id: str) -> InterviewSession:
    """
    Mark a session as completed.
    """
    session = get_session(session_id, user_id)
    session.status = "completed"
    session.updated_at = datetime.now(timezone.utc)
    
    try:
        mongo_client = get_mongo_client()
        db = mongo_client[current_app.config.get('MONGO_DB_NAME', 'prompt_doctor_pro')]
        sessions_collection = db.interview_sessions
        
        sessions_collection.update_one(
            {"session_id": session_id},
            {"$set": {
                "status": "completed",
                "updated_at": session.updated_at
            }}
        )
        
        logger.info(f"Session {session_id} marked as completed")
        return session
        
    except Exception as e:
        logger.error(f"Failed to complete session: {str(e)}")
        raise InterviewPrepError(f"Failed to complete session: {str(e)}")


# ============================================================================
# SERVICE FACTORY
# ============================================================================

class InterviewPrepService:
    """
    Main service class that encapsulates all interview preparation functionality.
    This avoids circular imports and provides a clean interface for routes.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def generate_questions(self, *args, **kwargs):
        return generate_questions(*args, **kwargs)
    
    def evaluate_answer(self, *args, **kwargs):
        return evaluate_answer(*args, **kwargs)
    
    def generate_feedback(self, *args, **kwargs):
        return generate_feedback(*args, **kwargs)
    
    def create_session(self, *args, **kwargs):
        return create_session(*args, **kwargs)
    
    def get_session(self, *args, **kwargs):
        return get_session(*args, **kwargs)
    
    def update_session_answer(self, *args, **kwargs):
        return update_session_answer(*args, **kwargs)
    
    def get_session_history(self, *args, **kwargs):
        return get_session_history(*args, **kwargs)
    
    def complete_session(self, *args, **kwargs):
        return complete_session(*args, **kwargs)


# Singleton instance
_prep_service_instance: Optional[InterviewPrepService] = None


def get_prep_service() -> InterviewPrepService:
    """
    Get or create the interview preparation service singleton.
    
    Returns:
        InterviewPrepService instance
    """
    global _prep_service_instance
    if _prep_service_instance is None:
        _prep_service_instance = InterviewPrepService()
    return _prep_service_instance