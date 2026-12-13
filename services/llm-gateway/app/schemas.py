
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class GenerateRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    system_prompt: str = Field(
        ...,
        min_length=1,
        max_length=20000
    )

    user_prompt: str = Field(
        ...,
        min_length=1,
        max_length=50000
    )

    model: Optional[str] = None

    temperature: float = Field(
        default=0.2,
        ge=0.0,
        le=2.0
    )

    top_p: float = Field(
        default=0.9,
        gt=0.0,
        le=1.0
    )

    num_predict: int = Field(
        default=2048,
        ge=1,
        le=4096
    )


class GenerateResponse(BaseModel):

    status: str

    model: str

    response: str

    prompt_tokens: Optional[int] = None

    completion_tokens: Optional[int] = None

    total_duration_ns: Optional[int] = None
