import re
import hashlib
from typing import List, Dict, Any, Set
from app.schemas.tailor import ATSScoreBreakdown
from app.services.cache import cache

TECH_KEYWORDS = {
    "python", "fastapi", "django", "flask", "postgresql", "sqlite", "mysql", "mongodb",
    "redis", "celery", "docker", "kubernetes", "aws", "gcp", "azure", "git",
    "rest", "graphql", "ci/cd", "linux", "javascript", "typescript", "react",
    "node.js", "html5", "css3", "sql", "nosql", "kafka", "rabbitmq", "microservices",
    "agile", "scrum", "unit testing", "pytest", "orm", "sqlalchemy", "jwt", "oauth",
    "pandas", "numpy", "machine learning", "pytorch", "tensorflow", "ai", "llm"
}

ACTION_VERBS = {
    "engineered", "architected", "developed", "built", "designed", "implemented",
    "optimized", "scaled", "reduced", "increased", "automated", "streamlined",
    "spearheaded", "integrated", "refactored", "accelerated", "deployed", "delivered"
}

def extract_tokens(text: str) -> Set[str]:
    text_clean = re.sub(r"[^a-zA-Z0-9#\+\./\- ]", " ", text.lower())
    words = set(text_clean.split())
    found = set()
    for kw in TECH_KEYWORDS:
        if kw in text_clean:
            found.add(kw)
    for w in words:
        if w in TECH_KEYWORDS:
            found.add(w)
    return found

def extract_action_verbs(text: str) -> List[str]:
    words = re.findall(r"\b[a-zA-Z]+\b", text.lower())
    return [w for w in words if w in ACTION_VERBS]

def calculate_ats_score(resume_data: Dict[str, Any], job_text: str) -> ATSScoreBreakdown:
    raw_hash = hashlib.sha256((str(resume_data) + job_text).encode("utf-8")).hexdigest()
    cache_key = f"ats_score_{raw_hash}"
    cached = cache.get(cache_key)
    if cached:
        cached.cached = True
        return cached

    resume_text_parts = [
        resume_data.get("title", ""),
        resume_data.get("summary", ""),
        " ".join(resume_data.get("skills", []))
    ]
    for exp in resume_data.get("experience", []):
        resume_text_parts.append(exp.get("role", ""))
        resume_text_parts.append(" ".join(exp.get("bullets", [])))
    for proj in resume_data.get("projects", []):
        resume_text_parts.append(" ".join(proj.get("tech_stack", [])))
        resume_text_parts.append(" ".join(proj.get("bullets", [])))
    
    resume_full_text = " ".join(resume_text_parts)

    job_tokens = extract_tokens(job_text)
    resume_tokens = extract_tokens(resume_full_text)

    if not job_tokens:
        job_tokens = {"python", "rest", "git", "sql"}

    matched = sorted(list(job_tokens.intersection(resume_tokens)))
    missing = sorted(list(job_tokens - resume_tokens))

    kw_ratio = len(matched) / len(job_tokens) if job_tokens else 1.0
    kw_pct = round(kw_ratio * 100, 1)

    action_verbs = extract_action_verbs(resume_full_text)
    verb_score = min(100.0, round(len(action_verbs) * 12.5, 1))

    overall = round((kw_pct * 0.75) + (verb_score * 0.25), 1)

    recommendations = []
    if missing:
        recommendations.append(f"Incorporate target keywords: {', '.join(missing[:5])}.")
    if verb_score < 70:
        recommendations.append("Strengthen experience bullet points with quantitative impact verbs (e.g. 'Optimized', 'Scaled').")
    if kw_pct < 60:
        recommendations.append("Align your technical skills section directly with the job's stated requirements.")
    if not recommendations:
        recommendations.append("Excellent ATS alignment. Ready for direct recruiter review.")

    breakdown = ATSScoreBreakdown(
        overall_score=overall,
        keyword_match_percentage=kw_pct,
        matched_skills=matched,
        missing_skills=missing,
        action_verb_score=verb_score,
        recommendations=recommendations,
        cached=False
    )

    cache.set(cache_key, breakdown)
    return breakdown
