
import logging
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.grounding_engine import validate_grounding


# ==================================================
# LOGGING CONFIGURATION
# ==================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


# ==================================================
# FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="ATS Grounding Validator",
    description="Validates answer citations, evidence provenance and claim support",
    version="1.1.0",
)


# ==================================================
# REQUEST SCHEMA
# ==================================================

class GroundingRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    candidate_id: str | None = Field(default=None, min_length=1, max_length=64)
    phone_number: str | None = Field(default=None, min_length=3, max_length=30)

    answer: str = Field(
        min_length=1,
        max_length=30000,
    )

    citations: list[dict[str, Any]] = Field(
        min_length=1,
        max_length=200,
    )

    evidence: list[dict[str, Any]] = Field(
        min_length=1,
        max_length=200,
    )

    @model_validator(mode="after")
    def require_candidate_scope(self):
        if not self.candidate_id and not self.phone_number:
            raise ValueError("candidate_id or phone_number is required")
        return self


# ==================================================
# HEALTH CHECK
# ==================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "grounding-validator",
        "version": "1.1.0",
    }


# ==================================================
# GROUNDING VALIDATION
# ==================================================

@app.post("/validate")
def validate(payload: GroundingRequest):

    logger.info(
        "Grounding validation started. "
        "Evidence count: %s, Citation count: %s",
        len(payload.evidence),
        len(payload.citations),
    )

    try:

        result = validate_grounding(
            phone_number=payload.phone_number,
            candidate_id=payload.candidate_id,
            answer=payload.answer,
            citations=payload.citations,
            evidence=payload.evidence,
        )

        logger.info(
            "Grounding validation completed. Decision: %s",
            result.get("decision"),
        )

        return {
            "status": "success",
            **result,
        }

    except Exception:

        logger.exception(
            "Grounding validation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Grounding validation failed",
        )
