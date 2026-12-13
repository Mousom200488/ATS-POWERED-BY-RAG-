
from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class JobCreate(BaseModel):
    job_title: str = Field(min_length=1, max_length=255)

    department: Optional[str] = Field(default=None, max_length=150)
    location: Optional[str] = Field(default=None, max_length=255)
    employment_type: Optional[str] = Field(default=None, max_length=50)

    experience_min: Optional[Decimal] = Field(
        default=None,
        ge=0,
        max_digits=5,
        decimal_places=2,
    )

    experience_max: Optional[Decimal] = Field(
        default=None,
        ge=0,
        max_digits=5,
        decimal_places=2,
    )

    required_skills: list[str] = Field(default_factory=list)

    job_description: Optional[str] = None

    job_status: str = Field(
        default="OPEN",
        min_length=1,
        max_length=30,
    )

    @field_validator(
        "job_title",
        "department",
        "location",
        "employment_type",
        "job_description",
    )
    @classmethod
    def strip_strings(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value

    @field_validator("job_status")
    @classmethod
    def normalize_status(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("required_skills")
    @classmethod
    def normalize_skills(cls, values: list[str]) -> list[str]:
        return list(
            dict.fromkeys(
                skill.strip()
                for skill in values
                if skill and skill.strip()
            )
        )

    @model_validator(mode="after")
    def validate_experience_range(self):
        if (
            self.experience_min is not None
            and self.experience_max is not None
            and self.experience_max < self.experience_min
        ):
            raise ValueError(
                "experience_max cannot be less than experience_min"
            )
        return self


class JobUpdate(BaseModel):
    job_title: Optional[str] = Field(default=None, min_length=1, max_length=255)

    department: Optional[str] = Field(default=None, max_length=150)
    location: Optional[str] = Field(default=None, max_length=255)
    employment_type: Optional[str] = Field(default=None, max_length=50)

    experience_min: Optional[Decimal] = Field(
        default=None,
        ge=0,
        max_digits=5,
        decimal_places=2,
    )

    experience_max: Optional[Decimal] = Field(
        default=None,
        ge=0,
        max_digits=5,
        decimal_places=2,
    )

    required_skills: Optional[list[str]] = None
    job_description: Optional[str] = None
    job_status: Optional[str] = Field(default=None, min_length=1, max_length=30)

    @field_validator(
        "job_title",
        "department",
        "location",
        "employment_type",
        "job_description",
    )
    @classmethod
    def strip_strings(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value

    @field_validator("job_status")
    @classmethod
    def normalize_status(cls, value):
        if value is not None:
            return value.strip().upper()
        return value

    @field_validator("required_skills")
    @classmethod
    def normalize_skills(cls, values):
        if values is not None:
            return list(
                dict.fromkeys(
                    skill.strip()
                    for skill in values
                    if skill and skill.strip()
                )
            )
        return values

    @model_validator(mode="after")
    def validate_experience_range(self):
        minimum = self.experience_min
        maximum = self.experience_max

        if minimum is not None and maximum is not None and maximum < minimum:
            raise ValueError(
                "experience_max cannot be less than experience_min"
            )

        return self


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: UUID
    job_title: str

    department: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None

    experience_min: Optional[Decimal] = None
    experience_max: Optional[Decimal] = None

    required_skills: list = Field(default_factory=list)
    job_description: Optional[str] = None
    job_status: str

    created_by: Optional[UUID] = None

    created_at: datetime
    updated_at: datetime
