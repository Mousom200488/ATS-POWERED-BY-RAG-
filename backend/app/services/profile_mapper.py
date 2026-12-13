from datetime import datetime, timezone
from typing import Any
from uuid import UUID


def apply_extracted_profile(
    candidate: Any,
    extracted: dict[str, Any],
    resume_id: UUID,
    filename: str,
    email_available: bool = True,
) -> None:
    if extracted["first_name"] and (
        not candidate.first_name
        or candidate.first_name.strip().lower() == "candidate"
    ):
        candidate.first_name = extracted["first_name"]

    if extracted["last_name"] and not candidate.last_name:
        candidate.last_name = extracted["last_name"]

    if extracted["email"] and not candidate.email and email_available:
        candidate.email = extracted["email"].lower()

    if extracted["location"] and not candidate.location:
        candidate.location = extracted["location"]

    if extracted["skills"] and not candidate.skills:
        candidate.skills = extracted["skills"]

    if extracted["experience_years"] is not None and candidate.experience_years is None:
        candidate.experience_years = extracted["experience_years"]

    profile_data = dict(candidate.profile_data or {})
    profile_data["resume_profile"] = {
        **extracted["profile_data"],
        "first_name": extracted["first_name"],
        "last_name": extracted["last_name"],
        "email": extracted["email"],
        "phone_number": extracted["phone_number"],
        "location": extracted["location"],
        "experience_years": extracted["experience_years"],
        "source_resume_id": str(resume_id),
        "source_filename": filename,
        "extracted_at": datetime.now(timezone.utc).isoformat(),
    }
    candidate.profile_data = profile_data