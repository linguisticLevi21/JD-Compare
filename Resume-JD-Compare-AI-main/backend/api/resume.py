
import os
import tempfile

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, Field

from backend.services.resume_parser import parse_resume
from backend.services.profile_extractor import extract_candidate_profile

router = APIRouter(prefix="/resume", tags=["Resume"])
MAX_RESUME_SIZE = 2 * 1024 * 1024  # 2 MB
MAX_RESUME_TEXT_LENGTH = 20_000


@router.post("/upload")
async def upload_resume(file: UploadFile = File(...)):
    extension = os.path.splitext(file.filename)[1].lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported."
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=extension
        ) as temp_file:
            content = await file.read(MAX_RESUME_SIZE + 1)
            
            if len(content) > MAX_RESUME_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail="Resume file must be smaller than 2 MB."
                )
            
            temp_file.write(content)
            temp_path = temp_file.name

        extracted_text = parse_resume(temp_path)

        return {
            "filename": file.filename,
            "extracted_text": extracted_text,
            "character_count": len(extracted_text)
        }

    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to process resume."
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


class ResumeAnalysisRequest(BaseModel):
    resume_text: str = Field(min_length=1, max_length=20_000)


@router.post("/extract-profile")
async def extract_profile(request: ResumeAnalysisRequest):
    try:
        extraction = extract_candidate_profile(request.resume_text)

        profile = extraction["profile"]
        usage = extraction["usage"]

        return {
            "success": True,
            "candidate_profile": profile.model_dump(),
            "usage": usage,
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
