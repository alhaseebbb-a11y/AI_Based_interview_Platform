import html
import re

_CONTROL_CHAR_PATTERN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(value: str) -> str:
    """Remove control characters and escape HTML entities before persistence."""
    cleaned = _CONTROL_CHAR_PATTERN.sub("", value.strip())
    return html.escape(cleaned, quote=False)
