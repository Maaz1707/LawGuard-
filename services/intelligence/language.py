from __future__ import annotations

import re

from langdetect import DetectorFactory, LangDetectException, detect

DetectorFactory.seed = 42
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
HINGLISH_MARKERS = {"hai", "tha", "nahi", "kiya", "mujhe", "usne", "mera", "ghar"}
MARATHI_MARKERS = {"आहे", "होता", "नाही", "त्याने", "माझे", "पोलीस"}


def identify_language(text: str) -> dict:
    tokens = {item.casefold() for item in re.findall(r"\w+", text)}
    if DEVANAGARI_RE.search(text):
        language = "mr" if any(marker in text for marker in MARATHI_MARKERS) else "hi"
        confidence = 0.65
    elif len(tokens & HINGLISH_MARKERS) >= 2:
        language, confidence = "hinglish", 0.7
    else:
        try:
            detected = detect(text)
        except LangDetectException:
            detected = "und"
        language, confidence = ("en", 0.75) if detected == "en" else (detected, 0.55)
    return {
        "language": language, "confidence": confidence,
        "serving_model_compatible": language == "en",
        "action": "PROCESS" if language == "en" else "ABSTAIN_OR_TRANSLATE_WITH_REVIEW",
    }

