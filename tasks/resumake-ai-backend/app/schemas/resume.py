from typing import List, Optional
from pydantic import ConfigDict, BaseModel, Field

class ExperienceItem(BaseModel):
    company: str
    role: str
    start_date: str
    end_date: str = "Present"
    bullets: List[str] = []

class EducationItem(BaseModel):
    institution: str
    degree: str
    field: str
    graduation_year: str

class ProjectItem(BaseModel):
    name: str
    tech_stack: List[str] = []
    bullets: List[str] = []
    link: Optional[str] = None

class ResumeBase(BaseModel):
    title: str = Field(..., min_length=2)
    summary: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    contact_location: str = ""
    skills: List[str] = []
    experience: List[ExperienceItem] = []
    education: List[EducationItem] = []
    projects: List[ProjectItem] = []

class ResumeCreate(ResumeBase):
    pass

class ResumeUpdate(ResumeBase):
    pass

class ResumeResponse(ResumeBase):
    id: int
    user_id: int

    model_config = ConfigDict(from_attributes=True)

