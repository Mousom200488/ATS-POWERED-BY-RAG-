
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


class CandidateCreate(BaseModel):
    phone_number: str = Field(
        ...,
        min_length=7,
        max_length=30,
    )

    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    email: Optional[EmailStr] = None
    location: Optional[str] = Field(default=None, max_length=255)

    skills: list[str] = Field(default_factory=list)

    experience_years: Optional[Decimal] = Field(
        default=None,
        ge=0,
        le=99.99,
        max_digits=5,
        decimal_places=2,
    )

    candidate_status: str = Field(
        default="ACTIVE",
        max_length=30,
    )

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Phone number cannot be empty")

        return value

    @field_validator("first_name", "last_name", "location")
    @classmethod
    def strip_optional_strings(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value


class CandidateUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    email: Optional[EmailStr] = None
    location: Optional[str] = Field(default=None, max_length=255)
    skills: Optional[list[str]] = None

    experience_years: Optional[Decimal] = Field(
        default=None,
        ge=0,
        le=99.99,
        max_digits=5,
        decimal_places=2,
    )

    candidate_status: Optional[str] = Field(
        default=None,
        max_length=30,
    )

    @field_validator("first_name", "last_name", "location")
    @classmethod
    def strip_optional_strings(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value


class CandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    candidate_id: str
    phone_number: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    skills: list = Field(default_factory=list)
    profile_data: dict[str, Any] = Field(default_factory=dict)
    experience_years: Optional[Decimal] = None
    candidate_status: str

    created_at: datetime
    updated_at: datetime


class CandidateSummaryResponse(BaseModel):
    candidate_id: str
    phone_number: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    experience_years: Optional[Decimal] = None
    profile_data: dict[str, Any] = Field(default_factory=dict)
