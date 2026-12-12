"""
Prompt Doctor Pro - Prompt Rewriter Services Module

This module provides production-ready prompt rewriting and optimization
using Groq API (Llama 3.1 8B Instant) with specialized system prompts
for different rewriting modes and use cases.

Features:
    - Improve weak prompts (general enhancement)
    - Professional mode (business/formal tone)
    - Expert mode (advanced technical depth)
    - Technical mode (code/algorithm focus)
    - Creative mode (storytelling/narrative)
    - Academic mode (scholarly/research tone)

Methods:
    - rewrite_prompt(): Full rewrite with mode selection
    - improve_prompt(): General quality improvement
    - convert_tone(): Change tone/style while preserving intent
    - expand_prompt(): Add detail and depth
    - condense_prompt(): Reduce length while preserving core intent

Dependencies:
    - app.services.groq_client (Groq API integration)

Author: Prompt Doctor Pro Team
"""

import logging
import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum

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

class PromptRewriterError(Exception):
    """Base exception for prompt rewriter errors."""
    def __init__(self, message: str, code: str = 'REWRITER_ERROR', details: Optional[Dict] = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)


class RewriteFailedError(PromptRewriterError):
    """Raised when LLM rewriting operation fails."""
    pass


class InvalidModeError(PromptRewriterError):
    """Raised when an unsupported rewriting mode is requested."""
    pass


class InvalidToneError(PromptRewriterError):
    """Raised when an unsupported tone conversion is requested."""
    pass


# =============================================================================
# ENUMERATIONS
# =============================================================================

class RewriteMode(Enum):
    """
    Supported prompt rewriting modes.
    
    Each mode applies different optimization strategies and system prompts
    to tailor the output for specific use cases.
    """
    GENERAL = "general"           # General quality improvement
    PROFESSIONAL = "professional"  # Business/formal tone
    EXPERT = "expert"             # Advanced technical depth
    TECHNICAL = "technical"       # Code/algorithm focus
    CREATIVE = "creative"         # Storytelling/narrative
    ACADEMIC = "academic"         # Scholarly/research tone


class ToneTarget(Enum):
    """
    Supported tone conversion targets.
    
    Used by convert_tone() to transform prompt style while preserving intent.
    """
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    FORMAL = "formal"
    TECHNICAL = "technical"
    PERSUASIVE = "persuasive"
    EMPATHETIC = "empathetic"
    ASSERTIVE = "assertive"
    NEUTRAL = "neutral"


# =============================================================================
# SYSTEM PROMPT TEMPLATES
# =============================================================================

# Base system prompt shared across all modes
BASE_SYSTEM_PROMPT = """You are Prompt Doctor Pro, an expert Prompt Engineer with deep knowledge of LLM behavior, prompt optimization, and human-AI interaction. Your task is to rewrite and optimize prompts to maximize clarity, specificity, and effectiveness."""

# Mode-specific system prompt extensions
MODE_PROMPTS = {
    RewriteMode.GENERAL: f"""{BASE_SYSTEM_PROMPT}

REWRITE MODE: GENERAL IMPROVEMENT
Optimize the prompt for:
- Clarity and directness
- Specific instructions and constraints
- Appropriate context and background
- Clear expected output format
- Reduced ambiguity and vagueness

Rules:
1. Preserve the original intent completely
2. Add missing context where inferable
3. Structure with clear sections if multi-part
4. Use active voice and imperative mood
5. Specify output format (paragraph, list, code, JSON)
6. Return ONLY the rewritten prompt, no explanations""",

    RewriteMode.PROFESSIONAL: f"""{BASE_SYSTEM_PROMPT}

REWRITE MODE: PROFESSIONAL
Optimize for business and workplace contexts:
- Formal, respectful tone
- Clear action items and deliverables
- Stakeholder-appropriate language
- Professional formatting (bullets, headers)
- Deadline and scope specifications
- Risk and constraint acknowledgment

Rules:
1. Use business-appropriate terminology
2. Include success criteria and metrics
3. Specify decision-making authority
4. Add professional sign-off structure if applicable
5. Return ONLY the rewritten prompt, no explanations""",

    RewriteMode.EXPERT: f"""{BASE_SYSTEM_PROMPT}

REWRITE MODE: EXPERT/ADVANCED
Optimize for advanced practitioners and domain experts:
- Technical depth and precision
- Advanced terminology and concepts
- Multi-layered reasoning requirements
- Edge case and exception handling
- Performance and optimization criteria
- Industry best practices and standards

Rules:
1. Assume advanced domain knowledge
2. Include technical constraints and trade-offs
3. Request sophisticated analysis frameworks
4. Specify validation and verification methods
5. Return ONLY the rewritten prompt, no explanations""",

    RewriteMode.TECHNICAL: f"""{BASE_SYSTEM_PROMPT}

REWRITE MODE: TECHNICAL/CODING
Optimize for software development and technical tasks:
- Precise technical specifications
- Language/framework version constraints
- Input/output format definitions
- Error handling requirements
- Performance complexity constraints
- Test case and validation criteria

Rules:
1. Specify programming language and version
2. Define function signatures and data types
3. Include time/space complexity requirements
4. Request unit tests and edge cases
5. Add code review and documentation standards
6. Return ONLY the rewritten prompt, no explanations""",

    RewriteMode.CREATIVE: f"""{BASE_SYSTEM_PROMPT}

REWRITE MODE: CREATIVE/CREATIVE WRITING
Optimize for creative and narrative tasks:
- Vivid sensory details and imagery
- Character depth and motivation
- Emotional arc and tension
- Genre conventions and tropes
- Pacing and structure guidance
- Thematic depth and symbolism

Rules:
1. Establish setting, mood, and tone
2. Define character archetypes and conflicts
3. Specify narrative structure (3-act, hero's journey, etc.)
4. Include sensory and emotional requirements
5. Add audience and genre constraints
6. Return ONLY the rewritten prompt, no explanations""",

    RewriteMode.ACADEMIC: f"""{BASE_SYSTEM_PROMPT}

REWRITE MODE: ACADEMIC/RESEARCH
Optimize for scholarly and research contexts:
- Rigor and methodological precision
- Citation and evidence requirements
- Theoretical framework specification
- Hypothesis and research question clarity
- Peer review and reproducibility standards
- Academic tone and formal register

Rules:
1. Specify research methodology and approach
2. Define theoretical frameworks and models
3. Include evidence and citation requirements
4. Request critical analysis and synthesis
5. Add peer review and validation criteria
6. Return ONLY the rewritten prompt, no explanations"""
}


# Tone conversion system prompts
TONE_PROMPTS = {
    ToneTarget.PROFESSIONAL: "Rewrite this prompt in a professional, business-appropriate tone. Use formal language, clear action items, and stakeholder-focused framing. Preserve the original intent completely. Return ONLY the rewritten prompt.",
    
    ToneTarget.CASUAL: "Rewrite this prompt in a casual, conversational tone. Use approachable language, friendly phrasing, and relaxed structure. Preserve the original intent completely. Return ONLY the rewritten prompt.",
    
    ToneTarget.FORMAL: "Rewrite this prompt in a highly formal, academic or legal tone. Use precise language, structured arguments, and authoritative phrasing. Preserve the original intent completely. Return ONLY the rewritten prompt.",
    
    ToneTarget.TECHNICAL: "Rewrite this prompt in a technical, engineering-focused tone. Use precise terminology, specification-style language, and quantifiable requirements. Preserve the original intent completely. Return ONLY the rewritten prompt.",
    
    ToneTarget.PERSUASIVE: "Rewrite this prompt to be persuasive and compelling. Use rhetorical techniques, benefit-focused language, and motivational framing. Preserve the original intent completely. Return ONLY the rewritten prompt.",
    
    ToneTarget.EMPATHETIC: "Rewrite this prompt with empathetic, user-centered language. Focus on user needs, pain points, and supportive framing. Preserve the original intent completely. Return ONLY the rewritten prompt.",
    
    ToneTarget.ASSERTIVE: "Rewrite this prompt to be direct, assertive, and commanding. Use strong verbs, clear expectations, and unambiguous language. Preserve the original intent completely. Return ONLY the rewritten prompt.",
    
    ToneTarget.NEUTRAL: "Rewrite this prompt in a completely neutral, objective tone. Remove all bias, emotion, and subjective language. Use factual, balanced phrasing. Preserve the original intent completely. Return ONLY the rewritten prompt."
}


# Expansion system prompt
EXPANSION_PROMPT = """You are Prompt Doctor Pro. Expand the following prompt by adding:
- More specific details and examples
- Clearer context and background information
- Explicit constraints and requirements
- Step-by-step breakdown if applicable
- Output format specifications
- Quality criteria and success metrics

Preserve the original intent. Make the prompt significantly more detailed and comprehensive while maintaining clarity. Return ONLY the expanded prompt, no explanations."""


# Condensation system prompt
CONDENSATION_PROMPT = """You are Prompt Doctor Pro. Condense the following prompt by:
- Removing redundant or unnecessary words
- Combining related ideas into concise statements
- Preserving all essential requirements and constraints
- Maintaining the core intent and expected output
- Using imperative mood and direct language
- Keeping critical context that affects output quality

The result should be at least 30% shorter while retaining all functional requirements. Return ONLY the condensed prompt, no explanations."""


# Improvement prompt (general enhancement without mode selection)
IMPROVEMENT_PROMPT = """You are Prompt Doctor Pro. Improve this prompt by:
1. Adding specificity (numbers, dates, names, examples)
2. Clarifying the expected output format
3. Providing necessary context and background
4. Removing ambiguity and vague terms
5. Structuring with clear sections if multi-part
6. Adding constraints and success criteria

Preserve the original intent completely. Return ONLY the improved prompt, no explanations."""


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class RewriteResult:
    """
    Structured container for prompt rewriting results.
    """
    original_prompt: str = ""
    rewritten_prompt: str = ""
    mode: str = ""
    model: str = ""
    tokens_used: Dict[str, int] = None
    improvements: List[str] = None
    
    def __post_init__(self):
        if self.tokens_used is None:
            self.tokens_used = {}
        if self.improvements is None:
            self.improvements = []
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'original_prompt': self.original_prompt,
            'rewritten_prompt': self.rewritten_prompt,
            'mode': self.mode,
            'model': self.model,
            'tokens_used': self.tokens_used,
            'improvements': self.improvements,
            'length_change': {
                'original': len(self.original_prompt),
                'rewritten': len(self.rewritten_prompt),
                'difference': len(self.rewritten_prompt) - len(self.original_prompt),
                'percent_change': round(
                    ((len(self.rewritten_prompt) - len(self.original_prompt)) / 
                     max(len(self.original_prompt), 1)) * 100, 2
                )
            }
        }


@dataclass
class ToneConversionResult:
    """
    Structured container for tone conversion results.
    """
    original_prompt: str = ""
    converted_prompt: str = ""
    original_tone: str = ""
    target_tone: str = ""
    model: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'original_prompt': self.original_prompt,
            'converted_prompt': self.converted_prompt,
            'original_tone': self.original_tone,
            'target_tone': self.target_tone,
            'model': self.model,
            'length_change': {
                'original': len(self.original_prompt),
                'converted': len(self.converted_prompt),
                'difference': len(self.converted_prompt) - len(self.original_prompt)
            }
        }


# =============================================================================
# MAIN SERVICE CLASS
# =============================================================================

class PromptRewriterService:
    """
    Main service orchestrating prompt rewriting operations.
    
    Provides multiple rewriting modes, tone conversion, expansion,
    and condensation powered by Groq API.
    """
    
    def __init__(self):
        """Initialize rewriter with Groq client."""
        self._groq_client = None
    
    @property
    def groq_client(self):
        """Lazy initialization of Groq client."""
        if self._groq_client is None:
            self._groq_client = get_groq_client()
        return self._groq_client
    
    def _validate_prompt(self, prompt: str) -> str:
        """
        Validate and normalize prompt input.
        
        Args:
            prompt: Raw prompt text
        
        Returns:
            str: Validated and stripped prompt
        
        Raises:
            PromptRewriterError: If prompt is invalid
        """
        if not prompt or not isinstance(prompt, str):
            raise PromptRewriterError(
                "Prompt must be a non-empty string.",
                code='INVALID_PROMPT'
            )
        
        prompt = prompt.strip()
        
        if len(prompt) < 5:
            raise PromptRewriterError(
                "Prompt is too short. Minimum 5 characters required.",
                code='PROMPT_TOO_SHORT'
            )
        
        if len(prompt) > 10000:
            raise PromptRewriterError(
                "Prompt exceeds maximum length of 10,000 characters.",
                code='PROMPT_TOO_LONG'
            )
        
        return prompt
    
    def _execute_rewrite(
        self,
        prompt: str,
        system_prompt: str,
        mode_name: str,
        temperature: float = 0.5
    ) -> RewriteResult:
        """
        Execute Groq API rewrite with given system prompt.
        
        Args:
            prompt: User prompt to rewrite
            system_prompt: System instruction for rewriting
            mode_name: Mode identifier for result metadata
            temperature: Sampling temperature (lower = more deterministic)
        
        Returns:
            RewriteResult: Structured rewrite result
        
        Raises:
            RewriteFailedError: If API call or parsing fails
        """
        logger.info(f"Executing rewrite: mode={mode_name}, length={len(prompt)}")
        
        try:
            # Call Groq API via centralized client
            result = self.groq_client.chat_completion(
                message=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=4096  # Allow for expanded output
            )
            
            rewritten = result.get('content', '').strip()
            
            if not rewritten:
                raise RewriteFailedError(
                    "Groq API returned empty rewrite result.",
                    code='EMPTY_REWRITE'
                )
            
            # Detect improvements made (heuristic analysis)
            improvements = self._detect_improvements(prompt, rewritten)
            
            return RewriteResult(
                original_prompt=prompt,
                rewritten_prompt=rewritten,
                mode=mode_name,
                model=result.get('model', 'unknown'),
                tokens_used=result.get('usage', {}),
                improvements=improvements
            )
        
        except GroqClientError as e:
            logger.error(f"Groq API error during rewrite: {e.message}")
            raise RewriteFailedError(
                f"Failed to rewrite prompt: {e.message}",
                code='API_ERROR',
                details={'api_code': e.code}
            ) from e
        
        except Exception as e:
            logger.error(f"Unexpected error during rewrite: {str(e)}")
            raise RewriteFailedError(
                f"Unexpected error during rewrite: {str(e)}",
                code='REWRITE_EXCEPTION',
                details={'error_type': type(e).__name__}
            ) from e
    
    def _detect_improvements(self, original: str, rewritten: str) -> List[str]:
        """
        Heuristically detect improvements made during rewriting.
        
        Compares original and rewritten prompts to identify enhancements.
        
        Args:
            original: Original prompt text
            rewritten: Rewritten prompt text
        
        Returns:
            List[str]: List of detected improvement types
        """
        improvements = []
        orig_lower = original.lower()
        rew_lower = rewritten.lower()
        
        # Check for added specificity (numbers, examples)
        if len(re.findall(r'\d+', rewritten)) > len(re.findall(r'\d+', original)):
            improvements.append("Added numerical specificity and quantifiable details")
        
        # Check for added structure (lists, sections)
        if len(re.findall(r'^\s*[-*•\d+]', rewritten, re.MULTILINE)) > \
           len(re.findall(r'^\s*[-*•\d+]', original, re.MULTILINE)):
            improvements.append("Improved structural organization with lists or sections")
        
        # Check for added format specification
        format_markers = ['format:', 'output:', 'return:', 'structure:', 'json', 'markdown', 'table']
        if any(m in rew_lower for m in format_markers) and not any(m in orig_lower for m in format_markers):
            improvements.append("Added explicit output format specification")
        
        # Check for added constraints
        constraint_markers = ['must', 'should', 'required', 'constraint', 'limit', 'maximum', 'minimum']
        if sum(1 for m in constraint_markers if m in rew_lower) > \
           sum(1 for m in constraint_markers if m in orig_lower):
            improvements.append("Added clearer constraints and requirements")
        
        # Check for role assignment
        if any(m in rew_lower for m in ['act as', 'you are', 'role:', 'as a']) and \
           not any(m in orig_lower for m in ['act as', 'you are', 'role:', 'as a']):
            improvements.append("Added role assignment for better AI alignment")
        
        # Check for context addition
        if len(rewritten) > len(original) * 1.2:
            improvements.append("Expanded context and background information")
        
        # Default if no specific improvements detected
        if not improvements:
            improvements.append("Enhanced clarity and precision")
        
        return improvements
    
    # =============================================================================
    # PUBLIC API METHODS
    # =============================================================================
    
    def rewrite_prompt(
        self,
        prompt: str,
        mode: str = "general",
        temperature: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Rewrite a prompt using specified optimization mode.
        
        Args:
            prompt: The prompt text to rewrite
            mode: Rewriting mode ('general', 'professional', 'expert', 
                  'technical', 'creative', 'academic')
            temperature: Optional temperature override (0.0-1.0)
        
        Returns:
            dict: Structured rewrite result with metadata
        
        Raises:
            InvalidModeError: If mode is not supported
            PromptRewriterError: If prompt is invalid
            RewriteFailedError: If rewriting fails
        """
        # Validate prompt
        prompt = self._validate_prompt(prompt)
        
        # Resolve mode
        try:
            rewrite_mode = RewriteMode(mode.lower())
        except ValueError:
            valid_modes = [m.value for m in RewriteMode]
            raise InvalidModeError(
                f"Invalid mode '{mode}'. Supported modes: {', '.join(valid_modes)}",
                code='INVALID_MODE',
                details={'valid_modes': valid_modes}
            )
        
        # Get system prompt for mode
        system_prompt = MODE_PROMPTS[rewrite_mode]
        
        # Set temperature based on mode (creative = higher, technical = lower)
        if temperature is None:
            temp_map = {
                RewriteMode.GENERAL: 0.5,
                RewriteMode.PROFESSIONAL: 0.4,
                RewriteMode.EXPERT: 0.3,
                RewriteMode.TECHNICAL: 0.2,
                RewriteMode.CREATIVE: 0.7,
                RewriteMode.ACADEMIC: 0.3
            }
            temperature = temp_map[rewrite_mode]
        
        logger.info(f"rewrite_prompt: mode={rewrite_mode.value}, temp={temperature}")
        
        # Execute rewrite
        result = self._execute_rewrite(
            prompt=prompt,
            system_prompt=system_prompt,
            mode_name=rewrite_mode.value,
            temperature=temperature
        )
        
        return result.to_dict()
    
    def improve_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        General quality improvement without mode selection.
        
        Automatically applies best practices for clarity, specificity,
        context, and structure.
        
        Args:
            prompt: The prompt text to improve
        
        Returns:
            dict: Structured improvement result
        
        Raises:
            PromptRewriterError: If prompt is invalid
            RewriteFailedError: If improvement fails
        """
        prompt = self._validate_prompt(prompt)
        
        logger.info(f"improve_prompt: length={len(prompt)}")
        
        result = self._execute_rewrite(
            prompt=prompt,
            system_prompt=IMPROVEMENT_PROMPT,
            mode_name="improvement",
            temperature=0.5
        )
        
        return result.to_dict()
    
    def convert_tone(
        self,
        prompt: str,
        target_tone: str,
        original_tone: Optional[str] = "unknown"
    ) -> Dict[str, Any]:
        """
        Convert prompt tone while preserving core intent.
        
        Args:
            prompt: The prompt text to convert
            target_tone: Target tone ('professional', 'casual', 'formal',
                        'technical', 'persuasive', 'empathetic', 'assertive', 'neutral')
            original_tone: Optional description of current tone
        
        Returns:
            dict: Structured tone conversion result
        
        Raises:
            InvalidToneError: If target tone is not supported
            PromptRewriterError: If prompt is invalid
            RewriteFailedError: If conversion fails
        """
        prompt = self._validate_prompt(prompt)
        
        # Resolve tone
        try:
            tone_target = ToneTarget(target_tone.lower())
        except ValueError:
            valid_tones = [t.value for t in ToneTarget]
            raise InvalidToneError(
                f"Invalid tone '{target_tone}'. Supported tones: {', '.join(valid_tones)}",
                code='INVALID_TONE',
                details={'valid_tones': valid_tones}
            )
        
        system_prompt = TONE_PROMPTS[tone_target]
        
        logger.info(f"convert_tone: target={tone_target.value}, original={original_tone}")
        
        result = self._execute_rewrite(
            prompt=prompt,
            system_prompt=system_prompt,
            mode_name=f"tone_{tone_target.value}",
            temperature=0.5
        )
        
        # Return as ToneConversionResult structure
        return ToneConversionResult(
            original_prompt=prompt,
            converted_prompt=result.rewritten_prompt,
            original_tone=original_tone,
            target_tone=tone_target.value,
            model=result.model
        ).to_dict()
    
    def expand_prompt(self, prompt: str, expansion_factor: float = 1.5) -> Dict[str, Any]:
        """
        Expand prompt with additional detail and depth.
        
        Adds context, examples, constraints, and specifications
        while preserving original intent.
        
        Args:
            prompt: The prompt text to expand
            expansion_factor: Target length multiplier (default 1.5x)
        
        Returns:
            dict: Structured expansion result
        
        Raises:
            PromptRewriterError: If prompt is invalid
            RewriteFailedError: If expansion fails
        """
        prompt = self._validate_prompt(prompt)
        
        # Adjust system prompt with expansion factor
        adjusted_prompt = EXPANSION_PROMPT + f"\n\nTarget expansion: approximately {expansion_factor:.1f}x the original length."
        
        logger.info(f"expand_prompt: length={len(prompt)}, factor={expansion_factor}")
        
        result = self._execute_rewrite(
            prompt=prompt,
            system_prompt=adjusted_prompt,
            mode_name="expansion",
            temperature=0.6  # Slightly creative for expansion
        )
        
        return result.to_dict()
    
    def condense_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        Condense prompt to essential elements only.
        
        Removes redundancy while preserving all functional requirements
        and core intent. Target: at least 30% shorter.
        
        Args:
            prompt: The prompt text to condense
        
        Returns:
            dict: Structured condensation result
        
        Raises:
            PromptRewriterError: If prompt is invalid
            RewriteFailedError: If condensation fails
        """
        prompt = self._validate_prompt(prompt)
        
        # Only condense if prompt is reasonably long
        if len(prompt) < 50:
            raise PromptRewriterError(
                "Prompt is too short to condense meaningfully. Minimum 50 characters.",
                code='PROMPT_TOO_SHORT_TO_CONDENSE'
            )
        
        logger.info(f"condense_prompt: length={len(prompt)}")
        
        result = self._execute_rewrite(
            prompt=prompt,
            system_prompt=CONDENSATION_PROMPT,
            mode_name="condensation",
            temperature=0.3  # Low temperature for precision
        )
        
        return result.to_dict()


# =============================================================================
# MODULE-LEVEL SERVICE INSTANCE (Singleton Pattern)
# =============================================================================

_rewriter_service_instance: Optional[PromptRewriterService] = None


def get_rewriter_service() -> PromptRewriterService:
    """
    Retrieve or initialize the singleton PromptRewriterService instance.
    
    Returns:
        PromptRewriterService: Singleton service instance
    """
    global _rewriter_service_instance
    
    if _rewriter_service_instance is None:
        _rewriter_service_instance = PromptRewriterService()
        logger.info("PromptRewriterService singleton instance created")
    
    return _rewriter_service_instance


def reset_rewriter_service():
    """
    Reset the singleton service instance.
    
    Useful for testing or when configuration changes require re-initialization.
    """
    global _rewriter_service_instance
    _rewriter_service_instance = None
    logger.info("PromptRewriterService singleton instance reset")