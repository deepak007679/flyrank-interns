from typing import List, Dict, Any, Optional
from pydantic import ConfigDict, BaseModel

class ATSScoreBreakdown(BaseModel):
    overall_score: float
    keyword_match_percentage: float
    matched_skills: List[str]
    missing_skills: List[str]
    action_verb_score: float
    recommendations: List[str]
    cached: bool = False

class TailorAnalyzeRequest(BaseModel):
    resume_id: int
    job_id: int

class TailorGenerateRequest(BaseModel):
    resume_id: int
    job_id: int

class TailorResponse(BaseModel):
    tailored_resume_id: int
    ats_score_before: float
    ats_score_after: float
    tailored_content: Dict[str, Any]
    diff_summary: str
    tokens_used: int
    estimated_cost_usd: float
    pdf_download_url: str

class LLMCostLogResponse(BaseModel):
    id: int
    user_id: int
    job_id: Optional[int]
    operation: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    created_at: Any

    model_config = ConfigDict(from_attributes=True)

