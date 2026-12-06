"""LLM-based file classification via local llama-server (OpenAI-compatible)."""

from __future__ import annotations

import logging
from pathlib import Path

import openai

_log = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are a file classification assistant. Given a file's name, type, \
and content snippet, assign it to a category path (up to 3 levels deep) \
using slash notation. Respond with ONLY the category path, nothing else.

Examples:
- Work/Consulting/Proposals
- Personal/Finance/Tax Returns
- Projects/hydroMazing/Documentation
- Reference/Technical/Networking
- Temporary/Downloads"""

_USER_TEMPLATE = """\
User context hints: {hints}

File: {filename}
Type: {extension}
Content: {snippet}

Category path:"""


def parse_category(raw: str) -> str:
    """Clean and validate a raw LLM category response.

    Args:
        raw: Raw text response from the LLM.

    Returns:
        Trimmed category path, or 'Uncategorized' if empty.
    """
    cleaned = raw.strip()
    return cleaned if cleaned else "Uncategorized"


def classify_file(
    path: Path,
    snippet: str | None,
    model: str,
    hints: str,
    base_url: str = "http://localhost:11434/v1",
) -> str:
    """Classify a file using the local llama-server LLM.

    Args:
        path: Path to the file (used for name and extension).
        snippet: Extracted content snippet, or None for metadata-only.
        model: Model name (e.g. 'qwen3-coder').
        hints: User-provided context hints to guide classification.
        base_url: llama-server OpenAI-compatible base URL.

    Returns:
        Category path string (e.g. 'Work/Consulting/Proposals').
        Returns 'Uncategorized' on any error.
    """
    user_msg = _USER_TEMPLATE.format(
        hints=hints or "No specific hints provided.",
        filename=path.name,
        extension=path.suffix or "unknown",
        snippet=snippet or "(no extractable content — classify by name/type only)",
    )

    try:
        client = openai.OpenAI(base_url=base_url, api_key="ignored")
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.1,
        )
        return parse_category(response.choices[0].message.content or "")
    except (openai.APIConnectionError, openai.APIError, ConnectionError, TimeoutError) as e:
        _log.warning(
            "Ollama failed for %s; falling back to Uncategorized: %s", path.name, e
        )
        return "Uncategorized"
