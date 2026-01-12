"""Voice selection logic based on story analysis."""

from pathlib import Path
from typing import Dict, Tuple

import structlog
import yaml

logger = structlog.get_logger()

# Load voice profiles
VOICE_PROFILES_PATH = Path("config/voice_profiles.yaml")


def load_voice_profiles() -> Dict:
    """Load voice profiles from YAML."""
    if not VOICE_PROFILES_PATH.exists():
        logger.error("voice_profiles_not_found", path=str(VOICE_PROFILES_PATH))
        raise FileNotFoundError(f"Voice profiles not found at {VOICE_PROFILES_PATH}")

    with VOICE_PROFILES_PATH.open("r") as f:
        data = yaml.safe_load(f)

    return data


def analyze_story_demographics(story_text: str) -> Dict[str, Tuple[str, float]]:
    """
    Analyze story to detect demographic cues.

    Returns:
        Dict with detected attributes and confidence scores
    """
    text_lower = story_text.lower()

    # Gender detection (pronoun counting)
    male_pronouns = (
        text_lower.count(" he ") +
        text_lower.count(" him ") +
        text_lower.count(" his ")
    )
    female_pronouns = (
        text_lower.count(" she ") +
        text_lower.count(" her ") +
        text_lower.count(" hers ")
    )

    # Determine gender
    total_pronouns = male_pronouns + female_pronouns
    if total_pronouns == 0:
        gender = "neutral"
        gender_confidence = 0.3
    elif male_pronouns > female_pronouns * 1.5:
        gender = "male"
        gender_confidence = min(0.9, male_pronouns / max(total_pronouns, 1))
    elif female_pronouns > male_pronouns * 1.5:
        gender = "female"
        gender_confidence = min(0.9, female_pronouns / max(total_pronouns, 1))
    else:
        gender = "neutral"
        gender_confidence = 0.5

    # Accent detection (location keywords)
    british_keywords = [
        "london", "britain", "england", "uk", "british",
        "manchester", "liverpool", "edinburgh", "wales"
    ]
    is_british = any(keyword in text_lower for keyword in british_keywords)
    accent = "british" if is_british else "american"
    accent_confidence = 0.8 if is_british else 0.5

    analysis = {
        "gender": (gender, gender_confidence),
        "accent": (accent, accent_confidence),
    }

    logger.debug(
        "story_demographics_analyzed",
        gender=gender,
        gender_confidence=gender_confidence,
        accent=accent,
        accent_confidence=accent_confidence,
    )

    return analysis


def select_voice_profile(story_text: str, manual_override: str = None) -> Tuple[str, str]:
    """
    Select appropriate voice profile for story.

    Args:
        story_text: Full story text
        manual_override: Optional manual voice profile key

    Returns:
        Tuple of (voice_profile_key, voice_id)
    """
    profiles = load_voice_profiles()
    voices = profiles.get("voices", {})
    default_voice = profiles.get("default_voice", "american_female_young")

    # Manual override
    if manual_override:
        if manual_override in voices:
            voice_id = voices[manual_override]["voice_id"]
            logger.info("voice_manually_selected", profile=manual_override, voice_id=voice_id)
            return manual_override, voice_id
        else:
            logger.warning("invalid_voice_override", requested=manual_override)

    # Analyze story
    analysis = analyze_story_demographics(story_text)
    gender, gender_conf = analysis["gender"]
    accent, accent_conf = analysis["accent"]

    # Match to voice profile
    selected_profile = None

    # Priority 1: Strong gender + accent match
    if gender_conf > 0.7 and accent_conf > 0.6:
        target_key = f"{accent}_{gender}_young"
        if target_key in voices:
            selected_profile = target_key

    # Priority 2: Gender match only
    if not selected_profile and gender_conf > 0.7:
        if gender == "male":
            selected_profile = "american_male_young"
        elif gender == "female":
            selected_profile = "american_female_young"

    # Priority 3: Accent match only
    if not selected_profile and accent == "british":
        selected_profile = "british_female_young"

    # Fallback: Default
    if not selected_profile:
        selected_profile = default_voice

    voice_id = voices[selected_profile]["voice_id"]

    logger.info(
        "voice_profile_selected",
        profile=selected_profile,
        voice_id=voice_id,
        gender=gender,
        gender_conf=gender_conf,
        accent=accent,
        accent_conf=accent_conf,
    )

    return selected_profile, voice_id


def get_voice_suggestions(story_text: str, top_n: int = 3) -> list:
    """
    Get top N voice suggestions with reasoning.

    Args:
        story_text: Story text
        top_n: Number of suggestions to return

    Returns:
        List of dicts with profile, voice_id, score, reasoning
    """
    profiles = load_voice_profiles()
    voices = profiles.get("voices", {})
    analysis = analyze_story_demographics(story_text)

    gender, gender_conf = analysis["gender"]
    accent, accent_conf = analysis["accent"]

    suggestions = []

    for profile_key, profile_data in voices.items():
        score = 0.5  # Base score
        reasoning = []

        # Gender match
        if profile_data["gender"] == gender:
            score += gender_conf * 0.4
            reasoning.append(f"Gender match ({gender})")
        elif gender == "neutral":
            score += 0.2
            reasoning.append("Neutral gender works")

        # Accent match
        if profile_data["accent"] == accent:
            score += accent_conf * 0.3
            reasoning.append(f"Accent match ({accent})")

        # General appeal
        if "general" in profile_data.get("use_cases", []):
            score += 0.1
            reasoning.append("Versatile voice")

        suggestions.append({
            "profile": profile_key,
            "voice_id": profile_data["voice_id"],
            "description": profile_data["description"],
            "score": round(score, 2),
            "reasoning": ", ".join(reasoning) if reasoning else "Default option",
        })

    # Sort by score
    suggestions.sort(key=lambda x: x["score"], reverse=True)

    return suggestions[:top_n]
