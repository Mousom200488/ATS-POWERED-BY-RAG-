
import re
from fastapi import HTTPException


def normalize_phone(phone: str) -> str:
    if not phone:
        raise HTTPException(
            status_code=422,
            detail="Phone number is required"
        )

    value = phone.strip()

    if not re.fullmatch(r"\+?[0-9\s().-]+", value):
        raise HTTPException(
            status_code=422,
            detail="Invalid phone number"
        )

    digits = re.sub(r"\D", "", value)

    if not 8 <= len(digits) <= 15:
        raise HTTPException(
            status_code=422,
            detail="Phone number must contain 8 to 15 digits"
        )

    return ("+" if value.startswith("+") else "") + digits
