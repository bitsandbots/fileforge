"""Embedding-based similarity detection for near-duplicates."""

from __future__ import annotations

import logging
from collections import defaultdict

import openai

from fileforge.models import FileRecord

_log = logging.getLogger(__name__)


def generate_embedding(
    text: str,
    model: str = "nomic-embed-text",
    base_url: str = "http://localhost:11434/v1",
) -> list[float]:
    """Generate an embedding for text using Ollama.

    Args:
        text: Text to embed.
        model: Embedding model name served by Ollama.
        base_url: Ollama OpenAI-compatible base URL.

    Returns:
        List of floats representing the embedding.
        Returns empty list on error (graceful degradation).
    """
    if not text or not text.strip():
        return []

    try:
        client = openai.OpenAI(base_url=base_url, api_key="ignored")
        response = client.embeddings.create(model=model, input=text)
        return response.data[0].embedding
    except (openai.APIConnectionError, openai.APIError, ConnectionError, TimeoutError) as e:
        _log.warning("Ollama embedding failed; skipping: %s", e)
        return []


def find_near_duplicates(
    records: list[FileRecord],
    threshold: float = 0.92,
) -> list[list[FileRecord]]:
    """Group records with similar embeddings.

    Uses cosine similarity. Records without embeddings are excluded.

    Args:
        records: FileRecords with embeddings.
        threshold: Similarity threshold (0-1). 1.0 = identical, 0.5 = moderate.

    Returns:
        List of groups. Each group has 2+ similar records.
    """
    from scipy.spatial.distance import cosine

    with_embeddings = [r for r in records if r.embedding]
    if len(with_embeddings) < 2:
        return []

    groups: dict[int, list[FileRecord]] = defaultdict(list)
    used: set[int] = set()

    for i, record_a in enumerate(with_embeddings):
        if i in used:
            continue

        group = [record_a]
        used.add(i)

        for j in range(i + 1, len(with_embeddings)):
            if j in used:
                continue
            record_b = with_embeddings[j]

            similarity = 1 - cosine(record_a.embedding, record_b.embedding)
            if similarity >= threshold:
                group.append(record_b)
                used.add(j)

        if len(group) > 1:
            groups[i] = group

    return list(groups.values())
