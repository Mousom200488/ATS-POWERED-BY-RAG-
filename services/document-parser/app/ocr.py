
import io
import os

from PIL import Image, ImageOps
import pytesseract


# Windows local-development configuration.
# Docker uses the Tesseract installation inside the image.
tesseract_cmd = os.getenv("TESSERACT_CMD")

if tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd


def extract_text_from_image(
    image_bytes: bytes,
    language: str = "eng"
) -> str:

    try:
        image = Image.open(
            io.BytesIO(image_bytes)
        )

        image = image.convert("RGB")

        # Basic preprocessing to improve OCR quality
        image = ImageOps.grayscale(image)
        image = ImageOps.autocontrast(image)

        text = pytesseract.image_to_string(
            image,
            lang=language,
            config="--psm 3"
        )

        return text.strip()

    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract executable not found. "
            "Install Tesseract or configure TESSERACT_CMD."
        ) from exc

    except pytesseract.TesseractError as exc:
        raise RuntimeError(
            f"Tesseract OCR failed: {exc}"
        ) from exc

    except Exception as exc:
        raise RuntimeError(
            f"Image processing failed: {exc}"
        ) from exc
