"""
Services Module for Prompt Comparison.

Implements core domain scoring, ranking logic, Groq LLM evaluations,
and MongoDB persistence mapping for multi-prompt analysis structures.
"""

import os
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Type, TypeVar, Union
import json
from bson import ObjectId
from groq import Groq
from flask import current_app
from app.utils.mongo_client import get_mongo_client

logger = logging.getLogger(__name__)

T = TypeVar("T", bound="PromptComparisonRecord")

# ==============================================================================
# CUSTOM EXCEPTIONS
# ==============================================================================

class ComparisonServiceError(Exception):
    """Base exception for prompt comparison domain execution anomalies."""
    pass

class ComparisonNotFoundError(ComparisonServiceError):
    """Raised when a specific execution payload log does not exist."""
    pass

class InvalidPayloadError(ComparisonServiceError):
    """Raised when provided evaluation validation arrays fail sanity limits."""
    pass


# ==============================================================================
# DOMAIN DATA STRUCTURES
# ==============================================================================

@dataclass
class PromptScore:
    """Represents segmented metrics breakdown for an individual prompt."""
    prompt_text: str
    clarity: int          # 0 - 100
    specificity: int      # 0 - 100
    completeness: int     # 0 - 100
    structure: int        # 0 - 100
    effectiveness: int    # 0 - 100
    ai_readiness: int     # 0 - 100
    overall_score: int    # 0 - 100
    feedback: str

@dataclass
class PromptComparisonRecord:
    """Represents a complete benchmark transaction audit trace package."""
    user_id: ObjectId
    prompts: List[str]
    scores: List[Dict[str, Any]]
    ranking: List[int]
    winner: int
    _id: Optional[ObjectId] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_bson(self) -> Dict[str, Any]:
        """Converts instance structures to native BSON maps for MongoDB storage."""
        data = asdict(self)
        data.pop("_id", None)
        data["user_id"] = self.user_id
        data["created_at"] = self.created_at
        return data

    @classmethod
    def from_bson(cls: Type[T], data: Dict[str, Any]) -> T:
        """Constructs an initialized dataclass mapping from a raw MongoDB document."""
        copied = data.copy()
        record_id = copied.pop("_id", None)
        
        # Ensure datetimes are timezone-aware
        created_at = copied.get("created_at", datetime.now(timezone.utc))
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        copied["created_at"] = created_at
        
        if isinstance(copied.get("user_id"), str):
            copied["user_id"] = ObjectId(copied["user_id"])
            
        instance = cls(**copied)
        instance._id = record_id
        return instance

    def to_response_dict(self) -> Dict[str, Any]:
        """Formats internal engine state variables into clean serializable API maps."""
        return {
            "comparison_id": str(self._id) if self._id else None,
            "user_id": str(self.user_id),
            "prompts": self.prompts,
            "scores": self.scores,
            "ranking": self.ranking,
            "winner": self.winner,
            "created_at": self.created_at.isoformat()
        }


# ==============================================================================
# PROMPT COMPARISON SERVICE LAYER
# ==============================================================================

class PromptComparisonService:
    """Orchestrates algorithmic grading matrices and handles history persistence layers."""

    @classmethod
    def _get_collection(cls) -> Any:
        """Dynamically references MongoDB collection vectors via lazy app configs."""
        client = get_mongo_client()
        db_name = current_app.config.get("MONGO_DB_NAME", "prompt_doctor_pro")
        return client[db_name].prompt_comparisons

    @classmethod
    def _get_groq_client(cls) -> Groq:
        """Initializes an ephemeral Groq client from environment context vectors."""
        api_key = current_app.config.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ComparisonServiceError("System configuration failure: Missing GROQ_API_KEY value.")
        return Groq(api_key=api_key)

    @classmethod
    def _evaluate_via_llm(cls, client: Groq, prompt: str) -> PromptScore:
        """Issues analytical parsing payloads against internal Groq inference runners."""
        system_instructions = (
            "You are an expert AI prompt engineer. Analyze the provided prompt string exactly based on "
            "the structural parameters requested. Return a raw, single-line JSON map containing keys: "
            "'clarity', 'specificity', 'completeness', 'structure', 'effectiveness', 'ai_readiness', "
            "'overall_score', and 'feedback'. Operational criteria scores must span exactly 0 to 100 as integers. "
            "Do not return markdown format wrappers or conversational commentary."
        )
        
        try:
            chat_completion = client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_instructions},
                    {"role": "user", "content": f"Analyze this prompt: '{prompt}'"}
                ],
                model="llama3-70b-8192",
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            raw_content = chat_completion.choices[0].message.content
            metrics = json.loads(raw_content)
            
            return PromptScore(
                prompt_text=prompt,
                clarity=int(metrics.get("clarity", 0)),
                specificity=int(metrics.get("specificity", 0)),
                completeness=int(metrics.get("completeness", 0)),
                structure=int(metrics.get("structure", 0)),
                effectiveness=int(metrics.get("effectiveness", 0)),
                ai_readiness=int(metrics.get("ai_readiness", 0)),
                overall_score=int(metrics.get("overall_score", 0)),
                feedback=str(metrics.get("feedback", "No validation notes recorded."))
            )
        except Exception as e:
            logger.error(f"Inference processing engine error: {str(e)}")
            # Fail-soft safe baseline instantiation values to guarantee continuity
            return PromptScore(prompt, 0, 0, 0, 0, 0, 0, 0, f"Analysis aborted due to external parser issues: {str(e)}")

    @classmethod
    def compare_prompts(cls, user_id_str: str, prompts: List[str]) -> PromptComparisonRecord:
        """Analyzes an array of prompt candidates to calculate relative ranking indexes."""
        if not prompts or len(prompts) < 2:
            raise InvalidPayloadError("Comparison pipelines require at least two prompt variables.")
        if len(prompts) > 5:
            raise InvalidPayloadError("Comparison execution configurations cap collections at 5 prompts maximum.")

        try:
            user_id = ObjectId(user_id_str)
        except Exception:
            raise InvalidPayloadError("Malformed parameter token value: Not a valid Hex ObjectId shape.")

        groq_client = cls._get_groq_client()
        scored_profiles: List[PromptScore] = []
        
        for p in prompts:
            profile = cls._evaluate_via_llm(groq_client, p)
            scored_profiles.append(profile)

        # Map list elements directly into structured scores for parsing
        serialized_scores = [asdict(sp) for sp in scored_profiles]
        
        # Calculate dynamic ranking values sorted by absolute tracking scores descending
        indexed_scores = list(enumerate(scored_profiles))
        indexed_scores.sort(key=lambda x: x[1].overall_score, reverse=True)
        
        ranking_array = [0] * len(prompts)
        for rank_pos, (original_index, _) in enumerate(indexed_scores):
            ranking_array[original_index] = rank_pos + 1

        winner_index = indexed_scores[0][0]
        
        record = PromptComparisonRecord(
            user_id=user_id,
            prompts=prompts,
            scores=serialized_scores,
            ranking=ranking_array,
            winner=winner_index
        )
        
        return cls.save_comparison(record)

    @classmethod
    def rank_prompts(cls, prompts: List[str]) -> Dict[str, Any]:
        """Provides an ephemeral comparison run, bypassing permanent structural persistence pools."""
        if not prompts or len(prompts) < 2:
            raise InvalidPayloadError("Ranking pipelines require at least two prompt items.")
            
        groq_client = cls._get_groq_client()
        profiles = [asdict(cls._evaluate_via_llm(groq_client, p)) for p in prompts]
        
        indexed = list(enumerate(profiles))
        indexed.sort(key=lambda x: x[1]["overall_score"], reverse=True)
        
        ranking = [0] * len(prompts)
        for positional_rank, (orig_idx, _) in enumerate(indexed):
            ranking[orig_idx] = positional_rank + 1
            
        return {
            "scores": profiles,
            "ranking": ranking,
            "winner": indexed[0][0]
        }

    @classmethod
    def analyze_batch(cls, user_id_str: str, batch_payloads: List[List[str]]) -> List[Dict[str, Any]]:
        """Processes a collection of discrete comparative prompts in a single batch operation."""
        if not batch_payloads:
            raise InvalidPayloadError("Batch matrices parameters cannot pass uninitialized or empty shapes.")
            
        aggregated_results: List[Dict[str, Any]] = []
        for sequence in batch_payloads:
            try:
                record = cls.compare_prompts(user_id_str, sequence)
                aggregated_results.append(record.to_response_dict())
            except Exception as inner_error:
                logger.error(f"Batch element analysis row aborted structural computation loop: {str(inner_error)}")
                aggregated_results.append({"error": str(inner_error), "prompts": sequence})
                
        return aggregated_results

    @classmethod
    def save_comparison(cls, record: PromptComparisonRecord) -> PromptComparisonRecord:
        """Inserts evaluation audit models securely within the backing datastore layer."""
        collection = cls._get_collection()
        bson_payload = record.to_bson()
        
        try:
            result = collection.insert_one(bson_payload)
            record._id = result.inserted_id
            return record
        except Exception as database_error:
            logger.error(f"Low level document creation sync crash: {str(database_error)}")
            raise ComparisonServiceError(f"Database write engine execution failure occurred: {str(database_error)}")

    @classmethod
    def get_comparison(cls, comparison_id_str: str) -> PromptComparisonRecord:
        """Resolves target historical execution logs using unique lookup identifiers."""
        try:
            oid = ObjectId(comparison_id_str)
        except Exception:
            raise InvalidPayloadError("The requested identification token sequence is an invalid ObjectId format.")

        doc = cls._get_collection().find_one({"_id": oid})
        if not doc:
            raise ComparisonNotFoundError(f"No snapshot file records match target search: {comparison_id_str}")
            
        return PromptComparisonRecord.from_bson(doc)

    @classmethod
    def get_history(cls, user_id_str: str, limit: int = 20, skip: int = 0) -> List[PromptComparisonRecord]:
        """Paginates historical calculation summaries linked directly to an administrative user footprint."""
        try:
            uid = ObjectId(user_id_str)
        except Exception:
            raise InvalidPayloadError("The requesting authentication token sequence is an invalid ObjectId format.")

        cursor = cls._get_collection().find({"user_id": uid}).sort("created_at", -1).skip(skip).limit(limit)
        return [PromptComparisonRecord.from_bson(document) for document in cursor]