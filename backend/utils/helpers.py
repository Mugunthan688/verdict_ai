"""
utils/helpers.py
─────────────────
General-purpose helper functions for file handling, validation, JSON
processing, string normalisation, and logging utilities.

Pure helpers — no FastAPI, no Pydantic, no service dependencies.
Safe to import into any API or service module.
"""

from __future__ import annotations

import hashlib
import json
import logging
import mimetypes
import os
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Union

logger = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════════════════
#  CONSTANTS
# ══════════════════════════════════════════════════════════════════════════════

ALLOWED_EXTENSIONS: set  = {".pdf"}
ALLOWED_MIME_TYPES: set  = {"application/pdf"}
MAX_FILENAME_LENGTH: int  = 255
MAX_FILE_SIZE_MB: float   = 20.0
MAX_FILE_SIZE_BYTES: int  = int(MAX_FILE_SIZE_MB * 1024 * 1024)


# ══════════════════════════════════════════════════════════════════════════════
#  FILE VALIDATION
# ══════════════════════════════════════════════════════════════════════════════

def validate_pdf(file):
    """
    Validate that an uploaded file is a legitimate PDF.

    Accepts FastAPI UploadFile objects, filename strings, or raw bytes.
    Performs three checks:
        1. Filename extension must be .pdf
        2. MIME type must be application/pdf  (if detectable)
        3. File magic bytes must start with %PDF  (if bytes provided)

    Returns
    -------
    (is_valid: bool, message: str)

    Examples
    --------
    >>> validate_pdf("report.pdf")
    (True, 'File is a valid PDF.')
    >>> validate_pdf("malware.exe")
    (False, "Invalid file extension '.exe'. Only PDF files are accepted.")
    """
    if isinstance(file, (str, Path)):
        filename     = str(file)
        content_type = mimetypes.guess_type(filename)[0] or ""
        raw_bytes    = None
    elif isinstance(file, bytes):
        filename     = "upload.pdf"
        content_type = ""
        raw_bytes    = file
    else:
        # FastAPI UploadFile
        filename     = getattr(file, "filename", "") or ""
        content_type = getattr(file, "content_type", "") or ""
        raw_bytes    = None

    # 1. Extension
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, (
            f"Invalid file extension '{ext}'. Only PDF files are accepted."
            if ext else "File has no extension. Only PDF files are accepted."
        )

    # 2. MIME type
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        return False, f"Invalid MIME type '{content_type}'. Expected 'application/pdf'."

    # 3. Magic bytes
    if raw_bytes is not None:
        if not raw_bytes.startswith(b"%PDF"):
            return False, "File content does not match PDF format (missing %PDF header)."

    return True, "File is a valid PDF."


def validate_file_size(file_bytes: bytes, max_mb: float = MAX_FILE_SIZE_MB):
    """
    Check that file bytes do not exceed the allowed size limit.

    Returns
    -------
    (is_valid: bool, message: str)
    """
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > max_mb:
        return False, f"File size {size_mb:.2f} MB exceeds the maximum allowed {max_mb:.1f} MB."
    return True, f"File size {size_mb:.2f} MB is within the allowed limit."


def validate_filename(filename: str):
    """
    Validate a filename for safety and length.

    Rejects empty names, names that are too long, null bytes, and
    path traversal attempts.

    Returns
    -------
    (is_valid: bool, message: str)
    """
    if not filename or not filename.strip():
        return False, "Filename is empty."

    if len(filename) > MAX_FILENAME_LENGTH:
        return False, f"Filename exceeds maximum length of {MAX_FILENAME_LENGTH} characters."

    if "\x00" in filename:
        return False, "Filename contains invalid null bytes."

    safe = os.path.basename(filename)
    if safe != filename:
        return False, "Filename contains path traversal characters."

    return True, "Filename is valid."


def sanitise_filename(filename: str) -> str:
    """
    Return a safe version of a filename by stripping paths, replacing spaces,
    removing unsafe characters, and truncating to MAX_FILENAME_LENGTH.

    Examples
    --------
    >>> sanitise_filename("../../etc/My Report (Final).pdf")
    'My_Report_Final.pdf'
    """
    name = os.path.basename(filename)
    name = unicodedata.normalize("NFKD", name)
    name = name.encode("ascii", "ignore").decode("ascii")
    name = re.sub(r"\s+", "_", name)
    name = re.sub(r"[^\w.\-]", "", name)
    name = re.sub(r"_+", "_", name)
    name = name.strip("_.-")
    return name[:MAX_FILENAME_LENGTH] if len(name) > MAX_FILENAME_LENGTH else name or "upload.pdf"


def get_file_size_kb(file_bytes: bytes) -> float:
    """Return file size in kilobytes, rounded to 2 decimal places."""
    return round(len(file_bytes) / 1024, 2)


# ══════════════════════════════════════════════════════════════════════════════
#  JSON PROCESSING
# ══════════════════════════════════════════════════════════════════════════════

def safe_json_loads(raw: str, default: Any = None) -> Any:
    """
    Parse a JSON string without raising exceptions.
    Returns `default` on any parse error.

    Examples
    --------
    >>> safe_json_loads('{"key": 1}')
    {'key': 1}
    >>> safe_json_loads('not json', default={})
    {}
    """
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        logger.debug("safe_json_loads failed: %s", exc)
        return default


def safe_json_dumps(obj: Any, indent: Optional[int] = None, default: str = "{}") -> str:
    """
    Serialise an object to JSON without raising exceptions.
    Non-serialisable values are coerced to their string representation.
    Returns `default` string on failure.
    """
    try:
        return json.dumps(obj, indent=indent, default=str, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        logger.debug("safe_json_dumps failed: %s", exc)
        return default


def flatten_dict(data: dict, parent_key: str = "", separator: str = ".") -> dict:
    """
    Flatten a nested dictionary into a single-level dict using dot notation.

    Examples
    --------
    >>> flatten_dict({"a": {"b": 1, "c": {"d": 2}}})
    {'a.b': 1, 'a.c.d': 2}
    """
    items: dict = {}
    for k, v in data.items():
        new_key = f"{parent_key}{separator}{k}" if parent_key else k
        if isinstance(v, dict):
            items.update(flatten_dict(v, new_key, separator))
        else:
            items[new_key] = v
    return items


def filter_none_values(data: dict) -> dict:
    """
    Recursively remove keys with None values from a dictionary.

    Examples
    --------
    >>> filter_none_values({"a": 1, "b": None, "c": {"d": None, "e": 2}})
    {'a': 1, 'c': {'e': 2}}
    """
    result = {}
    for k, v in data.items():
        if v is None:
            continue
        if isinstance(v, dict):
            nested = filter_none_values(v)
            if nested:
                result[k] = nested
        else:
            result[k] = v
    return result


def deep_merge(base: dict, override: dict) -> dict:
    """
    Deep merge `override` into `base`. Values in `override` take precedence.
    Neither input is mutated.

    Examples
    --------
    >>> deep_merge({"a": 1, "b": {"c": 2}}, {"b": {"d": 3}, "e": 4})
    {'a': 1, 'b': {'c': 2, 'd': 3}, 'e': 4}
    """
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


# ══════════════════════════════════════════════════════════════════════════════
#  STRING NORMALISATION
# ══════════════════════════════════════════════════════════════════════════════

def normalise_company_name(name: str) -> str:
    """
    Normalise a company name: strip whitespace, expand abbreviations, title-case.

    Examples
    --------
    >>> normalise_company_name("  acme  pvt  ltd  ")
    'Acme Private Limited'
    """
    if not name:
        return ""
    name = re.sub(r"\s+", " ", name.strip())
    abbreviations = {
        r"\bPvt\b":  "Private",
        r"\bLtd\b":  "Limited",
        r"\bInc\b":  "Incorporated",
        r"\bCorp\b": "Corporation",
        r"\bMfg\b":  "Manufacturing",
        r"\bMfrs\b": "Manufacturers",
        r"\b&\b":    "and",
    }
    for pattern, replacement in abbreviations.items():
        name = re.sub(pattern, replacement, name, flags=re.IGNORECASE)
    return name.strip().title()


def normalise_sector(sector: str) -> str:
    """
    Normalise a sector string to a lowercase slug.

    Examples
    --------
    >>> normalise_sector("Food Processing")
    'food_processing'
    >>> normalise_sector("IT & Services")
    'it_services'
    """
    if not sector:
        return "default"
    slug = sector.strip().lower()
    slug = re.sub(r"[&/\\+]", " ", slug)
    slug = re.sub(r"\s+", "_", slug)
    slug = re.sub(r"[^\w]", "", slug)
    slug = re.sub(r"_+", "_", slug).strip("_")
    return slug or "default"


def normalise_financial_year(fy: str) -> str:
    """
    Normalise a financial year string to 'YYYY-YY' format.

    Examples
    --------
    >>> normalise_financial_year("FY2023-24")
    '2023-24'
    >>> normalise_financial_year("2023-2024")
    '2023-24'
    >>> normalise_financial_year("FY 2023")
    '2023-24'
    """
    if not fy:
        return ""
    fy = re.sub(r"[Ff][Yy]\.?\s*", "", fy).strip()
    match = re.search(r"(\d{4})[-\u2013](\d{4})", fy)
    if match:
        return f"{match.group(1)}-{match.group(2)[2:]}"
    match = re.search(r"(\d{4})[-\u2013](\d{2})", fy)
    if match:
        return f"{match.group(1)}-{match.group(2)}"
    match = re.search(r"(\d{4})", fy)
    if match:
        year = int(match.group(1))
        return f"{year}-{str(year + 1)[2:]}"
    return fy.strip()


def truncate(text: str, max_length: int = 200, suffix: str = "\u2026") -> str:
    """
    Truncate a string to `max_length` characters, appending `suffix` if cut.

    Examples
    --------
    >>> truncate("Hello World", max_length=5)
    'Hello…'
    """
    if not text or len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


# ══════════════════════════════════════════════════════════════════════════════
#  IDENTIFIER & TIMESTAMP UTILITIES
# ══════════════════════════════════════════════════════════════════════════════

def generate_request_id() -> str:
    """
    Generate a short unique request ID for tracing.
    Format: 'REQ-<8 hex chars>'
    """
    return f"REQ-{uuid.uuid4().hex[:8]}"


def generate_case_id(company_name: str) -> str:
    """
    Generate a deterministic case ID from company name + current date.
    Format: 'CASE-<YYYYMMDD>-<6 hex chars>'
    """
    today  = datetime.now(timezone.utc).strftime("%Y%m%d")
    digest = hashlib.sha256(company_name.strip().lower().encode()).hexdigest()[:6]
    return f"CASE-{today}-{digest}"


def utc_now_iso() -> str:
    """Return the current UTC timestamp as an ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()


def elapsed_ms(start: datetime) -> float:
    """Return milliseconds elapsed since `start` datetime (UTC-aware)."""
    delta = datetime.now(timezone.utc) - start
    return round(delta.total_seconds() * 1000, 2)


# ══════════════════════════════════════════════════════════════════════════════
#  RESPONSE ENVELOPE HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def success_envelope(data: Any, message: str = "Success") -> dict:
    """
    Wrap a result in a standard success response envelope.

    Returns
    -------
    {"status": "success", "message": ..., "timestamp": ..., "data": ...}
    """
    return {
        "status":    "success",
        "message":   message,
        "timestamp": utc_now_iso(),
        "data":      data,
    }


def error_envelope(message: str, detail: Optional[str] = None, code: int = 400) -> dict:
    """
    Wrap an error in a standard error response envelope.

    Returns
    -------
    {"status": "error", "code": ..., "message": ..., "detail": ..., "timestamp": ...}
    """
    return {
        "status":    "error",
        "code":      code,
        "message":   message,
        "detail":    detail,
        "timestamp": utc_now_iso(),
    }