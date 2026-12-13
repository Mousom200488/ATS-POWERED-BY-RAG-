
import hashlib
import logging
import os
import re
import secrets

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.services.ingestion import process_resume

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/resumes",
    tags=["Resumes"],
)

STORAGE_PATH = Path(
    os.getenv(
        "RESUME_STORAGE_PATH",
        "/app/storage/resumes",
    )
)

MAX_FILE_SIZE = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

ALLOWED_EXTENSIONS = {
    f".{extension.lower()}"
    for extension in settings.ALLOWED_RESUME_EXTENSIONS
}


def normalize_phone(phone: str) -> str:
    phone = re.sub(r"[\s().-]", "", phone.strip())

    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", phone):
        raise HTTPException(
            status_code=422,
            detail=(
                "Invalid phone number. Use international format, "
                "for example +919876543210"
            ),
        )

    return phone


@router.post("/upload")
async def upload_resume(
    phone_number: str = Form(...),
    first_name: str = Form("Candidate"),
    last_name: str = Form(""),
    email: str = Form(""),
    keywords: str = Form("", max_length=2000),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    phone_number = normalize_phone(phone_number)

    original_filename = Path(
        file.filename or "resume"
    ).name

    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported",
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Maximum upload size is "
                f"{settings.MAX_UPLOAD_SIZE_MB} MB"
            ),
        )

    checksum = hashlib.sha256(content).hexdigest()

    STORAGE_PATH.mkdir(
        parents=True,
        exist_ok=True,
    )

    stored_filename = f"{secrets.token_hex(16)}{extension}"
    destination = STORAGE_PATH / stored_filename

    candidate = db.query(Candidate).filter(
        Candidate.phone_number == phone_number
    ).first()

    clean_first_name = first_name.strip()
    clean_last_name = last_name.strip() or None
    clean_email = email.strip().lower() or None
    recruiter_keywords = list(dict.fromkeys(
        item.strip()
        for item in re.split(r"[,;\n]", keywords)
        if item.strip()
    ))
    if len(recruiter_keywords) > 50 or any(len(item) > 100 for item in recruiter_keywords):
        raise HTTPException(
            status_code=422,
            detail="Provide at most 50 keywords, each 100 characters or fewer",
        )

    if clean_email:
        existing_email = db.query(Candidate).filter(
            func.lower(Candidate.email) == clean_email,
            Candidate.phone_number != phone_number,
        ).first()

        if existing_email:
            raise HTTPException(
                status_code=409,
                detail="Email already belongs to another candidate",
            )

    if candidate is None:
        candidate = Candidate(
            phone_number=phone_number,
            first_name=clean_first_name or "Candidate",
            last_name=clean_last_name,
            email=clean_email,
        )
        db.add(candidate)
    else:
        if clean_first_name:
            candidate.first_name = clean_first_name

        if clean_last_name:
            candidate.last_name = clean_last_name

        if clean_email:
            candidate.email = clean_email

    if recruiter_keywords:
        profile_data = dict(candidate.profile_data or {})
        existing_keywords = profile_data.get("recruiter_keywords", [])
        if not isinstance(existing_keywords, list):
            existing_keywords = []
        profile_data["recruiter_keywords"] = list(dict.fromkeys(
            [*existing_keywords, *recruiter_keywords]
        ))
        candidate.profile_data = profile_data

    db.flush()
    candidate_id = candidate.candidate_id

    destination.write_bytes(content)

    resume = Resume(
        candidate_id=candidate_id,
        phone_number=phone_number,
        original_filename=original_filename,
        stored_filename=stored_filename,
        storage_type="LOCAL",
        storage_path=str(destination),
        file_extension=extension.lstrip("."),
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(content),
        checksum_sha256=checksum,
        processing_status="PROCESSING",
    )

    try:
        db.add(resume)
        db.commit()
        db.refresh(resume)

    except IntegrityError:
        db.rollback()
        destination.unlink(missing_ok=True)

        logger.exception("Resume database insertion failed")

        raise HTTPException(
            status_code=409,
            detail="Candidate or resume data violates a database constraint",
        )

    try:
        ingestion_result = await process_resume(
            db=db,
            file_path=str(destination),
            filename=original_filename,
            phone_number=phone_number,
            resume_id=resume.resume_id,
            candidate_id=candidate_id,
        )

        return {
            "success": True,
            "message": "Resume uploaded and processed successfully",
            "phone_number": phone_number,
            "candidate_id": candidate_id,
            "resume_id": str(resume.resume_id),
            "processing_status": "COMPLETED",
            "ingestion": ingestion_result,
        }

    except Exception:
        logger.exception(
            "Resume processing failed for resume_id=%s",
            resume.resume_id,
        )

        raise HTTPException(
            status_code=500,
            detail={
                "message": "Resume uploaded but processing failed",
                "phone_number": phone_number,
                "resume_id": str(resume.resume_id),
                "processing_status": "FAILED",
            },
        )

    finally:
        await file.close()
