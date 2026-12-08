
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.resume import router as resume_router
from backend.api.job import router as job_router
from backend.api.matching import router as matching_router
from backend.api.suggestions import router as suggestions_router
from backend.api.email import router as email_router
from backend.api.workflow import router as workflow_router

app = FastAPI(
    title="ResumePilot AI",
    description="AI-powered resume analysis and job matching",
    version="1.0.0"
)
app.include_router(resume_router)
app.include_router(job_router)
app.include_router(matching_router)
app.include_router(suggestions_router)
app.include_router(email_router)
app.include_router(workflow_router)

# Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this before production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to ResumePilot AI",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy"
    }
