"""
AI prompt generation for story creation.

Generates realistic, Reddit-style revenge story prompts using OpenAI.
"""

from typing import Dict, Optional
import random
import structlog
from langchain_openai import ChatOpenAI

from src.config import settings
from src.framework_selector import FrameworkSelector

logger = structlog.get_logger()


def generate_ai_prompt(
    trope_pack: Optional[str] = None,
    category: Optional[str] = None,
) -> Dict:
    """
    Generate a realistic prompt using AI.

    Creates a 2-3 sentence, first-person revenge story prompt that hints
    at satisfying payback without revealing it. Uses specified or random
    trope pack to guide generation.

    Args:
        trope_pack: Specific trope pack to use (optional, random if None)
        category: Category to use (optional, random if None)

    Returns:
        Prompt dict with:
            - text: Generated prompt text
            - category: Story category
            - source: "ai_generated"
            - framework: Auto-suggested framework dict

    Example:
        >>> prompt_data = generate_ai_prompt(trope_pack="Receipt Drop")
        >>> print(prompt_data["text"])
        "My manager took credit for my project. I've been documenting everything..."
    """
    logger.info(
        "generating_ai_prompt",
        trope_pack=trope_pack,
        category=category,
    )

    selector = FrameworkSelector()

    # Select trope pack if not specified
    if not trope_pack:
        all_trope_packs = selector.get_all_trope_packs()
        trope_pack = random.choice(all_trope_packs)
        logger.debug("random_trope_pack_selected", trope_pack=trope_pack)

    # Get trope details
    try:
        trope_data = selector.trope_packs[trope_pack]
    except KeyError:
        logger.warning(
            "trope_pack_not_found",
            trope_pack=trope_pack,
            fallback="Dignified Karma",
        )
        trope_pack = "Dignified Karma"
        trope_data = selector.trope_packs[trope_pack]

    # Select category if not specified
    if not category:
        category = "revenge"

    # Build generation prompt
    system_prompt = f"""You are a Reddit story prompt generator for r/ProRevenge and r/NuclearRevenge.

Generate a realistic, first-person prompt for a revenge story that:
1. Describes a specific situation (not generic)
2. Involves relatable workplace/life scenarios
3. Hints at a satisfying revenge without revealing it
4. Is 2-3 sentences long
5. Feels authentic (like a real person writing)
6. Has a satisfying "setup → leverage → hint at payoff" structure

Trope Pack: {trope_pack}
Category: {category}
Example wounds: {", ".join(trope_data["wounds"][:3])}
Required beats: {", ".join(trope_data["required_beats"])}

Examples of GOOD prompts:
- "My manager took credit for my project presentation. I've been documenting everything for months. Today is her performance review."
- "My landlord illegally kept my deposit. He doesn't know my dad is a lawyer. Small claims court is next week."
- "A car salesman treated me like trash because of my clothes. I just sold my startup. I'm about to buy three cars."
- "My coworker kept stealing my ideas in meetings. I started feeding her bad information. Her big presentation is tomorrow."
- "My ex posted lies about me online to ruin my reputation. I'm a software engineer. Their passwords were... not secure."

Examples of BAD prompts (do NOT emulate):
- "Someone wronged me and I got revenge." (too generic)
- "I want to get back at my boss for being mean." (no setup or leverage)
- "Here's a long story about my entire life leading up to..." (too long)

Generate ONE prompt now (text only, no preamble, no quotes, no explanation):"""

    try:
        llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0.93,  # High creativity for variety
            max_tokens=150,
        )

        response = llm.invoke(system_prompt)
        prompt_text = response.content.strip()

        # Clean up response
        prompt_text = prompt_text.strip("\"'")  # Remove quotes if present
        prompt_text = prompt_text.strip()

        logger.info(
            "ai_prompt_generated",
            trope_pack=trope_pack,
            text_length=len(prompt_text),
        )

    except Exception as e:
        logger.error(
            "ai_prompt_generation_failed",
            error=str(e),
            trope_pack=trope_pack,
        )
        raise

    # Auto-suggest framework based on generated prompt
    suggestion = selector.suggest_framework_components(prompt_text, category)
    framework = suggestion["recommended_framework"]

    logger.info(
        "framework_auto_suggested",
        archetype=framework["archetype"],
        plot=framework["plot"],
        trope_pack=framework["trope_pack"],
    )

    return {
        "text": prompt_text,
        "category": category,
        "source": "ai_generated",
        "framework": framework,
        "trope_pack": trope_pack,  # Store selected trope pack
    }


def generate_batch_prompts(
    count: int = 5,
    trope_packs: Optional[list] = None,
    categories: Optional[list] = None,
) -> list[Dict]:
    """
    Generate multiple AI prompts in batch.

    Useful for bulk generation or testing.

    Args:
        count: Number of prompts to generate
        trope_packs: List of trope packs to use (random if None)
        categories: List of categories to use (random if None)

    Returns:
        List of prompt dicts

    Example:
        >>> prompts = generate_batch_prompts(count=3)
        >>> for prompt in prompts:
        >>>     print(prompt["text"])
    """
    logger.info("generating_batch_prompts", count=count)

    prompts = []
    for i in range(count):
        trope_pack = None
        category = None

        if trope_packs:
            trope_pack = random.choice(trope_packs)
        if categories:
            category = random.choice(categories)

        try:
            prompt_data = generate_ai_prompt(
                trope_pack=trope_pack,
                category=category,
            )
            prompts.append(prompt_data)
            logger.debug(f"batch_prompt_{i+1}_generated")

        except Exception as e:
            logger.error(
                f"batch_prompt_{i+1}_failed",
                error=str(e),
            )
            continue

    logger.info(
        "batch_generation_complete",
        requested=count,
        succeeded=len(prompts),
    )

    return prompts
