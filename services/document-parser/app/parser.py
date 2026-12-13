
import zipfile
from io import BytesIO
from pathlib import Path

from app.pdf_parser import parse_pdf
from app.docx_parser import parse_docx


def detect_file_type(
    filename: str,
    content: bytes
) -> str:

    extension = Path(filename).suffix.lower()

    if extension == ".pdf":

        if not content.startswith(b"%PDF-"):
            raise ValueError(
                "Invalid PDF file signature."
            )

        return "pdf"

    elif extension == ".docx":

        if not zipfile.is_zipfile(
            BytesIO(content)
        ):
            raise ValueError(
                "Invalid DOCX file signature."
            )

        try:
            with zipfile.ZipFile(
                BytesIO(content)
            ) as archive:

                if "word/document.xml" not in archive.namelist():
                    raise ValueError(
                        "Invalid DOCX document structure."
                    )

        except zipfile.BadZipFile as exc:
            raise ValueError(
                "Corrupted DOCX archive."
            ) from exc

        return "docx"

    else:
        raise ValueError(
            "Unsupported file type. Only PDF and DOCX are allowed."
        )


def parse_document(
    filename: str,
    content: bytes
) -> dict:

    file_type = detect_file_type(
        filename,
        content
    )

    if file_type == "pdf":

        result = parse_pdf(content)

        full_text = "\n\n".join(
            page["text"]
            for page in result["pages"]
        ).strip()

    elif file_type == "docx":

        result = parse_docx(content)
        full_text = result["text"]

    else:
        raise ValueError("Unsupported document type.")

    if not full_text:
        raise ValueError(
            "No readable text was extracted."
        )

    result["text"] = full_text
    result["file_type"] = file_type

    return result
