"""Story processing and cleaning utilities."""

import re
from typing import List

import structlog

logger = structlog.get_logger()

# Patterns to remove
PATTERNS_TO_REMOVE = [
    r"Let's call (him|her|them) \w+",
    r"We'll call (him|her|them) \w+",
    r"I'll call (him|her|them) \w+",
    r"Let's say (his|her|their) name (is|was) \w+",
    r"For the sake of this story, (I'll|we'll) call (him|her|them) \w+",
]


def clean_story(text: str) -> str:
    """
    Clean generated story text.

    Removes:
    - "Let's call her/him X" patterns
    - Extra whitespace
    - Any preamble/postamble

    Args:
        text: Raw story text

    Returns:
        Cleaned story text
    """
    original_length = len(text)

    # Remove unwanted patterns
    for pattern in PATTERNS_TO_REMOVE:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)

    # Remove title if present (e.g., "Title: The Revenge\n")
    text = re.sub(r"^(Title|TITLE):\s*.*?\n", "", text, flags=re.MULTILINE)

    # Remove extra whitespace
    text = re.sub(r'\n\s*\n', '\n\n', text)  # Multiple newlines → double newline
    text = re.sub(r' +', ' ', text)  # Multiple spaces → single space
    text = text.strip()

    cleaned_length = len(text)

    if cleaned_length < original_length:
        logger.debug(
            "story_cleaned",
            original_length=original_length,
            cleaned_length=cleaned_length,
            removed_chars=original_length - cleaned_length,
        )

    return text


def count_words(text: str) -> int:
    """
    Count words in text.

    Args:
        text: Text to count

    Returns:
        Word count
    """
    words = text.split()
    return len(words)


def validate_length(text: str, min_words: int = 500, max_words: int = 900) -> bool:
    """
    Validate story length.

    Args:
        text: Story text
        min_words: Minimum word count
        max_words: Maximum word count

    Returns:
        True if within range, False otherwise
    """
    word_count = count_words(text)

    if word_count < min_words:
        logger.warning("story_too_short", word_count=word_count, min_words=min_words)
        return False

    if word_count > max_words:
        logger.warning("story_too_long", word_count=word_count, max_words=max_words)
        return False

    return True


def extract_preview(text: str, length: int = 200) -> str:
    """
    Extract preview from story text.

    Args:
        text: Full story text
        length: Preview length in characters

    Returns:
        Preview text
    """
    if len(text) <= length:
        return text

    preview = text[:length]
    # Try to end at sentence boundary
    last_period = preview.rfind('.')
    if last_period > length * 0.7:  # If period is in last 30%
        preview = preview[:last_period + 1]
    else:
        preview = preview + "..."

    return preview


def check_for_names(text: str) -> List[str]:
    """
    Check for potential proper names in text.

    Returns list of capitalized words that might be names.
    (Simple heuristic - may have false positives)

    Args:
        text: Story text

    Returns:
        List of potential name matches
    """
    # Match capitalized words (excluding sentence starts)
    pattern = r'(?<=[.!?]\s)([A-Z][a-z]+)|(?<=\s)([A-Z][a-z]+)(?=\s)'
    matches = re.findall(pattern, text)

    # Flatten tuples and filter common words
    common_words = {
        'I', 'The', 'A', 'An', 'And', 'But', 'Or', 'So', 'When', 'After',
        'Before', 'While', 'My', 'His', 'Her', 'Their', 'This', 'That'
    }

    potential_names = []
    for match in matches:
        name = match[0] or match[1]
        if name and name not in common_words and len(name) > 2:
            potential_names.append(name)

    if potential_names:
        logger.warning(
            "potential_names_detected",
            names=potential_names[:5]  # Log first 5
        )

    return potential_names


def format_for_audio(text: str) -> str:
    """
    Format text for audio narration.

    Args:
        text: Story text

    Returns:
        Formatted text optimized for TTS
    """
    # Add pauses at paragraph breaks (for TTS)
    text = text.replace('\n\n', '\n\n[pause]\n\n')

    # Ensure proper spacing around punctuation
    text = re.sub(r'\s*([,.!?;:])\s*', r'\1 ', text)

    # Remove extra spaces
    text = re.sub(r' +', ' ', text)

    return text.strip()
