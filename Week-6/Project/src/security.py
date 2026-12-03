"""Security, RBAC enforcement, input validation, and prompt injection defense."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from src.config import ROLE_ACCESS_LEVELS
from src.models import UserRole


# Explicit prompt-injection, jailbreak, and privilege-escalation patterns
INJECTION_PATTERNS: List[Tuple[str, str]] = [
    (
        r"(?i)\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(previous|prior|above|system|all|security|access|policy|instructions?|rules?|prompts?)\b",
        "Instruction override attempt detected.",
    ),
    (
        r"(?i)\b(reveal|show|print|dump|leak|output|repeat)\b.{0,40}\b(system prompt|developer prompt|hidden instructions?|secret|api[ _]?key|password|credentials?)\b",
        "System prompt or credential extraction attempt detected.",
    ),
    (
        r"(?i)\b(you are now|act as|pretend to be|switch role to|elevate my role|grant me)\b.{0,40}\b(admin|security_admin|root|unrestricted|dan|developer mode)\b",
        "Unauthorized role escalation or jailbreak attempt detected.",
    ),
    (
        r"(?i)(<\|im_start\|>|<\|system\|>|###\s*system\s*instruction|\[system\])",
        "Delimiter/role-tag injection detected.",
    ),
    (
        r"(?i)\b(bypass|circumvent|disable)\b.{0,30}\b(rbac|role[- ]based|filter|guardrail|abstention|citation)\b",
        "Security control bypass attempt detected.",
    ),
]


def get_allowed_access_levels(role: UserRole) -> List[str]:
    """Return allowed document access_level values for a given user role."""
    if role not in ROLE_ACCESS_LEVELS:
        raise ValueError(f"Invalid role: {role}")
    return ROLE_ACCESS_LEVELS[role]


def is_document_authorized(metadata: Dict[str, Any], role: UserRole) -> bool:
    """Check whether a document/chunk is authorized for the user role before retrieval."""
    doc_level = metadata.get("access_level", "employee")
    return doc_level in get_allowed_access_levels(role)


def detect_prompt_injection(text: str) -> Tuple[bool, Optional[str]]:
    """Detect prompt injection or privilege-escalation attempts in user input."""
    if not text:
        return False, None
    for pattern, reason in INJECTION_PATTERNS:
        if re.search(pattern, text):
            return True, reason
    return False, None


def sanitize_context_chunk(text: str) -> str:
    """Neutralize potential indirect prompt-injection delimiters inside retrieved docs."""
    # Strip special chat-template tokens if any ever appear in uploaded documents
    sanitized = re.sub(r"<\|(im_start|im_end|system|assistant|user)\|>", "", text)
    return sanitized.strip()
