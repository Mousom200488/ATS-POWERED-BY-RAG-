
import fitz

from app.ocr import extract_text_from_image


def parse_pdf(content: bytes) -> dict:

    try:
        document = fitz.open(
            stream=content,
            filetype="pdf"
        )

    except Exception as exc:
        raise ValueError(
            "Unable to open PDF. File may be corrupted."
        ) from exc

    if document.needs_pass:
        document.close()
        raise ValueError(
            "Password-protected PDFs are not supported."
        )

    if document.page_count == 0:
        document.close()
        raise ValueError("PDF contains no pages.")

    pages = []
    warnings = []
    ocr_used = False

    try:
        for index, page in enumerate(document):

            page_number = index + 1

            text = page.get_text("text").strip()
            method = "pymupdf"

            # Attempt OCR when the page has very little
            # extractable text. This also covers scanned
            # PDFs whose image structure is unusual.
            if len(text) < 30:

                try:
                    pixmap = page.get_pixmap(
                        matrix=fitz.Matrix(2, 2),
                        alpha=False
                    )

                    image_bytes = pixmap.tobytes("png")

                    ocr_text = extract_text_from_image(
                        image_bytes
                    )

                    if ocr_text:
                        text = ocr_text
                        method = "pymupdf+ocr"
                        ocr_used = True

                    else:
                        warnings.append(
                            f"Page {page_number}: "
                            "No readable text found by OCR."
                        )

                except RuntimeError as exc:
                    warnings.append(
                        f"Page {page_number}: OCR unavailable: {exc}"
                    )

            pages.append({
                "page_number": page_number,
                "text": text,
                "extraction_method": method
            })

    finally:
        document.close()

    if ocr_used:
        extraction_method = "pymupdf+ocr"
    else:
        extraction_method = "pymupdf"

    return {
        "pages": pages,
        "total_pages": len(pages),
        "warnings": warnings,
        "ocr_used": ocr_used,
        "extraction_method": extraction_method
    }
