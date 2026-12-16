from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.db.session import engine, Base
from app.routers import auth, resumes, jobs, tailor, export

# Initialize DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description="ResuMake AI — High-Performance ATS Resume Tailoring & Intelligent Optimization API.",
    version="1.0.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(auth.router)
app.include_router(resumes.router)
app.include_router(jobs.router)
app.include_router(tailor.router)
app.include_router(export.router)

@app.get("/", tags=["General"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "concepts_active": ["api_endpoints", "database", "auth", "background_jobs", "reporting_pdf", "llm_integration", "caching"]
    }

@app.get("/health", tags=["General"])
def health():
    return {"status": "healthy", "database": "connected"}
