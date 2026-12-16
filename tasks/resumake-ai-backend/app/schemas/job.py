from typing import List
from pydantic import ConfigDict, BaseModel, Field

class JobCreate(BaseModel):
    title: str = Field(..., min_length=2)
    company: str = ""
    location: str = "Remote"
    description_text: str = Field(..., min_length=20)

class JobResponse(BaseModel):
    id: int
    title: str
    company: str
    location: str
    description_text: str
    extracted_skills: List[str] = []

    model_config = ConfigDict(from_attributes=True)

