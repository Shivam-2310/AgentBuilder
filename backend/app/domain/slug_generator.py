"""URL-safe slug generation from agent names."""

import re
import unicodedata


def generate_slug(name: str, existing_slugs: set[str] | None = None) -> str:
    """Generate a URL-safe slug from an agent name.

    Handles:
    - Unicode normalization (é → e, ü → u, etc.)
    - Special character removal
    - Whitespace → hyphens
    - Duplicate prevention with numeric suffix

    Args:
        name: The agent/brand name to slugify.
        existing_slugs: Set of already-used slugs to avoid duplicates.

    Returns:
        A unique, URL-safe slug string.
    """
    # Normalize unicode
    slug = unicodedata.normalize("NFKD", name)
    slug = slug.encode("ascii", "ignore").decode("ascii")

    # Lowercase and replace non-alphanumeric with hyphens
    slug = slug.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")

    # Collapse multiple hyphens
    slug = re.sub(r"-{2,}", "-", slug)

    if not slug:
        slug = "agent"

    # Ensure uniqueness
    if existing_slugs:
        base = slug
        counter = 1
        while slug in existing_slugs:
            slug = f"{base}-{counter}"
            counter += 1

    return slug
