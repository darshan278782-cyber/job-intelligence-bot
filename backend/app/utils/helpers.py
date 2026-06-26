"""
General utility helpers.

Common functions used across the application:
- File handling
- String processing
- Data sanitization
- UUID generation
"""

from __future__ import annotations

import hashlib
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


def generate_uuid() -> str:
    """Generate a new UUID4 string."""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing unsafe characters.

    Args:
        filename: Original filename.

    Returns:
        Sanitized filename safe for filesystem use.
    """
    # Remove path separators and null bytes
    filename = filename.replace("/", "_").replace("\\", "_").replace("\0", "")
    # Remove leading dots (hidden files)
    filename = filename.lstrip(".")
    # Replace multiple spaces/underscores
    filename = re.sub(r"[\s]+", "_", filename)
    # Remove non-alphanumeric except dots, dashes, underscores
    filename = re.sub(r"[^\w\-.]", "", filename)
    # Limit length
    name, ext = Path(filename).stem, Path(filename).suffix
    if len(name) > 200:
        name = name[:200]
    return f"{name}{ext}" if ext else name


def get_file_extension(filename: str) -> str:
    """Get lowercase file extension without dot."""
    return Path(filename).suffix.lower().lstrip(".")


def compute_file_hash(content: bytes) -> str:
    """Compute SHA-256 hash of file content."""
    return hashlib.sha256(content).hexdigest()


def truncate_text(text: str, max_length: int = 500, suffix: str = "...") -> str:
    """Truncate text to max_length, adding suffix if truncated."""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def clean_text(text: str) -> str:
    """
    Clean text by removing extra whitespace, special characters,
    and normalizing line breaks.
    """
    # Replace tabs and multiple spaces with single space
    text = re.sub(r"\t", " ", text)
    text = re.sub(r" {2,}", " ", text)
    # Normalize line breaks
    text = re.sub(r"\r\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove zero-width characters
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
    return text.strip()


def extract_emails(text: str) -> list[str]:
    """Extract email addresses from text."""
    pattern = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    return list(set(re.findall(pattern, text)))


def extract_phone_numbers(text: str) -> list[str]:
    """Extract phone numbers from text (supports international formats)."""
    patterns = [
        r"\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}",
        r"\(\d{3}\)\s*\d{3}[-.\s]?\d{4}",
        r"\d{3}[-.\s]\d{3}[-.\s]\d{4}",
        r"\+\d{10,13}",
    ]
    results = set()
    for pattern in patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            cleaned = re.sub(r"[^\d+]", "", match)
            if 7 <= len(cleaned) <= 15:
                results.add(match.strip())
    return list(results)


def extract_urls(text: str) -> list[str]:
    """Extract URLs from text."""
    pattern = r"https?://[^\s<>\"')\]]*[^\s<>\"')\].,;:!?]"
    return list(set(re.findall(pattern, text)))


def extract_linkedin_url(text: str) -> Optional[str]:
    """Extract LinkedIn profile URL from text."""
    pattern = r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-]+"
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        url = match.group(0)
        if not url.startswith("http"):
            url = f"https://{url}"
        return url
    return None


def extract_github_url(text: str) -> Optional[str]:
    """Extract GitHub profile URL from text."""
    pattern = r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+"
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        url = match.group(0)
        if not url.startswith("http"):
            url = f"https://{url}"
        return url
    return None


def chunk_list(lst: list, chunk_size: int) -> list[list]:
    """Split a list into chunks of specified size."""
    return [lst[i: i + chunk_size] for i in range(0, len(lst), chunk_size)]


def flatten_list(nested: list[list]) -> list:
    """Flatten a list of lists into a single list."""
    return [item for sublist in nested for item in sublist]


def deduplicate_preserve_order(items: list) -> list:
    """Remove duplicates while preserving order."""
    seen = set()
    result = []
    for item in items:
        key = item.lower() if isinstance(item, str) else item
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def safe_get(data: dict, *keys: str, default: Any = None) -> Any:
    """
    Safely traverse nested dictionaries.

    Usage:
        value = safe_get(data, "response", "results", 0, "title")
    """
    current = data
    for key in keys:
        try:
            if isinstance(current, dict):
                current = current.get(key, default)
            elif isinstance(current, (list, tuple)) and isinstance(key, int):
                current = current[key]
            else:
                return default
        except (IndexError, KeyError, TypeError):
            return default
    return current


def format_salary(amount: Optional[float], currency: str = "USD") -> str:
    """Format salary amount for display."""
    if amount is None:
        return "Not specified"
    if amount >= 1000:
        return f"{currency} {amount:,.0f}"
    return f"{currency} {amount:.2f}"


def calculate_experience_years(text: str) -> Optional[float]:
    """
    Extract years of experience from text.

    Handles formats like:
    - "5 years"
    - "3-5 years"
    - "5+ years"
    - "2.5 years"
    """
    patterns = [
        r"(\d+\.?\d*)\s*\+?\s*years?",
        r"(\d+)\s*-\s*(\d+)\s*years?",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            groups = match.groups()
            if len(groups) == 2:
                # Range: return the average
                return (float(groups[0]) + float(groups[1])) / 2
            return float(groups[0])
    return None
