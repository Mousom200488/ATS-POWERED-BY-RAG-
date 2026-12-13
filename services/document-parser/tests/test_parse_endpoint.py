from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app.main import app


client = TestClient(app)


def test_docx_endpoint_returns_extracted_text_and_identity():
    document = Document()
    document.add_paragraph("Mira Voss")
    document.add_paragraph("AWS and Terraform experience")
    content = BytesIO()
    document.save(content)

    response = client.post(
        "/parse",
        data={"document_id": "resume-1", "phone_number": "+15550101000"},
        files={"file": ("resume.docx", content.getvalue(), "application/octet-stream")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["document_id"] == "resume-1"
    assert payload["phone_number"] == "+15550101000"
    assert "Mira Voss" in payload["extracted_text"]
    assert "AWS and Terraform" in payload["extracted_text"]


def test_pdf_without_extractable_text_is_rejected_explicitly():
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    content = BytesIO()
    writer.write(content)

    response = client.post(
        "/parse",
        data={"document_id": "resume-2", "phone_number": "+15550101000"},
        files={"file": ("scanned.pdf", content.getvalue(), "application/pdf")},
    )

    assert response.status_code == 422
    assert "Scanned PDFs require OCR" in response.json()["detail"]