"""Utility functions for JSON I/O and de-duplication."""

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any, Dict, List

import structlog

logger = structlog.get_logger()

# Data file paths
PROMPTS_FILE = Path("data/prompts.json")
STORIES_FILE = Path("data/stories.json")


def load_json(file_path: Path) -> Dict[str, Any]:
    """
    Load JSON data from file.

    Args:
        file_path: Path to JSON file

    Returns:
        Parsed JSON data, or empty dict if file doesn't exist
    """
    if not file_path.exists():
        logger.warning("file_not_found", file_path=str(file_path))
        return {}

    try:
        with file_path.open("r") as f:
            data = json.load(f)
        logger.debug("file_loaded", file_path=str(file_path))
        return data
    except json.JSONDecodeError as e:
        logger.error("json_decode_error", file_path=str(file_path), error=str(e))
        return {}


def save_json(file_path: Path, data: Dict[str, Any]) -> None:
    """
    Save data to JSON file.

    Args:
        file_path: Path to JSON file
        data: Data to save
    """
    # Ensure parent directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with file_path.open("w") as f:
            json.dump(data, f, indent=2)
        logger.debug("file_saved", file_path=str(file_path))
    except Exception as e:
        logger.error("file_save_error", file_path=str(file_path), error=str(e))
        raise


def load_prompts() -> Dict[str, Any]:
    """Load prompts from data/prompts.json."""
    return load_json(PROMPTS_FILE)


def save_prompts(prompts_data: Dict[str, Any]) -> None:
    """Save prompts to data/prompts.json."""
    save_json(PROMPTS_FILE, prompts_data)


def load_stories() -> Dict[str, Any]:
    """Load stories from data/stories.json."""
    return load_json(STORIES_FILE)


def save_stories(stories_data: Dict[str, Any]) -> None:
    """Save stories to data/stories.json."""
    save_json(STORIES_FILE, stories_data)


def generate_prompt_id(prompts: List[Dict[str, Any]]) -> str:
    """
    Generate next sequential prompt ID.

    Args:
        prompts: List of existing prompts

    Returns:
        New prompt ID (e.g., "p011")
    """
    if not prompts:
        return "p001"

    # Extract numeric IDs
    ids = []
    for prompt in prompts:
        pid = prompt.get("id", "p000")
        try:
            num = int(pid[1:])  # Remove 'p' prefix
            ids.append(num)
        except ValueError:
            continue

    next_num = max(ids) + 1 if ids else 1
    return f"p{next_num:03d}"


def generate_story_id(stories: List[Dict[str, Any]]) -> str:
    """
    Generate next sequential story ID.

    Args:
        stories: List of existing stories

    Returns:
        New story ID (e.g., "s011")
    """
    if not stories:
        return "s001"

    # Extract numeric IDs
    ids = []
    for story in stories:
        sid = story.get("id", "s000")
        try:
            num = int(sid[1:])  # Remove 's' prefix
            ids.append(num)
        except ValueError:
            continue

    next_num = max(ids) + 1 if ids else 1
    return f"s{next_num:03d}"


def hash_text(text: str) -> str:
    """
    Generate SHA-256 hash of text.

    Args:
        text: Text to hash

    Returns:
        Hex digest of hash
    """
    # Normalize: lowercase, strip whitespace
    normalized = text.lower().strip()
    return hashlib.sha256(normalized.encode()).hexdigest()


def check_duplicate_prompt(text: str, prompts: List[Dict[str, Any]]) -> bool:
    """
    Check if prompt text is duplicate.

    Args:
        text: Prompt text to check
        prompts: List of existing prompts

    Returns:
        True if duplicate exists, False otherwise
    """
    text_hash = hash_text(text)

    for prompt in prompts:
        existing_hash = hash_text(prompt.get("text", ""))
        if text_hash == existing_hash:
            logger.info("duplicate_prompt_detected", prompt_id=prompt.get("id"))
            return True

    return False


def format_prompt_display(prompt: Dict[str, Any]) -> str:
    """
    Format prompt for display in CLI.

    Args:
        prompt: Prompt dict

    Returns:
        Formatted string
    """
    lines = [
        f"ID: {prompt.get('id')}",
        f"Text: {prompt.get('text')}",
        f"Source: {prompt.get('source')}",
        f"Category: {prompt.get('category')}",
        f"Trope: {prompt.get('trope')}",
        f"Added: {prompt.get('added_date')}",
        f"Used: {'✅' if prompt.get('used') else '❌'}",
    ]

    if prompt.get("story_ids"):
        lines.append(f"Stories: {', '.join(prompt.get('story_ids'))}")

    return "\n".join(lines)


def format_story_display(story: Dict[str, Any]) -> str:
    """
    Format story for display in CLI.

    Args:
        story: Story dict

    Returns:
        Formatted string
    """
    lines = [
        f"ID: {story.get('id')}",
        f"Title: {story.get('title')}",
        f"Prompt ID: {story.get('prompt_id')}",
        f"Word Count: {story.get('word_count')}",
        f"Perspective: {story.get('perspective')}",
        f"Category: {story.get('category')}",
        f"Generated: {story.get('generated_date')}",
        f"Voice: {story.get('voice_profile')}",
    ]

    if story.get("audio_file"):
        lines.append(f"Audio: {story.get('audio_file')} ({story.get('audio_duration_sec')}s)")
    else:
        lines.append("Audio: Not generated")

    # Preview
    text = story.get("text", "")
    preview = text[:200] + "..." if len(text) > 200 else text
    lines.append(f"\nPreview:\n{preview}")

    return "\n".join(lines)
