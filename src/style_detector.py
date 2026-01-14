"""
Style detection for Azure TTS express-as emotional styling.

Uses LLM to analyze story paragraphs and map to appropriate express-as styles
based on emotional tone, scene context, and narrative phase.
"""

from typing import Dict, List, Optional, Tuple

import structlog
from openai import OpenAI
from pydantic import BaseModel, Field

from src.config import settings

logger = structlog.get_logger()


# ============================================================================
# PYDANTIC MODELS FOR STRUCTURED PARSING
# ============================================================================


class StyleDetectionResponse(BaseModel):
    """Structured response for style detection."""

    style: str = Field(description="The selected emotional style name")
    reasoning: str = Field(
        description="Brief explanation for the style selection (10-15 words)",
        min_length=10,
        max_length=100,
    )


# ============================================================================
# VOICE STYLE MAPPINGS
# ============================================================================

# Available express-as styles per voice
VOICE_STYLES = {
    "en-US-AriaNeural": [
        "narration-professional",  # Default narrator tone
        "unfriendly",  # Cold, distant, revenge tone
        "angry",  # Rage, confrontation
        "chat",  # Casual, conversational
        "sad",  # Melancholy, regret
        "cheerful",  # Upbeat, happy
        "newscast-formal",  # Objective, factual
        "shouting",  # Yelling, intense
        "terrified",  # Fear, panic
        "excited",  # High energy, anticipation
        "friendly",  # Warm, approachable
        "hopeful",  # Optimistic
        "newscast-casual",  # Conversational news
        "empathetic",  # Understanding, caring
        "customerservice",  # Professional, helpful
        "whispering",  # Quiet, secretive
    ],
    "en-US-DavisNeural": [
        "angry",  # Male angry tone
        "sad",  # Male sad tone
    ],
    # Fallback voices have no express-as support
    "en-GB-SoniaNeural": [],
    "en-US-AvaMultilingualNeural": [],
    "en-US-AndrewMultilingualNeural": [],
}


# ============================================================================
# STYLE DETECTION FUNCTIONS
# ============================================================================


def get_available_styles(voice_id: str) -> List[str]:
    """
    Get supported express-as styles for a voice.

    Args:
        voice_id: Azure TTS voice ID

    Returns:
        List of supported style names
    """
    styles = VOICE_STYLES.get(voice_id, [])
    logger.debug(
        "retrieved_voice_styles",
        voice_id=voice_id,
        num_styles=len(styles),
    )
    return styles


def analyze_paragraph_emotion(
    paragraph: str,
    paragraph_index: int,
    available_styles: List[str],
    framework: Optional[Dict] = None,
) -> Tuple[str, str]:
    """
    Use LLM to detect emotional tone and select appropriate style.

    Args:
        paragraph: Paragraph text
        paragraph_index: Index in story (for context)
        available_styles: List of valid styles for voice
        framework: Optional framework dict for context

    Returns:
        Tuple of (style_name, reasoning)
    """
    if not available_styles:
        return None, "Voice does not support express-as styles"

    # Build style selection prompt
    styles_list = "\n".join(f"- {style}" for style in available_styles)

    trope_context = ""
    if framework:
        trope_name = framework.get("trope_name", "revenge story")
        trope_context = f"\n\nStory context: This is a {trope_name} story."

    prompt = f"""Analyze this story paragraph and select the most appropriate emotional style for text-to-speech narration.

Available styles:
{styles_list}

Paragraph {paragraph_index + 1}:
{paragraph}{trope_context}

Consider:
1. Emotional tone (calm, tense, angry, cold, conversational, etc.)
2. Scene phase (setup, tension building, climax, resolution)
3. Content type (narration, dialogue, action)
4. Revenge story conventions (cold satisfaction, calculated moves)

Select ONE style that best matches the emotional tone. For revenge stories:
- Setup/planning: chat, narration-professional
- Cold satisfaction: unfriendly
- Confrontation/action: angry, unfriendly
- Aftermath: chat, hopeful"""

    try:
        client = OpenAI(api_key=settings.openai_api_key)

        # Use structured parsing with Pydantic model
        completion = client.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert at analyzing emotional tone for text-to-speech narration. Select the most appropriate style from the available options.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format=StyleDetectionResponse,
            temperature=0.35,
            max_tokens=150,
        )

        # Extract parsed response
        parsed_response = completion.choices[0].message.parsed

        # DEBUG: Log the structured response
        logger.info(
            "style_detection_structured_response",
            paragraph_index=paragraph_index,
            style=parsed_response.style,
            reasoning=parsed_response.reasoning,
        )

        style = parsed_response.style
        reasoning = parsed_response.reasoning

        # Validate style is in available list
        if style not in available_styles:
            logger.warning(
                "llm_selected_invalid_style",
                selected=style,
                available=available_styles,
                falling_back=True,
            )
            style = available_styles[0]  # Fallback to first style

        logger.debug(
            "paragraph_style_detected",
            paragraph_index=paragraph_index,
            style=style,
            reasoning=reasoning,
        )

        return style, reasoning

    except Exception as e:
        logger.error(
            "style_detection_failed",
            error=str(e),
            paragraph_index=paragraph_index,
            error_type=type(e).__name__,
        )
        return available_styles[0], f"Parse error, using default"


def detect_story_styles(
    story_text: str,
    voice_id: str,
    framework: Optional[Dict] = None,
) -> Optional[Dict]:
    """
    Detect express-as styles for all story sections.

    Args:
        story_text: Full story text
        voice_id: Azure TTS voice ID
        framework: Optional framework dict for context

    Returns:
        Style map with per-paragraph assignments:
        {
            "voice_id": "en-US-AriaNeural",
            "global_style": "narration-professional",
            "sections": [
                {
                    "paragraph_index": 0,
                    "style": "chat",
                    "reasoning": "Setup, conversational tone"
                },
                ...
            ]
        }
        Returns None if voice doesn't support express-as
    """
    logger.info(
        "style_detection_started",
        voice_id=voice_id,
        text_length=len(story_text),
        has_framework=framework is not None,
    )

    # Get available styles for voice
    available_styles = get_available_styles(voice_id)

    if not available_styles:
        logger.info(
            "voice_does_not_support_express_as",
            voice_id=voice_id,
        )
        return None

    # Split into paragraphs
    paragraphs = [p.strip() for p in story_text.split("\n\n") if p.strip()]

    if not paragraphs:
        logger.warning("no_paragraphs_found", text_length=len(story_text))
        return None

    # Analyze each paragraph
    sections = []

    for idx, paragraph in enumerate(paragraphs):
        style, reasoning = analyze_paragraph_emotion(
            paragraph,
            idx,
            available_styles,
            framework,
        )

        sections.append(
            {
                "paragraph_index": idx,
                "style": style,
                "reasoning": reasoning,
            }
        )

    # Select global style (most common or default)
    style_counts = {}
    for section in sections:
        style = section["style"]
        style_counts[style] = style_counts.get(style, 0) + 1

    # Default to narration-professional if available, else most common
    if "narration-professional" in available_styles:
        global_style = "narration-professional"
    else:
        global_style = max(style_counts, key=style_counts.get)

    style_map = {
        "voice_id": voice_id,
        "global_style": global_style,
        "sections": sections,
    }

    logger.info(
        "style_detection_complete",
        voice_id=voice_id,
        num_paragraphs=len(paragraphs),
        global_style=global_style,
        unique_styles=len(style_counts),
    )

    return style_map


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================


def get_style_for_paragraph(
    style_map: Optional[Dict],
    paragraph_index: int,
) -> Optional[str]:
    """
    Get express-as style for specific paragraph.

    Args:
        style_map: Style map from detect_story_styles()
        paragraph_index: Paragraph index

    Returns:
        Style name or None if not found
    """
    if not style_map or "sections" not in style_map:
        return None

    for section in style_map["sections"]:
        if section["paragraph_index"] == paragraph_index:
            return section["style"]

    # Fallback to global style
    return style_map.get("global_style")
