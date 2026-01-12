"""Prompt management: CRUD operations for writing prompts."""

from datetime import datetime
from typing import Dict, List, Optional

import structlog

from src.utils import (
    check_duplicate_prompt,
    generate_prompt_id,
    load_prompts,
    save_prompts,
)

logger = structlog.get_logger()


def add_prompt(
    text: str,
    source: str,
    category: str,
    trope: str,
    url: Optional[str] = None,
) -> str:
    """
    Add a new prompt to the database.

    Args:
        text: Prompt text
        source: Source (e.g., "r/ProRevenge")
        category: Category (e.g., "revenge", "underdog")
        trope: Christopher Booker archetype
        url: Optional source URL

    Returns:
        Prompt ID

    Raises:
        ValueError: If duplicate prompt detected
    """
    # Load existing prompts
    data = load_prompts()
    prompts = data.get("prompts", [])

    # Check for duplicates
    if check_duplicate_prompt(text, prompts):
        raise ValueError("Duplicate prompt detected")

    # Generate new ID
    prompt_id = generate_prompt_id(prompts)

    # Create prompt object
    prompt = {
        "id": prompt_id,
        "text": text,
        "source": source,
        "url": url or "",
        "category": category,
        "trope": trope,
        "added_date": datetime.now().strftime("%Y-%m-%d"),
        "used": False,
        "story_ids": [],
    }

    # Add to list
    prompts.append(prompt)
    data["prompts"] = prompts

    # Save
    save_prompts(data)

    logger.info(
        "prompt_added",
        prompt_id=prompt_id,
        source=source,
        category=category,
        trope=trope,
    )

    return prompt_id


def list_prompts(unused_only: bool = False) -> List[Dict]:
    """
    List all prompts or only unused ones.

    Args:
        unused_only: If True, return only unused prompts

    Returns:
        List of prompt dicts
    """
    data = load_prompts()
    prompts = data.get("prompts", [])

    if unused_only:
        prompts = [p for p in prompts if not p.get("used", False)]

    logger.debug("prompts_listed", count=len(prompts), unused_only=unused_only)
    return prompts


def get_prompt(prompt_id: str) -> Optional[Dict]:
    """
    Get a specific prompt by ID.

    Args:
        prompt_id: Prompt ID (e.g., "p001")

    Returns:
        Prompt dict or None if not found
    """
    data = load_prompts()
    prompts = data.get("prompts", [])

    for prompt in prompts:
        if prompt.get("id") == prompt_id:
            logger.debug("prompt_found", prompt_id=prompt_id)
            return prompt

    logger.warning("prompt_not_found", prompt_id=prompt_id)
    return None


def mark_prompt_used(prompt_id: str, story_id: str) -> None:
    """
    Mark a prompt as used and link it to a story.

    Args:
        prompt_id: Prompt ID
        story_id: Story ID that was generated from this prompt
    """
    data = load_prompts()
    prompts = data.get("prompts", [])

    for prompt in prompts:
        if prompt.get("id") == prompt_id:
            prompt["used"] = True
            if story_id not in prompt.get("story_ids", []):
                prompt.setdefault("story_ids", []).append(story_id)

            save_prompts(data)
            logger.info(
                "prompt_marked_used", prompt_id=prompt_id, story_id=story_id
            )
            return

    logger.warning("prompt_not_found_for_marking", prompt_id=prompt_id)


def update_prompt(
    prompt_id: str,
    text: Optional[str] = None,
    source: Optional[str] = None,
    category: Optional[str] = None,
    trope: Optional[str] = None,
    url: Optional[str] = None,
) -> bool:
    """
    Update an existing prompt.

    Args:
        prompt_id: Prompt ID to update
        text: New text (optional)
        source: New source (optional)
        category: New category (optional)
        trope: New trope (optional)
        url: New URL (optional)

    Returns:
        True if updated, False if not found
    """
    data = load_prompts()
    prompts = data.get("prompts", [])

    for prompt in prompts:
        if prompt.get("id") == prompt_id:
            if text is not None:
                prompt["text"] = text
            if source is not None:
                prompt["source"] = source
            if category is not None:
                prompt["category"] = category
            if trope is not None:
                prompt["trope"] = trope
            if url is not None:
                prompt["url"] = url

            save_prompts(data)
            logger.info("prompt_updated", prompt_id=prompt_id)
            return True

    logger.warning("prompt_not_found_for_update", prompt_id=prompt_id)
    return False


def delete_prompt(prompt_id: str) -> bool:
    """
    Delete a prompt.

    Args:
        prompt_id: Prompt ID to delete

    Returns:
        True if deleted, False if not found
    """
    data = load_prompts()
    prompts = data.get("prompts", [])

    for i, prompt in enumerate(prompts):
        if prompt.get("id") == prompt_id:
            # Check if used
            if prompt.get("used"):
                logger.warning(
                    "attempting_to_delete_used_prompt", prompt_id=prompt_id
                )
                raise ValueError(
                    f"Prompt {prompt_id} is used and cannot be deleted"
                )

            del prompts[i]
            data["prompts"] = prompts
            save_prompts(data)
            logger.info("prompt_deleted", prompt_id=prompt_id)
            return True

    logger.warning("prompt_not_found_for_delete", prompt_id=prompt_id)
    return False


def get_random_unused_prompt() -> Optional[Dict]:
    """
    Get a random unused prompt.

    Returns:
        Random unused prompt dict or None if none available
    """
    import random

    unused = list_prompts(unused_only=True)
    if not unused:
        logger.warning("no_unused_prompts_available")
        return None

    prompt = random.choice(unused)
    logger.debug("random_prompt_selected", prompt_id=prompt.get("id"))
    return prompt
