
from typing import Optional

from pydantic import BaseModel


class DocumentMetadata(BaseModel):
    document_id: str
    phone_number: str
    filename: str
    file_type: str
    page_count: Optional[int] = None


class ParseResponse(BaseModel):
    status: str
    document_id: str
    phone_number: str
    filename: str
    file_type: str
    page_count: Optional[int] = None
    extracted_text: str
    character_count: int
    parser_version: str
