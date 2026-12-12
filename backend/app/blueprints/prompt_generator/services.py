"""
Prompt Doctor Pro - Prompt Generator Services Module

This module provides production-ready prompt generation across 10 specialized
categories using Groq API (Llama 3.1 8B Instant) with a structured template system.

Features:
    1. Generate Coding Prompts (software development, algorithms, debugging)
    2. Generate Research Prompts (academic, scientific, literature review)
    3. Generate Marketing Prompts (campaigns, copywriting, strategy)
    4. Generate Resume Prompts (CV optimization, cover letters, LinkedIn)
    5. Generate UGC Prompts (user-generated content, reviews, testimonials)
    6. Generate YouTube Prompts (scripts, thumbnails, SEO, descriptions)
    7. Generate Instagram Prompts (captions, hashtags, carousels, reels)
    8. Generate Business Prompts (plans, pitches, proposals, analysis)
    9. Generate SEO Prompts (keywords, meta tags, content strategy, backlinks)
    10. Generate AI/ML Prompts (model design, data pipelines, evaluation)

Methods:
    - generate_prompt(): Generate from category with custom requirements
    - get_templates(): Retrieve available templates for a category
    - generate_from_template(): Generate using a specific template
    - save_generated_prompt(): Persist generated prompt to database

Dependencies:
    - app.services.groq_client (Groq API integration)
    - app.extensions (MongoDB for persistence)

Author: Prompt Doctor Pro Team
"""

import logging
import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from enum import Enum

from app.services.groq_client import get_groq_client, GroqClientError
from app.extensions import mongo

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

class PromptGeneratorError(Exception):
    """Base exception for prompt generator errors."""
    def __init__(self, message: str, code: str = 'GENERATOR_ERROR', details: Optional[Dict] = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)


class InvalidCategoryError(PromptGeneratorError):
    """Raised when an unsupported generation category is requested."""
    pass


class InvalidTemplateError(PromptGeneratorError):
    """Raised when a requested template does not exist."""
    pass


class GenerationFailedError(PromptGeneratorError):
    """Raised when LLM generation operation fails."""
    pass


class SaveFailedError(PromptGeneratorError):
    """Raised when database persistence fails."""
    pass


# =============================================================================
# ENUMERATIONS
# =============================================================================

class PromptCategory(Enum):
    """
    Supported prompt generation categories.
    
    Each category has specialized templates and system prompts
    optimized for its domain.
    """
    CODING = "coding"
    RESEARCH = "research"
    MARKETING = "marketing"
    RESUME = "resume"
    UGC = "ugc"
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    BUSINESS = "business"
    SEO = "seo"
    AI_ML = "ai_ml"
    
    @classmethod
    def values(cls) -> List[str]:
        """Return list of all category string values."""
        return [c.value for c in cls]


# =============================================================================
# TEMPLATE SYSTEM
# =============================================================================

@dataclass
class PromptTemplate:
    """
    Structured template for prompt generation.
    
    Templates define the structure, variables, and generation strategy
    for a specific use case within a category.
    """
    id: str
    name: str
    category: str
    description: str
    system_prompt: str
    template_structure: str
    variables: List[str] = field(default_factory=list)
    example_output: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'description': self.description,
            'template_structure': self.template_structure,
            'variables': self.variables,
            'example_output': self.example_output,
            'tags': self.tags
        }


# Template definitions organized by category
TEMPLATES: Dict[str, List[PromptTemplate]] = {
    PromptCategory.CODING.value: [
        PromptTemplate(
            id="code_function",
            name="Function Implementation",
            category="coding",
            description="Generate a complete function with tests and documentation",
            system_prompt="""You are an expert software engineer. Generate production-ready code with:
- Clear function signature and type hints
- Comprehensive docstrings
- Input validation and error handling
- Unit tests with edge cases
- Time/space complexity analysis
Return ONLY the complete prompt that would generate this code, not the code itself.""",
            template_structure="Write a {language} function that {task}. Include {requirements}. Target: {target_audience}. Constraints: {constraints}.",
            variables=["language", "task", "requirements", "target_audience", "constraints"],
            example_output="Write a Python function that implements merge sort with O(n log n) complexity. Include type hints, docstrings, input validation, and comprehensive unit tests. Target: intermediate developers. Constraints: must handle empty arrays and duplicate values.",
            tags=["function", "algorithm", "implementation"]
        ),
        PromptTemplate(
            id="code_debug",
            name="Debug & Refactor",
            category="coding",
            description="Generate debugging and refactoring instructions",
            system_prompt="""You are a senior code reviewer. Generate debugging prompts that:
- Identify specific bugs or code smells
- Request step-by-step debugging approach
- Ask for refactoring with design patterns
- Include performance optimization requirements
Return ONLY the prompt, no explanations.""",
            template_structure="Debug and refactor the following {language} code: {code_snippet}. Issues to address: {issues}. Refactoring goals: {goals}. Output format: {output_format}.",
            variables=["language", "code_snippet", "issues", "goals", "output_format"],
            tags=["debug", "refactor", "optimization"]
        ),
        PromptTemplate(
            id="code_system",
            name="System Design",
            category="coding",
            description="Generate system architecture and design prompts",
            system_prompt="""You are a system architect. Generate design prompts that:
- Specify scalability requirements (QPS, latency, storage)
- Define component boundaries and APIs
- Include database schema and caching strategy
- Address security and monitoring
Return ONLY the prompt, no explanations.""",
            template_structure="Design a {system_type} for {purpose}. Scale: {scale_requirements}. Tech stack: {tech_stack}. Key requirements: {requirements}. Constraints: {constraints}.",
            variables=["system_type", "purpose", "scale_requirements", "tech_stack", "requirements", "constraints"],
            tags=["architecture", "system-design", "scalability"]
        )
    ],
    
    PromptCategory.RESEARCH.value: [
        PromptTemplate(
            id="research_literature",
            name="Literature Review",
            category="research",
            description="Generate academic literature review prompts",
            system_prompt="""You are an academic research assistant. Generate prompts that:
- Specify research questions and hypotheses
- Define inclusion/exclusion criteria for sources
- Require synthesis and critical analysis
- Include citation style and evidence grading
Return ONLY the prompt, no explanations.""",
            template_structure="Conduct a systematic literature review on {topic}. Research question: {research_question}. Time range: {time_range}. Source requirements: {source_requirements}. Synthesis approach: {synthesis_method}. Citation style: {citation_style}.",
            variables=["topic", "research_question", "time_range", "source_requirements", "synthesis_method", "citation_style"],
            tags=["literature-review", "academic", "synthesis"]
        ),
        PromptTemplate(
            id="research_methodology",
            name="Methodology Design",
            category="research",
            description="Generate research methodology and experimental design prompts",
            system_prompt="""You are a research methodologist. Generate prompts that:
- Specify experimental design (RCT, cohort, case-control)
- Define variables, controls, and randomization
- Include statistical power and sample size calculations
- Address ethical considerations and bias mitigation
Return ONLY the prompt, no explanations.""",
            template_structure="Design a {study_type} to investigate {research_question}. Population: {population}. Variables: {variables}. Controls: {controls}. Statistical requirements: {statistical_requirements}. Ethical constraints: {ethical_constraints}.",
            variables=["study_type", "research_question", "population", "variables", "controls", "statistical_requirements", "ethical_constraints"],
            tags=["methodology", "experimental-design", "statistics"]
        )
    ],
    
    PromptCategory.MARKETING.value: [
        PromptTemplate(
            id="marketing_campaign",
            name="Campaign Strategy",
            category="marketing",
            description="Generate marketing campaign strategy prompts",
            system_prompt="""You are a CMO-level marketing strategist. Generate prompts that:
- Define target personas and customer journeys
- Specify channels, budget allocation, and KPIs
- Include A/B testing and attribution models
- Address brand voice and competitive positioning
Return ONLY the prompt, no explanations.""",
            template_structure="Develop a {campaign_type} campaign for {product_service}. Target audience: {target_audience}. Budget: {budget}. Duration: {duration}. Key objectives: {objectives}. Channels: {channels}. Success metrics: {kpis}.",
            variables=["campaign_type", "product_service", "target_audience", "budget", "duration", "objectives", "channels", "kpis"],
            tags=["campaign", "strategy", "budget"]
        ),
        PromptTemplate(
            id="marketing_copy",
            name="Copywriting",
            category="marketing",
            description="Generate persuasive copywriting prompts",
            system_prompt="""You are a conversion copywriter. Generate prompts that:
- Specify tone, hook, and call-to-action
- Include pain points, benefits, and social proof
- Define character limits and platform constraints
- Request multiple variants for A/B testing
Return ONLY the prompt, no explanations.""",
            template_structure="Write {copy_type} for {product_service} targeting {audience}. Tone: {tone}. Key message: {key_message}. Call-to-action: {cta}. Constraints: {constraints}. Variants needed: {variant_count}.",
            variables=["copy_type", "product_service", "audience", "tone", "key_message", "cta", "constraints", "variant_count"],
            tags=["copywriting", "conversion", "ads"]
        )
    ],
    
    PromptCategory.RESUME.value: [
        PromptTemplate(
            id="resume_optimize",
            name="Resume Optimization",
            category="resume",
            description="Generate resume and CV optimization prompts",
            system_prompt="""You are an executive career coach and ATS expert. Generate prompts that:
- Target specific job descriptions with keyword alignment
- Quantify achievements with metrics and impact
- Optimize for ATS parsing and human readability
- Include action verbs and industry-specific terminology
Return ONLY the prompt, no explanations.""",
            template_structure="Optimize a resume for {job_title} at {company_type}. Experience: {experience_level}. Key skills: {skills}. Target metrics: {target_metrics}. Industry: {industry}. Format: {format}. ATS optimization: {ats_required}.",
            variables=["job_title", "company_type", "experience_level", "skills", "target_metrics", "industry", "format", "ats_required"],
            tags=["resume", "cv", "ats", "career"]
        ),
        PromptTemplate(
            id="resume_cover",
            name="Cover Letter",
            category="resume",
            description="Generate cover letter writing prompts",
            system_prompt="""You are a professional cover letter writer. Generate prompts that:
- Connect candidate strengths to specific company needs
- Tell a compelling narrative with evidence
- Address culture fit and mission alignment
- Include proper formatting and professional tone
Return ONLY the prompt, no explanations.""",
            template_structure="Write a cover letter for {job_title} at {company_name}. Candidate background: {background}. Key achievements: {achievements}. Company values to align: {company_values}. Tone: {tone}. Length: {length}.",
            variables=["job_title", "company_name", "background", "achievements", "company_values", "tone", "length"],
            tags=["cover-letter", "application", "narrative"]
        )
    ],
    
    PromptCategory.UGC.value: [
        PromptTemplate(
            id="ugc_review",
            name="Product Review",
            category="ugc",
            description="Generate user-generated product review prompts",
            system_prompt="""You are a UGC strategist. Generate prompts that:
- Request authentic, detailed experiences with specific features
- Include before/after comparisons and photos
- Ask for pros, cons, and deal-breakers
- Specify platform constraints and hashtag requirements
Return ONLY the prompt, no explanations.""",
            template_structure="Write an authentic {platform} review for {product}. Usage duration: {usage_duration}. Key aspects to cover: {aspects}. Format: {format}. Include: {requirements}. Tone: {tone}.",
            variables=["platform", "product", "usage_duration", "aspects", "format", "requirements", "tone"],
            tags=["review", "testimonial", "authentic"]
        ),
        PromptTemplate(
            id="ugc_social",
            name="Social Proof Content",
            category="ugc",
            description="Generate social proof and testimonial prompts",
            system_prompt="""You are a community manager. Generate prompts that:
- Request specific transformation stories with metrics
- Include emotional journey and decision-making process
- Ask for multimedia elements (photos, videos, screenshots)
- Define moderation and authenticity guidelines
Return ONLY the prompt, no explanations.""",
            template_structure="Create a {content_type} about {topic} for {platform}. Story focus: {story_focus}. Required elements: {elements}. Length: {length}. Call-to-action: {cta}. Hashtags: {hashtags}.",
            variables=["content_type", "topic", "platform", "story_focus", "elements", "length", "cta", "hashtags"],
            tags=["social-proof", "testimonial", "community"]
        )
    ],
    
    PromptCategory.YOUTUBE.value: [
        PromptTemplate(
            id="youtube_script",
            name="Video Script",
            category="youtube",
            description="Generate YouTube video script prompts",
            system_prompt="""You are a YouTube content strategist. Generate prompts that:
- Structure with hook, intro, body, CTA, and outro
- Specify pacing, B-roll suggestions, and music cues
- Include SEO-optimized title and description
- Define target audience and retention strategy
Return ONLY the prompt, no explanations.""",
            template_structure="Write a {duration} YouTube script about {topic}. Format: {format}. Target audience: {audience}. Hook strategy: {hook}. Key points: {key_points}. CTA: {cta}. SEO keywords: {seo_keywords}.",
            variables=["duration", "topic", "format", "audience", "hook", "key_points", "cta", "seo_keywords"],
            tags=["script", "video", "retention"]
        ),
        PromptTemplate(
            id="youtube_seo",
            name="Video SEO",
            category="youtube",
            description="Generate YouTube SEO and metadata prompts",
            system_prompt="""You are a YouTube SEO specialist. Generate prompts that:
- Optimize titles for CTR and searchability
- Write keyword-rich descriptions with timestamps
- Generate relevant tags and hashtag strategies
- Design thumbnail concepts and A/B testing
Return ONLY the prompt, no explanations.""",
            template_structure="Optimize YouTube SEO for a video about {topic}. Target keywords: {keywords}. Competition level: {competition}. Audience: {audience}. Thumbnail style: {thumbnail_style}. Description length: {desc_length}.",
            variables=["topic", "keywords", "competition", "audience", "thumbnail_style", "desc_length"],
            tags=["seo", "metadata", "thumbnail"]
        )
    ],
    
    PromptCategory.INSTAGRAM.value: [
        PromptTemplate(
            id="insta_caption",
            name="Caption & Hashtags",
            category="instagram",
            description="Generate Instagram caption and hashtag prompts",
            system_prompt="""You are an Instagram content creator. Generate prompts that:
- Write engaging hooks in first 125 characters
- Include storytelling, emojis, and line breaks
- Research and suggest 20-30 relevant hashtags
- Add CTA for engagement (save, share, comment)
Return ONLY the prompt, no explanations.""",
            template_structure="Write an Instagram caption for {content_type} about {topic}. Tone: {tone}. Brand voice: {brand_voice}. CTA: {cta}. Hashtag strategy: {hashtag_strategy}. Character limit: {char_limit}.",
            variables=["content_type", "topic", "tone", "brand_voice", "cta", "hashtag_strategy", "char_limit"],
            tags=["caption", "hashtags", "engagement"]
        ),
        PromptTemplate(
            id="insta_carousel",
            name="Carousel/Reels",
            category="instagram",
            description="Generate Instagram carousel and Reels prompts",
            system_prompt="""You are an Instagram Reels strategist. Generate prompts that:
- Structure multi-slide narratives with hook progression
- Specify visual direction and text overlays
- Include trending audio suggestions and transitions
- Optimize for saves and shares algorithm
Return ONLY the prompt, no explanations.""",
            template_structure="Create an Instagram {format} about {topic}. Slide count: {slide_count}. Narrative arc: {narrative}. Visual style: {visual_style}. Text overlays: {text_overlays}. Audio: {audio}. Engagement goal: {engagement_goal}.",
            variables=["format", "topic", "slide_count", "narrative", "visual_style", "text_overlays", "audio", "engagement_goal"],
            tags=["carousel", "reels", "viral"]
        )
    ],
    
    PromptCategory.BUSINESS.value: [
        PromptTemplate(
            id="biz_plan",
            name="Business Plan",
            category="business",
            description="Generate business plan and strategy prompts",
            system_prompt="""You are a McKinsey-level business strategist. Generate prompts that:
- Include executive summary, market analysis, and financials
- Define competitive advantage and moat
- Specify milestones, KPIs, and risk mitigation
- Address funding requirements and unit economics
Return ONLY the prompt, no explanations.""",
            template_structure="Develop a {plan_type} for {business_idea}. Industry: {industry}. Stage: {stage}. Target market: {market}. Revenue model: {revenue_model}. Funding needed: {funding}. Timeline: {timeline}.",
            variables=["plan_type", "business_idea", "industry", "stage", "market", "revenue_model", "funding", "timeline"],
            tags=["business-plan", "strategy", "funding"]
        ),
        PromptTemplate(
            id="biz_pitch",
            name="Investor Pitch",
            category="business",
            description="Generate investor pitch and presentation prompts",
            system_prompt="""You are a VC and pitch deck expert. Generate prompts that:
- Structure problem, solution, traction, team, and ask
- Include market size (TAM/SAM/SOM) and competitive landscape
- Define use of funds and exit strategy
- Optimize for 3-minute elevator and 15-minute deck
Return ONLY the prompt, no explanations.""",
            template_structure="Create a {pitch_type} for {company}. Stage: {stage}. Amount raising: {amount}. Key metrics: {metrics}. Competitive edge: {edge}. Investor type: {investor_type}. Format: {format}.",
            variables=["pitch_type", "company", "stage", "amount", "metrics", "edge", "investor_type", "format"],
            tags=["pitch", "investor", "deck"]
        )
    ],
    
    PromptCategory.SEO.value: [
        PromptTemplate(
            id="seo_content",
            name="Content Strategy",
            category="seo",
            description="Generate SEO content strategy prompts",
            system_prompt="""You are an SEO director. Generate prompts that:
- Target specific keyword clusters and search intent
- Define content pillars, topic clusters, and internal linking
- Include E-E-A-T signals and semantic SEO
- Address Core Web Vitals and mobile optimization
Return ONLY the prompt, no explanations.""",
            template_structure="Develop an SEO content strategy for {website} in {industry}. Target keywords: {keywords}. Search intent focus: {intent}. Content pillars: {pillars}. Competitors to outrank: {competitors}. Domain authority: {da}.",
            variables=["website", "industry", "keywords", "intent", "pillars", "competitors", "da"],
            tags=["content-strategy", "keywords", "clusters"]
        ),
        PromptTemplate(
            id="seo_technical",
            name="Technical SEO",
            category="seo",
            description="Generate technical SEO audit and optimization prompts",
            system_prompt="""You are a technical SEO auditor. Generate prompts that:
- Audit crawlability, indexability, and rendering
- Analyze schema markup, canonicals, and hreflang
- Check Core Web Vitals and mobile usability
- Address JavaScript SEO and log file analysis
Return ONLY the prompt, no explanations.""",
            template_structure="Conduct a technical SEO audit for {website}. Platform: {platform}. Issues to investigate: {issues}. Tools: {tools}. Priority: {priority}. Reporting format: {format}.",
            variables=["website", "platform", "issues", "tools", "priority", "format"],
            tags=["technical-seo", "audit", "performance"]
        )
    ],
    
    PromptCategory.AI_ML.value: [
        PromptTemplate(
            id="aiml_model",
            name="Model Design",
            category="ai_ml",
            description="Generate AI/ML model architecture prompts",
            system_prompt="""You are an ML engineer and researcher. Generate prompts that:
- Specify model architecture, layers, and hyperparameters
- Define training data requirements and augmentation
- Include evaluation metrics and validation strategy
- Address deployment, monitoring, and drift detection
Return ONLY the prompt, no explanations.""",
            template_structure="Design a {model_type} for {task}. Dataset: {dataset}. Performance target: {performance}. Constraints: {constraints}. Deployment: {deployment}. Monitoring: {monitoring}. Ethics: {ethics}.",
            variables=["model_type", "task", "dataset", "performance", "constraints", "deployment", "monitoring", "ethics"],
            tags=["model-design", "architecture", "training"]
        ),
        PromptTemplate(
            id="aiml_pipeline",
            name="MLOps Pipeline",
            category="ai_ml",
            description="Generate MLOps and data pipeline prompts",
            system_prompt="""You are an MLOps architect. Generate prompts that:
- Design ETL, feature store, and training pipelines
- Include CI/CD for ML, A/B testing, and shadow deployment
- Define monitoring, alerting, and rollback strategies
- Address data versioning, lineage, and governance
Return ONLY the prompt, no explanations.""",
            template_structure="Build an MLOps pipeline for {project}. Scale: {scale}. Tools: {tools}. Automation: {automation}. Testing: {testing}. Governance: {governance}. Budget: {budget}.",
            variables=["project", "scale", "tools", "automation", "testing", "governance", "budget"],
            tags=["mlops", "pipeline", "automation"]
        )
    ]
}


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class GeneratedPrompt:
    """
    Structured container for generated prompt results.
    """
    prompt_text: str = ""
    category: str = ""
    template_id: Optional[str] = None
    variables_used: Dict[str, Any] = field(default_factory=dict)
    model: str = ""
    tokens_used: Dict[str, int] = field(default_factory=dict)
    generation_time: str = ""
    tags: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'prompt_text': self.prompt_text,
            'category': self.category,
            'template_id': self.template_id,
            'variables_used': self.variables_used,
            'model': self.model,
            'tokens_used': self.tokens_used,
            'generation_time': self.generation_time,
            'tags': self.tags
        }


@dataclass
class SaveResult:
    """
    Structured container for save operation results.
    """
    saved: bool = False
    prompt_id: Optional[str] = None
    message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'saved': self.saved,
            'prompt_id': self.prompt_id,
            'message': self.message
        }


# =============================================================================
# MAIN SERVICE CLASS
# =============================================================================

class PromptGeneratorService:
    """
    Main service orchestrating prompt generation operations.
    
    Provides category-based generation, template system, and persistence
    powered by Groq API and MongoDB.
    """
    
    def __init__(self):
        """Initialize generator with Groq client."""
        self._groq_client = None
    
    @property
    def groq_client(self):
        """Lazy initialization of Groq client."""
        if self._groq_client is None:
            self._groq_client = get_groq_client()
        return self._groq_client
    
    def _validate_category(self, category: str) -> str:
        """
        Validate and normalize category input.
        
        Args:
            category: Category string to validate
        
        Returns:
            str: Validated category string
        
        Raises:
            InvalidCategoryError: If category is not supported
        """
        if not category or not isinstance(category, str):
            raise InvalidCategoryError(
                "Category must be a non-empty string.",
                code='INVALID_CATEGORY'
            )
        
        category = category.strip().lower()
        
        valid_categories = PromptCategory.values()
        
        if category not in valid_categories:
            raise InvalidCategoryError(
                f"Invalid category '{category}'. Supported categories: {', '.join(valid_categories)}",
                code='UNSUPPORTED_CATEGORY',
                details={'valid_categories': valid_categories}
            )
        
        return category
    
    def _validate_template_id(self, category: str, template_id: str) -> PromptTemplate:
        """
        Validate template ID exists within category.
        
        Args:
            category: Validated category string
            template_id: Template identifier to validate
        
        Returns:
            PromptTemplate: Validated template object
        
        Raises:
            InvalidTemplateError: If template does not exist
        """
        if not template_id or not isinstance(template_id, str):
            raise InvalidTemplateError(
                "Template ID must be a non-empty string.",
                code='INVALID_TEMPLATE_ID'
            )
        
        templates = TEMPLATES.get(category, [])
        
        for template in templates:
            if template.id == template_id:
                return template
        
        available = [t.id for t in templates]
        raise InvalidTemplateError(
            f"Template '{template_id}' not found in category '{category}'. "
            f"Available templates: {', '.join(available)}",
            code='TEMPLATE_NOT_FOUND',
            details={'available_templates': available}
        )
    
    def _build_generation_prompt(
        self,
        category: str,
        requirements: str,
        template: Optional[PromptTemplate] = None,
        variables: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, str]:
        """
        Build the final prompt for Groq API based on category or template.
        
        Args:
            category: Validated category
            requirements: User requirements description
            template: Optional template to use
            variables: Optional template variables
        
        Returns:
            tuple: (system_prompt, user_prompt)
        """
        if template:
            # Template-based generation
            system_prompt = template.system_prompt
            
            # Fill template structure with variables
            template_text = template.template_structure
            filled_vars = variables or {}
            
            # Replace variables in template
            user_prompt = template_text
            for var in template.variables:
                value = filled_vars.get(var, f"[{var}]")
                user_prompt = user_prompt.replace(f"{{{var}}}", str(value))
            
            # Append requirements if provided
            if requirements:
                user_prompt += f"\n\nAdditional requirements: {requirements}"
            
            return system_prompt, user_prompt
        
        else:
            # Free-form category generation
            category_enum = PromptCategory(category)
            
            system_prompts = {
                PromptCategory.CODING: "You are an expert software engineer. Generate precise, actionable coding prompts with technical specifications, constraints, and success criteria.",
                PromptCategory.RESEARCH: "You are a research methodologist. Generate rigorous academic prompts with clear hypotheses, methodologies, and evidence requirements.",
                PromptCategory.MARKETING: "You are a CMO-level strategist. Generate conversion-focused marketing prompts with audience targeting, channel strategy, and KPIs.",
                PromptCategory.RESUME: "You are an executive career coach. Generate ATS-optimized, achievement-focused resume prompts with quantifiable metrics.",
                PromptCategory.UGC: "You are a UGC strategist. Generate authentic, engaging user-generated content prompts with community guidelines and platform specifics.",
                PromptCategory.YOUTUBE: "You are a YouTube content director. Generate viral-potential video prompts with retention hooks, SEO, and monetization strategy.",
                PromptCategory.INSTAGRAM: "You are an Instagram growth expert. Generate high-engagement content prompts with algorithm optimization and brand consistency.",
                PromptCategory.BUSINESS: "You are a McKinsey consultant. Generate strategic business prompts with market analysis, financials, and competitive positioning.",
                PromptCategory.SEO: "You are an SEO director. Generate data-driven search optimization prompts with keyword strategy, technical requirements, and content architecture.",
                PromptCategory.AI_ML: "You are an ML researcher and engineer. Generate cutting-edge AI/ML prompts with model specifications, training pipelines, and ethical considerations."
            }
            
            system_prompt = system_prompts.get(category_enum, system_prompts[PromptCategory.CODING])
            
            user_prompt = f"Generate a high-quality {category} prompt for: {requirements}\n\n"
            user_prompt += "The generated prompt should be:\n"
            user_prompt += "- Clear and specific with actionable instructions\n"
            user_prompt += "- Include relevant context and constraints\n"
            user_prompt += "- Specify desired output format and length\n"
            user_prompt += "- Optimized for maximum AI response quality\n"
            user_prompt += "- Include role assignment and success criteria"
            
            return system_prompt, user_prompt
    
    def _execute_generation(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7
    ) -> GeneratedPrompt:
        """
        Execute Groq API call for prompt generation.
        
        Args:
            system_prompt: System instruction for generation
            user_prompt: User requirements
            temperature: Sampling temperature
        
        Returns:
            GeneratedPrompt: Structured generation result
        
        Raises:
            GenerationFailedError: If API call fails
        """
        logger.info(f"Executing generation: length={len(user_prompt)}, temp={temperature}")
        
        try:
            result = self.groq_client.chat_completion(
                message=user_prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=4096
            )
            
            generated_text = result.get('content', '').strip()
            
            if not generated_text:
                raise GenerationFailedError(
                    "Groq API returned empty generation result.",
                    code='EMPTY_GENERATION'
                )
            
            return GeneratedPrompt(
                prompt_text=generated_text,
                model=result.get('model', 'unknown'),
                tokens_used=result.get('usage', {}),
                generation_time=datetime.now(timezone.utc).isoformat()
            )
        
        except GroqClientError as e:
            logger.error(f"Groq API error during generation: {e.message}")
            raise GenerationFailedError(
                f"Failed to generate prompt: {e.message}",
                code='API_ERROR',
                details={'api_code': e.code}
            ) from e
        
        except Exception as e:
            logger.error(f"Unexpected error during generation: {str(e)}")
            raise GenerationFailedError(
                f"Unexpected error during generation: {str(e)}",
                code='GENERATION_EXCEPTION',
                details={'error_type': type(e).__name__}
            ) from e
    
    # =============================================================================
    # PUBLIC API METHODS
    # =============================================================================
    
    def generate_prompt(
        self,
        category: str,
        requirements: str,
        template_id: Optional[str] = None,
        variables: Optional[Dict[str, Any]] = None,
        temperature: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Generate a prompt for a specific category with custom requirements.
        
        Args:
            category: Generation category (coding, research, marketing, etc.)
            requirements: User's description of what they need
            template_id: Optional specific template to use
            variables: Optional template variables for template-based generation
            temperature: Optional sampling temperature (0.0-1.0)
        
        Returns:
            dict: Structured generation result with metadata
        
        Raises:
            InvalidCategoryError: If category is not supported
            InvalidTemplateError: If template_id is invalid
            GenerationFailedError: If generation fails
        """
        # Validate inputs
        category = self._validate_category(category)
        
        if not requirements or not isinstance(requirements, str):
            raise PromptGeneratorError(
                "Requirements must be a non-empty string.",
                code='INVALID_REQUIREMENTS'
            )
        
        requirements = requirements.strip()
        
        if len(requirements) < 5:
            raise PromptGeneratorError(
                "Requirements too short. Minimum 5 characters.",
                code='REQUIREMENTS_TOO_SHORT'
            )
        
        # Resolve template if specified
        template = None
        if template_id:
            template = self._validate_template_id(category, template_id)
        
        # Build generation prompt
        system_prompt, user_prompt = self._build_generation_prompt(
            category=category,
            requirements=requirements,
            template=template,
            variables=variables
        )
        
        # Set temperature based on category
        if temperature is None:
            temp_map = {
                PromptCategory.CODING.value: 0.3,
                PromptCategory.RESEARCH.value: 0.4,
                PromptCategory.MARKETING.value: 0.7,
                PromptCategory.RESUME.value: 0.5,
                PromptCategory.UGC.value: 0.7,
                PromptCategory.YOUTUBE.value: 0.7,
                PromptCategory.INSTAGRAM.value: 0.7,
                PromptCategory.BUSINESS.value: 0.5,
                PromptCategory.SEO.value: 0.4,
                PromptCategory.AI_ML.value: 0.3
            }
            temperature = temp_map.get(category, 0.5)
        
        logger.info(
            f"generate_prompt: category={category}, "
            f"template={template_id or 'free-form'}, "
            f"temp={temperature}"
        )
        
        # Execute generation
        result = self._execute_generation(system_prompt, user_prompt, temperature)
        
        # Enrich result with metadata
        result.category = category
        result.template_id = template_id
        result.variables_used = variables or {}
        result.tags = template.tags if template else [category]
        
        return {
            'success': True,
            'generated_prompt': result.to_dict(),
            'generation_method': 'template' if template else 'free-form',
            'category': category
        }
    
    def get_templates(self, category: Optional[str] = None) -> Dict[str, Any]:
        """
        Retrieve available templates for a category or all categories.
        
        Args:
            category: Optional category to filter by
        
        Returns:
            dict: Templates organized by category
        
        Raises:
            InvalidCategoryError: If specified category is invalid
        """
        if category:
            category = self._validate_category(category)
            templates = TEMPLATES.get(category, [])
            return {
                'success': True,
                'category': category,
                'templates': [t.to_dict() for t in templates],
                'total': len(templates)
            }
        
        # Return all categories
        all_templates = {}
        for cat in PromptCategory.values():
            templates = TEMPLATES.get(cat, [])
            all_templates[cat] = {
                'templates': [t.to_dict() for t in templates],
                'total': len(templates)
            }
        
        return {
            'success': True,
            'categories': all_templates,
            'total_categories': len(PromptCategory.values()),
            'total_templates': sum(len(t) for t in TEMPLATES.values())
        }
    
    def generate_from_template(
        self,
        category: str,
        template_id: str,
        variables: Dict[str, Any],
        requirements: Optional[str] = None,
        temperature: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Generate a prompt using a specific template with provided variables.
        
        Args:
            category: Template category
            template_id: Specific template identifier
            variables: Template variable values
            requirements: Optional additional requirements
            temperature: Optional temperature override
        
        Returns:
            dict: Structured generation result
        
        Raises:
            InvalidCategoryError: If category invalid
            InvalidTemplateError: If template not found
            GenerationFailedError: If generation fails
        """
        # Validate inputs
        category = self._validate_category(category)
        template = self._validate_template_id(category, template_id)
        
        # Validate required variables
        missing_vars = [v for v in template.variables if v not in variables or variables[v] is None]
        if missing_vars:
            raise PromptGeneratorError(
                f"Missing required template variables: {', '.join(missing_vars)}",
                code='MISSING_VARIABLES',
                details={'required_variables': template.variables, 'missing': missing_vars}
            )
        
        # Delegate to main generation with template
        return self.generate_prompt(
            category=category,
            requirements=requirements or "",
            template_id=template_id,
            variables=variables,
            temperature=temperature
        )
    
    def save_generated_prompt(
        self,
        user_id: str,
        generated_prompt: Dict[str, Any],
        title: Optional[str] = None,
        tags: Optional[List[str]] = None,
        is_public: bool = False
    ) -> Dict[str, Any]:
        """
        Persist a generated prompt to MongoDB for later retrieval.
        
        Args:
            user_id: MongoDB user ID string
            generated_prompt: Generated prompt data from generate_prompt()
            title: Optional custom title
            tags: Optional custom tags
            is_public: Whether prompt is publicly shareable
        
        Returns:
            dict: Save operation result with prompt ID
        
        Raises:
            SaveFailedError: If database operation fails
        """
        if not user_id:
            raise SaveFailedError(
                "User ID is required for saving.",
                code='MISSING_USER_ID'
            )
        
        if not generated_prompt or not isinstance(generated_prompt, dict):
            raise SaveFailedError(
                "Generated prompt data is required.",
                code='MISSING_PROMPT_DATA'
            )
        
        try:
            # Build document
            document = {
                'user_id': user_id,
                'title': title or f"Generated Prompt - {generated_prompt.get('category', 'unknown')}",
                'category': generated_prompt.get('category', 'unknown'),
                'prompt_text': generated_prompt.get('generated_prompt', {}).get('prompt_text', ''),
                'template_id': generated_prompt.get('generated_prompt', {}).get('template_id'),
                'variables_used': generated_prompt.get('generated_prompt', {}).get('variables_used', {}),
                'generation_method': generated_prompt.get('generation_method', 'unknown'),
                'model': generated_prompt.get('generated_prompt', {}).get('model', 'unknown'),
                'tags': tags or generated_prompt.get('generated_prompt', {}).get('tags', []),
                'is_public': is_public,
                'created_at': datetime.now(timezone.utc),
                'updated_at': datetime.now(timezone.utc)
            }
            
            # Insert into MongoDB
            result = mongo.db.generated_prompts.insert_one(document)
            prompt_id = str(result.inserted_id)
            
            logger.info(
                f"Saved generated prompt: id={prompt_id}, "
                f"user={user_id}, category={document['category']}"
            )
            
            return {
                'success': True,
                'save_result': {
                    'saved': True,
                    'prompt_id': prompt_id,
                    'message': 'Prompt saved successfully.'
                },
                'prompt_summary': {
                    'title': document['title'],
                    'category': document['category'],
                    'created_at': document['created_at'].isoformat()
                }
            }
        
        except Exception as e:
            logger.error(f"Failed to save generated prompt: {str(e)}")
            raise SaveFailedError(
                f"Database save failed: {str(e)}",
                code='SAVE_FAILED',
                details={'error_type': type(e).__name__}
            ) from e


# =============================================================================
# MODULE-LEVEL SERVICE INSTANCE (Singleton Pattern)
# =============================================================================

_generator_service_instance: Optional[PromptGeneratorService] = None


def get_generator_service() -> PromptGeneratorService:
    """
    Retrieve or initialize the singleton PromptGeneratorService instance.
    
    Returns:
        PromptGeneratorService: Singleton service instance
    """
    global _generator_service_instance
    
    if _generator_service_instance is None:
        _generator_service_instance = PromptGeneratorService()
        logger.info("PromptGeneratorService singleton instance created")
    
    return _generator_service_instance


def reset_generator_service():
    """
    Reset the singleton service instance.
    
    Useful for testing or when configuration changes require re-initialization.
    """
    global _generator_service_instance
    _generator_service_instance = None
    logger.info("PromptGeneratorService singleton instance reset")