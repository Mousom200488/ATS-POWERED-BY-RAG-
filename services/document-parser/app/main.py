
import io
import logging
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pypdf import PdfReader
from docx import Document

from app.schemas import ParseResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ATS Document Parser",
    version="2.0.0"
)

PARSER_VERSION = "2.0.0"
MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def extract_pdf(content: bytes) -> tuple[str, int]:
    reader = PdfReader(io.BytesIO(content))

    text_parts = []
    for page in reader.pages:
        text_parts.append(page.extract_text() or "")

    return "\n".join(text_parts), len(reader.pages)


def extract_docx(content: bytes) -> tuple[str, int]:
    document = Document(io.BytesIO(content))

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    table_text = []
    for table in document.tables:
        for row in table.rows:
            table_text.append(
                " | ".join(cell.text.strip() for cell in row.cells)
            )

    extracted = "\n".join(paragraphs + table_text)
    return extracted, 1


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "document-parser",
        "version": PARSER_VERSION
    }


@app.post("/parse", response_model=ParseResponse)
async def parse_resume(
    file: UploadFile = File(...),
    document_id: str = Form(...),
    phone_number: str = Form(...)
):
    if not phone_number.startswith("+"):
        raise HTTPException(
            status_code=422,
            detail="phone_number must use international format"
        )

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    content = await file.read()

    if not content:
        raise HTTPException(400, "Uploaded file is empty")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "File exceeds 10 MB limit")

    try:
        if extension == ".pdf":
            extracted_text, page_count = extract_pdf(content)
            file_type = "PDF"
        else:
            extracted_text, page_count = extract_docx(content)
            file_type = "DOCX"

    except Exception as exc:
        logger.exception("Document parsing failed")
        raise HTTPException(
            status_code=422,
            detail=f"Unable to parse document: {str(exc)}"
        )

    if not extracted_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No extractable text found. Scanned PDFs require OCR."
        )

    return ParseResponse(
        status="COMPLETED",
        document_id=document_id,
        phone_number=phone_number,
        filename=file.filename or "unknown",
        file_type=file_type,
        page_count=page_count,
        extracted_text=extracted_text,
        character_count=len(extracted_text),
        parser_version=PARSER_VERSION
    )
