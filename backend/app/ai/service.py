from __future__ import annotations

import re
from typing import Any, Dict, List

POSITIVE_WORDS = {
    "excellent", "strong", "great", "good", "positive", "motivated", "happy", "excited",
    "successful", "effective", "reliable", "clear", "confident", "improved", "growth",
    "opportunity", "high", "quality", "impact", "winning", "progress", "stronger",
    "fast", "secure", "efficient", "valuable"
}
NEGATIVE_WORDS = {
    "weak", "poor", "slow", "risk", "delayed", "negative", "confused", "decline",
    "problem", "issue", "concern", "unclear", "difficult", "limited", "low", "failure",
    "inconsistent", "unknown", "late", "unstable"
}
TECHNICAL_KEYWORDS = {
    "python", "flask", "fastapi", "sql", "postgresql", "mysql", "java", "javascript",
    "typescript", "react", "node", "docker", "kubernetes", "aws", "azure", "machine learning",
    "data analysis", "leadership", "stakeholder management", "communication", "analytics",
    "agile", "api", "etl", "tableau", "power bi"
}


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[A-Za-z][A-Za-z\-+#]{1,}", (text or "").lower())


def _extract_keywords(text: str, limit: int = 8) -> List[str]:
    tokens = [token for token in _tokenize(text) if len(token) > 3]
    counts = {}
    for token in tokens:
        if token in {"with", "from", "that", "this", "into", "have", "your", "they", "them", "than"}:
            continue
        counts[token] = counts.get(token, 0) + 1
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _ in ranked[:limit]]


def analyze_text_document(text: str, file_type: str = "text") -> Dict[str, Any]:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Document text is required.")

    cleaned = text.strip()
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    summary = " ".join(sentences[:2]).strip() if sentences else cleaned[:300]

    tokens = _tokenize(cleaned)
    positive_hits = sum(1 for token in tokens if token in POSITIVE_WORDS)
    negative_hits = sum(1 for token in tokens if token in NEGATIVE_WORDS)

    if positive_hits > negative_hits:
        sentiment = "positive"
    elif negative_hits > positive_hits:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    confidence = max(0.35, min(0.96, 0.5 + ((positive_hits - negative_hits) / max(1, len(tokens))) + 0.2))
    keywords = _extract_keywords(cleaned)

    return {
        "summary": summary[:600],
        "sentiment": sentiment,
        "confidence": round(confidence, 2),
        "keywords": keywords,
        "word_count": len(tokens),
        "tone": sentiment,
        "document_type": file_type,
    }


def _normalize_skill_phrase(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def analyze_resume_for_job(resume: str, job_description: str) -> Dict[str, Any]:
    score = score_resume_against_job(resume, job_description)
    resume_terms = {term for term in _tokenize(resume) if len(term) > 3}
    job_terms = {term for term in _tokenize(job_description) if len(term) > 3}
    missing = sorted(job_terms - resume_terms)
    matched = sorted(job_terms & resume_terms)

    top_skills = []
    for skill in sorted(TECHNICAL_KEYWORDS, key=len):
        if skill in resume.lower() and skill not in top_skills:
            top_skills.append(skill)

    recommendations = []
    if missing:
        recommendations.append(f"Add stronger coverage for: {', '.join(missing[:5])}.")
    if score < 80:
        recommendations.append("Highlight measurable outcomes and align your experience more closely to the job requirements.")
    if not recommendations:
        recommendations.append("Your resume is already well aligned to the role. Keep quantifying impact and technical depth.")

    return {
        "match_score": round(score, 2),
        "skills_found": top_skills[:8],
        "missing_skills": missing[:8],
        "recommendations": recommendations,
        "summary": "Resume shows good alignment with the role requirements." if score >= 75 else "Resume needs stronger alignment to the target role.",
    }


def score_resume_against_job(resume: str, job_description: str) -> float:
    if not isinstance(resume, str) or not resume.strip():
        raise ValueError("Resume text is required.")
    if not isinstance(job_description, str) or not job_description.strip():
        raise ValueError("Job description is required.")

    resume_tokens = _tokenize(resume)
    job_tokens = _tokenize(job_description)
    if not resume_tokens or not job_tokens:
        return 0.0

    skill_matches = 0
    seen = set()
    for term in job_tokens:
        if term in resume_tokens and term not in seen:
            skill_matches += 1
            seen.add(term)

    coverage = (skill_matches / max(1, len(set(job_tokens)))) * 100
    keyword_bonus = min(30, (len(set(resume_tokens) & set(job_tokens)) / max(1, len(set(job_tokens)))) * 30)
    quality_bonus = 10 if len(resume_tokens) > 40 else 0
    final_score = max(0.0, min(100.0, coverage + keyword_bonus + quality_bonus))
    return round(final_score, 2)
