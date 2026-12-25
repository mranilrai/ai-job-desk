"""Checks an uploaded file before any money is spent on reading it."""

import base64
import io
from dataclasses import dataclass

from PIL import Image, ImageOps
from pypdf import PdfReader

MAX_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 5
MAX_IMAGE_SIDE = 2000
MAX_IMAGE_PIXELS = 50_000_000
IMAGE_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


class BadFile(Exception):
    """The file cannot be used. The message is safe to show to the user."""


@dataclass
class CheckedFile:
    media_type: str
    data: bytes  # the original file
    claude_block: dict  # the same file in the form Claude takes


def check_file(data: bytes) -> CheckedFile:
    """Decides the type from the content. The name and claimed type are not trusted."""
    if not data:
        raise BadFile("The file is empty.")
    if len(data) > MAX_BYTES:
        raise BadFile("The file is larger than 10 MB.")
    if data.startswith(b"%PDF-"):
        return check_pdf(data)
    return check_image(data)


def check_pdf(data: bytes) -> CheckedFile:
    try:
        pages = len(PdfReader(io.BytesIO(data)).pages)
    except Exception:  # pypdf raises many kinds of error on damaged or locked files
        raise BadFile("This PDF is damaged or needs a password.") from None
    if not 1 <= pages <= MAX_PDF_PAGES:
        raise BadFile(f"A PDF can have 1 to {MAX_PDF_PAGES} pages.")
    return CheckedFile(
        "application/pdf", data, block("document", "application/pdf", data)
    )


def check_image(data: bytes) -> CheckedFile:
    try:
        image = Image.open(io.BytesIO(data), formats=list(IMAGE_TYPES))
        media_type = IMAGE_TYPES[image.format]
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise BadFile("The photo has too many pixels.")
        # Phones save photos sideways with a "turn me" note. Turn them for real.
        image = ImageOps.exif_transpose(image)
        # Smaller photos cost less to read.
        image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
        small = io.BytesIO()
        image.convert("RGB").save(small, "JPEG", quality=88)
    except BadFile:
        raise
    except Exception:  # Pillow raises many kinds of error on damaged files
        raise BadFile("Send a PDF, JPG, PNG or WEBP file.") from None
    return CheckedFile(media_type, data, block("image", "image/jpeg", small.getvalue()))


def block(kind: str, media_type: str, data: bytes) -> dict:
    encoded = base64.standard_b64encode(data).decode()
    source = {"type": "base64", "media_type": media_type, "data": encoded}
    return {"type": kind, "source": source}
