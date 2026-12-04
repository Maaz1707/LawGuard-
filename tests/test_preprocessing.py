import unicodedata

from scripts.preprocess_dataset import ipc_section, normalize_text, redact


def test_unicode_normalization_and_whitespace():
    text = normalize_text(["Ａ  B\t C", " second  paragraph "])
    assert text == "A B C\n\nsecond paragraph"
    assert unicodedata.is_normalized("NFKC", text)


def test_redaction_flags_supported_identifier_patterns():
    text, flags = redact("Contact person@example.org or +91 9876543210; PAN ABCDE1234F")
    assert "person@example.org" not in text
    assert "9876543210" not in text
    assert "ABCDE1234F" not in text
    assert set(flags) == {"email", "indian_mobile", "pan_like"}


def test_ipc_label_validation_is_strict():
    assert ipc_section("Section 120B in The Indian Penal Code") == "120B"
    assert ipc_section("BNS 61") is None

