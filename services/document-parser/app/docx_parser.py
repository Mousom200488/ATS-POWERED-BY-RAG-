
import io

from docx import Document


def parse_docx(content: bytes) -> dict:

    try:
        document = Document(
            io.BytesIO(content)
        )

    except Exception as exc:
        raise ValueError(
            "Unable to read DOCX. File may be corrupted or invalid."
        ) from exc

    extracted_parts = []

    # Extract normal paragraphs
    for paragraph in document.paragraphs:

        text = paragraph.text.strip()

        if text:
            extracted_parts.append(text)

    # Extract tables
    for table_index, table in enumerate(
        document.tables,
        start=1
    ):

        extracted_parts.append(
            f"\n[TABLE {table_index}]"
        )

        for row in table.rows:

            row_values = []

            for cell in row.cells:

                cell_text = " ".join(
                    cell.text.split()
                )

                row_values.append(cell_text)

            extracted_parts.append(
                " | ".join(row_values)
            )

    full_text = "\n".join(
        extracted_parts
    ).strip()

    if not full_text:
        raise ValueError(
            "DOCX document contains no readable text."
        )

    return {
        "text": full_text,
        "pages": [
            {
                "page_number": 1,
                "text": full_text,
                "extraction_method": "python-docx"
            }
        ],
        "total_pages": None,
        "warnings": [
            "DOCX physical page numbers are not available "
            "through python-docx. Page 1 represents the "
            "logical extracted document, not a verified "
            "physical page."
        ],
        "ocr_used": False,
        "extraction_method": "python-docx"
    }
