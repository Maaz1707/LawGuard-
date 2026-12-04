from __future__ import annotations

import hashlib
import io
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import pytesseract
from PIL import Image
from docx import Document as DocxDocument
from pypdf import PdfReader

from services.intelligence.language import identify_language


class IngestionError(ValueError):
    pass


class UnsupportedCapability(IngestionError):
    pass


ALLOWED = {
    "text/plain", "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/png", "image/jpeg", "audio/wav", "audio/mpeg",
}


def safe_filename(name: str) -> str:
    return Path(name).name.replace("\x00", "")[:255] or "upload"


def extract_document(data: bytes, media_type: str, filename: str, max_bytes: int = 10 * 1024 * 1024) -> dict:
    if media_type not in ALLOWED:
        raise IngestionError("unsupported media type")
    if not data or len(data) > max_bytes:
        raise IngestionError("file is empty or exceeds the configured size limit")
    filename = safe_filename(filename)
    if media_type == "text/plain":
        text = data.decode("utf-8", errors="strict")
        method = "utf8-text"
    elif media_type == "application/pdf":
        reader = PdfReader(io.BytesIO(data))
        if len(reader.pages) > 250:
            raise IngestionError("PDF page count exceeds 250")
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
        method = "pypdf"
        if len(text.strip()) < 30:
            raise UnsupportedCapability("scanned PDF requires OCR page rendering; upload page images for local OCR")
    elif media_type.endswith("wordprocessingml.document"):
        document = DocxDocument(io.BytesIO(data))
        text = "\n".join(paragraph.text for paragraph in document.paragraphs)
        method = "python-docx"
    elif media_type.startswith("image/"):
        image = Image.open(io.BytesIO(data)); image.verify()
        image = Image.open(io.BytesIO(data))
        if image.width * image.height > 40_000_000:
            raise IngestionError("image dimensions exceed the safety limit")
        text = pytesseract.image_to_string(image, config="--psm 6")
        method = "tesseract-ocr"
    elif media_type == "audio/wav":
        with wave.open(io.BytesIO(data)) as audio:
            duration = audio.getnframes() / max(audio.getframerate(), 1)
        if duration > 1800:
            raise IngestionError("audio duration exceeds 30 minutes")
        raise UnsupportedCapability("audio validated but local speech-to-text model is not installed; no transcript was fabricated")
    else:
        raise UnsupportedCapability("MP3 accepted for validation but local speech-to-text is unavailable")
    if not text.strip():
        raise IngestionError("no text could be extracted")
    language = identify_language(text)
    return {
        "filename": filename, "sha256": hashlib.sha256(data).hexdigest(), "byte_size": len(data),
        "media_type": media_type, "extraction_method": method, "original_text": text,
        "transformed_text": text, "language": language, "model_compatible": language["serving_model_compatible"],
    }

