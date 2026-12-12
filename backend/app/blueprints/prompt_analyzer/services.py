"""
Prompt Doctor Pro - Prompt Analyzer Services Module

This module provides production-ready prompt quality analysis using a
hybrid approach: LLM-based semantic analysis (via Groq) combined with
statistical scoring (via Scikit-learn, Pandas, NumPy).

Features:
    - Prompt Quality Score (composite 0-100)
    - Clarity Score (linguistic clarity metrics)
    - Specificity Score (detail and precision level)
    - Context Score (background information sufficiency)
    - Structure Score (organization and formatting)
    - AI Readiness Score (optimization for LLM consumption)
    - Intent Detection (classification of user purpose)

Methods:
    - analyze_prompt(): Full comprehensive analysis
    - score_prompt(): Numerical scoring only
    - detect_intent(): Intent classification
    - generate_recommendations(): Actionable improvement suggestions

Dependencies:
    - app.services.groq_client (Groq API integration)
    - scikit-learn (TF-IDF, cosine similarity, feature extraction)
    - pandas (structured data handling)
    - numpy (numerical computations)

Author: Prompt Doctor Pro Team
"""

import logging
import re
import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler

from app.services.groq_client import get_groq_client, GroqClientError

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

class PromptAnalyzerError(Exception):
    """Base exception for prompt analyzer errors."""
    def __init__(self, message: str, code: str = 'ANALYZER_ERROR', details: Optional[Dict] = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)


class AnalysisFailedError(PromptAnalyzerError):
    """Raised when LLM analysis fails."""
    pass


class ScoringError(PromptAnalyzerError):
    """Raised when statistical scoring computation fails."""
    pass


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class PromptScores:
    """
    Structured container for all prompt quality scores.
    
    All scores range from 0.0 to 100.0 for consistency.
    """
    quality_score: float = 0.0          # Composite overall quality
    clarity_score: float = 0.0         # Linguistic clarity and readability
    specificity_score: float = 0.0     # Level of detail and precision
    context_score: float = 0.0         # Background information sufficiency
    structure_score: float = 0.0       # Organization and formatting
    ai_readiness_score: float = 0.0    # Optimization for LLM consumption
    
    def to_dict(self) -> Dict[str, float]:
        """Convert scores to dictionary with rounded values."""
        return {
            k: round(v, 2) for k, v in asdict(self).items()
        }


@dataclass
class IntentResult:
    """
    Structured container for intent detection results.
    """
    primary_intent: str = "unknown"
    confidence: float = 0.0
    secondary_intents: List[Dict[str, Any]] = None
    intent_categories: List[str] = None
    
    def __post_init__(self):
        if self.secondary_intents is None:
            self.secondary_intents = []
        if self.intent_categories is None:
            self.intent_categories = []
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'primary_intent': self.primary_intent,
            'confidence': round(self.confidence, 4),
            'secondary_intents': self.secondary_intents,
            'intent_categories': self.intent_categories
        }


@dataclass
class AnalysisResult:
    """
    Complete analysis result container.
    """
    prompt_text: str = ""
    scores: Optional[PromptScores] = None
    intent: Optional[IntentResult] = None
    recommendations: List[str] = None
    metadata: Dict[str, Any] = None
    raw_analysis: Optional[str] = None
    
    def __post_init__(self):
        if self.scores is None:
            self.scores = PromptScores()
        if self.recommendations is None:
            self.recommendations = []
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert complete analysis to structured dictionary."""
        return {
            'success': True,
            'prompt_summary': {
                'length': len(self.prompt_text),
                'word_count': len(self.prompt_text.split()),
                'character_count': len(self.prompt_text)
            },
            'scores': self.scores.to_dict() if self.scores else {},
            'intent': self.intent.to_dict() if self.intent else {},
            'recommendations': self.recommendations,
            'metadata': self.metadata,
            'raw_llm_analysis': self.raw_analysis
        }


# =============================================================================
# STATISTICAL ANALYSIS ENGINE
# =============================================================================

class StatisticalAnalyzer:
    """
    Statistical prompt analysis using Scikit-learn, Pandas, and NumPy.
    
    Provides objective, reproducible metrics independent of LLM calls.
    """
    
    # Reference corpus of high-quality prompts for comparison
    REFERENCE_PROMPTS = [
        "Explain the concept of machine learning, including supervised and unsupervised learning, with specific examples and practical applications in healthcare and finance.",
        "Write a Python function that takes a list of integers and returns a sorted list using the quicksort algorithm. Include time complexity analysis and unit tests.",
        "Analyze the following sales data for Q1 2024: revenue by region, top-performing products, customer acquisition cost trends, and month-over-month growth rates. Provide actionable insights.",
        "Create a detailed project plan for migrating a monolithic application to microservices. Include timeline, risk assessment, team structure, technology stack recommendations, and migration phases.",
        "Compare and contrast renewable energy sources (solar, wind, hydroelectric) in terms of efficiency, cost, environmental impact, and scalability for urban deployment in 2024."
    ]
    
    # Intent keyword mappings for rule-based classification
    INTENT_KEYWORDS = {
        'explanation': ['explain', 'describe', 'what is', 'how does', 'why is', 'clarify', 'elaborate'],
        'creation': ['write', 'create', 'generate', 'build', 'design', 'develop', 'draft', 'compose'],
        'analysis': ['analyze', 'evaluate', 'assess', 'compare', 'contrast', 'review', 'examine', 'investigate'],
        'code': ['code', 'function', 'algorithm', 'program', 'script', 'implement', 'debug', 'refactor'],
        'summarization': ['summarize', 'summarise', 'tl;dr', 'brief', 'overview', 'condense', 'synopsis'],
        'translation': ['translate', 'convert', 'transliterate', 'localize', 'adapt language'],
        'reasoning': ['solve', 'calculate', 'prove', 'deduce', 'infer', 'reason', 'logic', 'step by step'],
        'creative': ['story', 'poem', 'creative', 'imagine', 'fiction', 'narrative', 'scenario'],
        'instruction': ['how to', 'steps', 'guide', 'tutorial', 'instructions', 'procedure', 'walkthrough']
    }
    
    def __init__(self):
        """Initialize statistical analyzers and reference vectors."""
        self._init_reference_vectors()
        self.scaler = MinMaxScaler(feature_range=(0, 100))
    
    def _init_reference_vectors(self):
        """Pre-compute TF-IDF vectors for reference corpus."""
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),
            max_features=1000
        )
        self.reference_matrix = self.vectorizer.fit_transform(self.REFERENCE_PROMPTS)
        logger.debug("Statistical analyzer reference vectors initialized")
    
    def compute_clarity_score(self, prompt: str) -> float:
        """
        Compute clarity score based on linguistic metrics.
        
        Factors:
        - Average sentence length (shorter = clearer)
        - Lexical diversity (word variety)
        - Presence of ambiguous terms
        - Punctuation correctness
        """
        sentences = re.split(r'[.!?]+', prompt)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
        
        words = prompt.split()
        if not words:
            return 0.0
        
        # Metric 1: Sentence length (optimal: 10-20 words)
        avg_sentence_length = len(words) / len(sentences)
        sentence_score = max(0, 100 - abs(avg_sentence_length - 15) * 5)
        
        # Metric 2: Lexical diversity (type-token ratio)
        unique_words = set(w.lower() for w in words)
        lexical_diversity = len(unique_words) / len(words) if words else 0
        diversity_score = min(lexical_diversity * 200, 100)  # Scale to 0-100
        
        # Metric 3: Ambiguous term penalty
        ambiguous_terms = ['it', 'this', 'that', 'thing', 'stuff', 'something', 'someone']
        ambiguous_count = sum(1 for w in words if w.lower() in ambiguous_terms)
        ambiguity_penalty = min(ambiguous_count * 10, 50)
        
        # Metric 4: Punctuation balance
        punctuation_ratio = len(re.findall(r'[.,;:!?]', prompt)) / len(prompt)
        punctuation_score = 100 if 0.02 <= punctuation_ratio <= 0.15 else 70
        
        # Composite score
        clarity = (sentence_score * 0.3 + diversity_score * 0.3 + 
                   (100 - ambiguity_penalty) * 0.2 + punctuation_score * 0.2)
        
        return round(clarity, 2)
    
    def compute_specificity_score(self, prompt: str) -> float:
        """
        Compute specificity score based on detail density.
        
        Factors:
        - Named entities (dates, numbers, proper nouns)
        - Quantitative terms
        - Domain-specific vocabulary
        - Action verbs with objects
        """
        words = prompt.split()
        if not words:
            return 0.0
        
        # Metric 1: Numerical content (dates, numbers, percentages)
        numbers = len(re.findall(r'\d+', prompt))
        number_score = min(numbers * 15, 100)
        
        # Metric 2: Named entity indicators (capitalized words not at start)
        text_body = ' '.join(words[1:]) if len(words) > 1 else prompt
        capitalized = len(re.findall(r'\b[A-Z][a-z]+\b', text_body))
        entity_score = min(capitalized * 10, 100)
        
        # Metric 3: Specific action verbs
        action_verbs = ['generate', 'analyze', 'compare', 'implement', 'calculate', 
                       'evaluate', 'create', 'design', 'build', 'optimize', 'refactor']
        action_count = sum(1 for w in words if w.lower() in action_verbs)
        action_score = min(action_count * 20, 100)
        
        # Metric 4: Qualifying adjectives/adverbs
        qualifiers = ['specific', 'detailed', 'comprehensive', 'step-by-step', 'exactly',
                     'precisely', 'thorough', 'in-depth', 'systematic', 'structured']
        qualifier_count = sum(1 for w in words if w.lower() in qualifiers)
        qualifier_score = min(qualifier_count * 25, 100)
        
        specificity = (number_score * 0.25 + entity_score * 0.25 + 
                      action_score * 0.25 + qualifier_score * 0.25)
        
        return round(specificity, 2)
    
    def compute_context_score(self, prompt: str) -> float:
        """
        Compute context sufficiency score.
        
        Factors:
        - Background information indicators
        - Constraint specifications
        - Audience/target specification
        - Format/output specification
        """
        words = prompt.lower().split()
        if not words:
            return 0.0
        
        # Metric 1: Background markers
        background_markers = ['context', 'background', 'given', 'assuming', 'considering',
                             'based on', 'using', 'with', 'including', 'provided']
        background_score = min(sum(1 for m in background_markers if m in prompt.lower()) * 15, 100)
        
        # Metric 2: Constraint indicators
        constraints = ['must', 'should', 'required', 'limit', 'constraint', 'only', 
                      'maximum', 'minimum', 'at least', 'at most', 'within']
        constraint_score = min(sum(1 for c in constraints if c in prompt.lower()) * 15, 100)
        
        # Metric 3: Audience specification
        audience_markers = ['for', 'audience', 'target', 'beginner', 'expert', 'professional',
                           'developer', 'student', 'manager', 'stakeholder']
        audience_score = min(sum(1 for a in audience_markers if a in prompt.lower()) * 20, 100)
        
        # Metric 4: Output format specification
        format_markers = ['format', 'json', 'markdown', 'table', 'list', 'bullet points',
                         'paragraph', 'essay', 'report', 'summary', 'code block', 'diagram']
        format_score = min(sum(1 for f in format_markers if f in prompt.lower()) * 20, 100)
        
        context = (background_score * 0.25 + constraint_score * 0.25 + 
                  audience_score * 0.25 + format_score * 0.25)
        
        return round(context, 2)
    
    def compute_structure_score(self, prompt: str) -> float:
        """
        Compute structural organization score.
        
        Factors:
        - Sectioning (headers, numbered lists, bullet points)
        - Logical connectors
        - Paragraph organization
        - Special formatting (quotes, code blocks, separators)
        """
        # Metric 1: List structure indicators
        list_items = len(re.findall(r'^\s*[-*•]\s', prompt, re.MULTILINE))
        numbered_items = len(re.findall(r'^\s*\d+[.)]\s', prompt, re.MULTILINE))
        list_score = min((list_items + numbered_items) * 15, 100)
        
        # Metric 2: Sectioning (headers, separators)
        headers = len(re.findall(r'#{1,3}\s', prompt))
        separators = len(re.findall(r'[-=]{3,}', prompt))
        section_score = min((headers + separators) * 20, 100)
        
        # Metric 3: Logical connectors
        connectors = ['first', 'second', 'third', 'then', 'next', 'finally', 'additionally',
                     'furthermore', 'however', 'therefore', 'consequently', 'meanwhile']
        connector_count = sum(1 for c in connectors if c in prompt.lower())
        connector_score = min(connector_count * 15, 100)
        
        # Metric 4: Paragraph structure (optimal: 2-4 paragraphs)
        paragraphs = [p.strip() for p in prompt.split('\n\n') if p.strip()]
        paragraph_count = len(paragraphs)
        paragraph_score = 100 if 2 <= paragraph_count <= 4 else max(0, 100 - abs(paragraph_count - 3) * 20)
        
        structure = (list_score * 0.25 + section_score * 0.25 + 
                    connector_score * 0.25 + paragraph_score * 0.25)
        
        return round(structure, 2)
    
    def compute_ai_readiness_score(self, prompt: str, clarity: float, 
                                   specificity: float, context: float, structure: float) -> float:
        """
        Compute AI readiness score based on LLM optimization principles.
        
        Combines component scores with corpus similarity and prompt engineering best practices.
        
        Factors:
        - Component score average
        - Similarity to high-quality reference prompts
        - Presence of role assignment
        - Presence of output delimiters
        - Few-shot example indicators
        """
        # Base score from components
        base_score = np.mean([clarity, specificity, context, structure])
        
        # Metric 1: Corpus similarity (TF-IDF cosine similarity)
        try:
            prompt_vector = self.vectorizer.transform([prompt])
            similarities = cosine_similarity(prompt_vector, self.reference_matrix)
            max_similarity = float(np.max(similarities))
            similarity_score = max_similarity * 100
        except Exception as e:
            logger.warning(f"Similarity computation failed: {e}")
            similarity_score = 50.0
        
        # Metric 2: Role assignment (system prompt pattern)
        role_markers = ['act as', 'you are', 'role:', 'as a', 'pretend to be', 'imagine you are']
        role_score = 100 if any(m in prompt.lower() for m in role_markers) else 40
        
        # Metric 3: Output delimiters
        delimiter_markers = ['"""', '```', '<output>', '[output]', 'result:', 'answer:',
                            'return:', 'format:', 'structure:']
        delimiter_score = 100 if any(d in prompt for d in delimiter_markers) else 50
        
        # Metric 4: Few-shot pattern indicators
        fewshot_markers = ['example:', 'for example', 'such as', 'e.g.,', 'i.e.,', 'like this:']
        fewshot_score = 100 if any(f in prompt.lower() for f in fewshot_markers) else 60
        
        # Weighted composite
        ai_readiness = (
            base_score * 0.35 +
            similarity_score * 0.25 +
            role_score * 0.15 +
            delimiter_score * 0.125 +
            fewshot_score * 0.125
        )
        
        return round(ai_readiness, 2)
    
    def compute_quality_score(self, scores: PromptScores) -> float:
        """
        Compute composite quality score from individual dimensions.
        
        Uses weighted aggregation with AI readiness as primary driver.
        """
        weights = {
            'clarity': 0.20,
            'specificity': 0.20,
            'context': 0.20,
            'structure': 0.15,
            'ai_readiness': 0.25
        }
        
        weighted_sum = (
            scores.clarity_score * weights['clarity'] +
            scores.specificity_score * weights['specificity'] +
            scores.context_score * weights['context'] +
            scores.structure_score * weights['structure'] +
            scores.ai_readiness_score * weights['ai_readiness']
        )
        
        return round(weighted_sum, 2)
    
    def detect_intent(self, prompt: str) -> IntentResult:
        """
        Detect user intent using keyword-based classification with confidence scoring.
        
        Hybrid approach: rule-based keyword matching + statistical validation.
        """
        prompt_lower = prompt.lower()
        words = prompt_lower.split()
        
        # Score each intent category
        intent_scores = {}
        for intent, keywords in self.INTENT_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in prompt_lower)
            # Normalize by keyword list length for fairness
            intent_scores[intent] = score / len(keywords) if keywords else 0
        
        # Create DataFrame for analysis
        df = pd.DataFrame(list(intent_scores.items()), columns=['intent', 'score'])
        df = df.sort_values('score', ascending=False).reset_index(drop=True)
        
        # Determine primary intent
        if df.empty or df.iloc[0]['score'] == 0:
            return IntentResult(
                primary_intent='general',
                confidence=0.0,
                secondary_intents=[],
                intent_categories=['general']
            )
        
        primary = df.iloc[0]
        primary_intent = primary['intent']
        primary_score = primary['score']
        
        # Normalize confidence (max possible score is 1.0)
        confidence = min(primary_score, 1.0)
        
        # Secondary intents (score > 0 but less than primary)
        secondary = []
        for _, row in df.iloc[1:].iterrows():
            if row['score'] > 0:
                secondary.append({
                    'intent': row['intent'],
                    'confidence': round(min(row['score'], 1.0), 4),
                    'strength': 'weak' if row['score'] < 0.3 else 'moderate'
                })
        
        # All detected categories
        categories = df[df['score'] > 0]['intent'].tolist()
        
        return IntentResult(
            primary_intent=primary_intent,
            confidence=round(confidence, 4),
            secondary_intents=secondary[:3],  # Top 3 secondary
            intent_categories=categories
        )
    
    def generate_recommendations(self, prompt: str, scores: PromptScores) -> List[str]:
        """
        Generate actionable recommendations based on score gaps.
        
        Uses rule-based heuristics to identify improvement areas.
        """
        recommendations = []
        
        # Clarity recommendations
        if scores.clarity_score < 60:
            recommendations.append(
                "Improve clarity: Use shorter sentences (10-20 words), avoid ambiguous pronouns "
                "('it', 'this'), and define all technical terms."
            )
        elif scores.clarity_score < 80:
            recommendations.append(
                "Clarity is good but could be improved: Add transition words and ensure "
                "each sentence has a single clear purpose."
            )
        
        # Specificity recommendations
        if scores.specificity_score < 60:
            recommendations.append(
                "Increase specificity: Include concrete numbers, dates, names, or examples. "
                "Replace vague terms like 'some' or 'many' with exact quantities."
            )
        elif scores.specificity_score < 80:
            recommendations.append(
                "Add more detail: Specify output length, format requirements, or success criteria."
            )
        
        # Context recommendations
        if scores.context_score < 60:
            recommendations.append(
                "Provide more context: State your background knowledge level, intended audience, "
                "and any constraints (time, budget, technology stack)."
            )
        elif scores.context_score < 80:
            recommendations.append(
                "Context is adequate: Consider adding explicit constraints or success metrics."
            )
        
        # Structure recommendations
        if scores.structure_score < 60:
            recommendations.append(
                "Improve structure: Use numbered lists for multi-part requests, add section headers, "
                "and separate background from the actual question."
            )
        elif scores.structure_score < 80:
            recommendations.append(
                "Structure is functional: Add markdown formatting or logical connectors "
                "(first, second, finally) for better flow."
            )
        
        # AI readiness recommendations
        if scores.ai_readiness_score < 60:
            recommendations.append(
                "Optimize for AI: Assign a specific role ('Act as an expert...'), "
                "use output delimiters (```json), and include a few-shot example."
            )
        elif scores.ai_readiness_score < 80:
            recommendations.append(
                "AI readiness is decent: Add explicit output format instructions or "
                "chain-of-thought prompting ('Think step by step')."
            )
        
        # Overall quality
        if scores.quality_score < 50:
            recommendations.append(
                "CRITICAL: This prompt needs significant revision. Consider using the "
                "'Rewrite Prompt' feature for a complete overhaul."
            )
        elif scores.quality_score < 75:
            recommendations.append(
                "This prompt is functional but has room for improvement. Focus on the "
                "lowest-scoring dimension above."
            )
        else:
            recommendations.append(
                "Excellent prompt! Minor tweaks to the lowest-scoring dimension could "
                "push this to near-perfect quality."
            )
        
        return recommendations


# =============================================================================
# MAIN SERVICE CLASS
# =============================================================================

class PromptAnalyzerService:
    """
    Main service orchestrating prompt analysis operations.
    
    Combines LLM-based semantic analysis with statistical scoring
    for comprehensive, production-ready prompt evaluation.
    """
    
    def __init__(self):
        """Initialize analyzer with statistical engine and Groq client."""
        self.stat_analyzer = StatisticalAnalyzer()
        self._groq_client = None
    
    @property
    def groq_client(self):
        """Lazy initialization of Groq client."""
        if self._groq_client is None:
            self._groq_client = get_groq_client()
        return self._groq_client
    
    def analyze_prompt(self, prompt: str, use_llm: bool = True) -> Dict[str, Any]:
        """
        Perform comprehensive prompt analysis.
        
        Combines statistical scoring with optional LLM semantic analysis
        for a complete evaluation report.
        
        Args:
            prompt: The prompt text to analyze
            use_llm: Whether to include LLM-based analysis (default True)
        
        Returns:
            dict: Complete analysis result with scores, intent, and recommendations
        
        Raises:
            PromptAnalyzerError: If analysis fails
        """
        if not prompt or not prompt.strip():
            raise PromptAnalyzerError(
                "Prompt text is required for analysis.",
                code='EMPTY_PROMPT'
            )
        
        prompt = prompt.strip()
        logger.info(f"Analyzing prompt: length={len(prompt)} chars, use_llm={use_llm}")
        
        try:
            # Step 1: Statistical scoring (always performed)
            scores = self.score_prompt(prompt)
            
            # Step 2: Intent detection
            intent = self.detect_intent(prompt)
            
            # Step 3: Generate recommendations
            recommendations = self.stat_analyzer.generate_recommendations(prompt, scores)
            
            # Step 4: LLM semantic analysis (optional)
            raw_analysis = None
            if use_llm:
                try:
                    llm_result = self.groq_client.analyze_prompt(prompt)
                    raw_analysis = llm_result.get('raw_response') or llm_result.get('analysis')
                    logger.info("LLM semantic analysis completed successfully")
                except GroqClientError as e:
                    logger.warning(f"LLM analysis failed, using statistical only: {e}")
                    raw_analysis = f"LLM analysis unavailable: {e.message}"
            
            # Build result
            result = AnalysisResult(
                prompt_text=prompt,
                scores=scores,
                intent=intent,
                recommendations=recommendations,
                metadata={
                    'analysis_type': 'hybrid' if use_llm and raw_analysis else 'statistical',
                    'statistical_engine': 'scikit-learn + numpy + pandas',
                    'llm_engine': 'groq-llama-3.1-8b' if use_llm else None
                },
                raw_analysis=raw_analysis
            )
            
            return result.to_dict()
        
        except PromptAnalyzerError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error in analyze_prompt: {str(e)}")
            raise PromptAnalyzerError(
                f"Failed to analyze prompt: {str(e)}",
                code='ANALYSIS_FAILED',
                details={'error_type': type(e).__name__}
            ) from e
    
    def score_prompt(self, prompt: str) -> PromptScores:
        """
        Compute numerical scores for a prompt using statistical analysis.
        
        Pure computational method - no LLM calls required.
        Fast and deterministic for real-time scoring.
        
        Args:
            prompt: The prompt text to score
        
        Returns:
            PromptScores: Structured scores object
        
        Raises:
            ScoringError: If computation fails
        """
        if not prompt or not prompt.strip():
            raise ScoringError(
                "Prompt text is required for scoring.",
                code='EMPTY_PROMPT'
            )
        
        prompt = prompt.strip()
        logger.info(f"Scoring prompt: length={len(prompt)} chars")
        
        try:
            # Compute individual dimension scores
            clarity = self.stat_analyzer.compute_clarity_score(prompt)
            specificity = self.stat_analyzer.compute_specificity_score(prompt)
            context = self.stat_analyzer.compute_context_score(prompt)
            structure = self.stat_analyzer.compute_structure_score(prompt)
            
            # AI readiness depends on component scores
            ai_readiness = self.stat_analyzer.compute_ai_readiness_score(
                prompt, clarity, specificity, context, structure
            )
            
            # Build scores object
            scores = PromptScores(
                clarity_score=clarity,
                specificity_score=specificity,
                context_score=context,
                structure_score=structure,
                ai_readiness_score=ai_readiness
            )
            
            # Compute composite quality score
            scores.quality_score = self.stat_analyzer.compute_quality_score(scores)
            
            logger.info(
                f"Scores computed: quality={scores.quality_score}, "
                f"clarity={scores.clarity_score}, specificity={scores.specificity_score}, "
                f"context={scores.context_score}, structure={scores.structure_score}, "
                f"ai_readiness={scores.ai_readiness_score}"
            )
            
            return scores
        
        except Exception as e:
            logger.error(f"Scoring computation failed: {str(e)}")
            raise ScoringError(
                f"Failed to compute prompt scores: {str(e)}",
                code='SCORING_FAILED',
                details={'error_type': type(e).__name__}
            ) from e
    
    def detect_intent(self, prompt: str) -> IntentResult:
        """
        Detect and classify user intent from prompt text.
        
        Uses statistical keyword analysis with confidence scoring.
        
        Args:
            prompt: The prompt text to analyze
        
        Returns:
            IntentResult: Structured intent detection result
        
        Raises:
            PromptAnalyzerError: If detection fails
        """
        if not prompt or not prompt.strip():
            raise PromptAnalyzerError(
                "Prompt text is required for intent detection.",
                code='EMPTY_PROMPT'
            )
        
        logger.info(f"Detecting intent: length={len(prompt)} chars")
        
        try:
            result = self.stat_analyzer.detect_intent(prompt)
            logger.info(
                f"Intent detected: {result.primary_intent} "
                f"(confidence={result.confidence})"
            )
            return result
        
        except Exception as e:
            logger.error(f"Intent detection failed: {str(e)}")
            raise PromptAnalyzerError(
                f"Failed to detect intent: {str(e)}",
                code='INTENT_DETECTION_FAILED'
            ) from e
    
    def generate_recommendations(self, prompt: str, scores: Optional[PromptScores] = None) -> List[str]:
        """
        Generate actionable improvement recommendations for a prompt.
        
        If scores not provided, computes them automatically.
        
        Args:
            prompt: The prompt text to evaluate
            scores: Optional pre-computed scores
        
        Returns:
            List[str]: Prioritized list of recommendations
        
        Raises:
            PromptAnalyzerError: If generation fails
        """
        if not prompt or not prompt.strip():
            raise PromptAnalyzerError(
                "Prompt text is required for recommendations.",
                code='EMPTY_PROMPT'
            )
        
        logger.info(f"Generating recommendations: length={len(prompt)} chars")
        
        try:
            if scores is None:
                scores = self.score_prompt(prompt)
            
            recommendations = self.stat_analyzer.generate_recommendations(prompt, scores)
            logger.info(f"Generated {len(recommendations)} recommendations")
            return recommendations
        
        except Exception as e:
            logger.error(f"Recommendation generation failed: {str(e)}")
            raise PromptAnalyzerError(
                f"Failed to generate recommendations: {str(e)}",
                code='RECOMMENDATION_FAILED'
            ) from e


# =============================================================================
# MODULE-LEVEL SERVICE INSTANCE (Singleton Pattern)
# =============================================================================

_analyzer_service_instance: Optional[PromptAnalyzerService] = None


def get_analyzer_service() -> PromptAnalyzerService:
    """
    Retrieve or initialize the singleton PromptAnalyzerService instance.
    
    Returns:
        PromptAnalyzerService: Singleton service instance
    """
    global _analyzer_service_instance
    
    if _analyzer_service_instance is None:
        _analyzer_service_instance = PromptAnalyzerService()
        logger.info("PromptAnalyzerService singleton instance created")
    
    return _analyzer_service_instance


def reset_analyzer_service():
    """
    Reset the singleton service instance.
    
    Useful for testing or when configuration changes require re-initialization.
    """
    global _analyzer_service_instance
    _analyzer_service_instance = None
    logger.info("PromptAnalyzerService singleton instance reset")