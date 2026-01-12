"""
Quality scoring for story generation with anti-degradation mechanisms.

Scores stories across multiple dimensions to prevent quality degradation during
retry loops, with special focus on tone preservation and narrative punch.
"""

from typing import Dict, Optional, Tuple, TypedDict
import structlog

logger = structlog.get_logger()


class QualityMetrics(TypedDict):
    """Quality metrics for a story version."""
    compliance_score: float        # Validation checks (0.0-1.0)
    tone_preservation_score: float # Maintains edge (0.0-1.0)
    narrative_punch_score: float   # Satisfying payoff (0.0-1.0)
    overall_quality: float         # Weighted average


# ============================================================================
# TONE PRESERVATION MARKERS
# ============================================================================

# Positive markers - indicate cold/calculated/confident tone
POSITIVE_TONE_MARKERS = [
    # Calculated approach
    "cold", "calculated", "precise", "documented", "methodical",
    "systematic", "systematically", "strategic", "planned",

    # Calm confidence
    "calm", "calmly", "composed", "steady", "steadily",

    # Precision and competence
    "exact", "exactly", "precisely", "meticulous", "careful",
    "evidence", "proof", "receipts", "records", "logs",

    # Controlled action
    "waited", "prepared", "organized", "gathered", "collected",
    "built", "constructed", "assembled",
]

# Negative markers - indicate softening/guilt/apologetic tone (HEAVILY PENALIZED)
NEGATIVE_TONE_MARKERS = [
    # Direct guilt/regret
    "maybe i went too far", "i felt bad", "i felt guilty", "i felt terrible",
    "i regret", "i regretted", "looking back", "in retrospect",

    # Self-doubt
    "perhaps i shouldn't have", "i wonder if", "was it worth it",
    "did i overreact", "maybe i overreacted",

    # Moral disclaimers
    "i don't condone", "i'm not proud", "i shouldn't have",
    "it wasn't right", "two wrongs", "i became",

    # Apologies
    "i'm sorry", "i apologize", "i apologized", "my apologies",

    # Softening revenge
    "i went easy", "i showed mercy", "i forgave", "i let it go",
    "i decided against", "i backed down",

    # Unnecessary moralizing
    "both sides", "everyone was wrong", "i learned", "it taught me",
    "the real lesson", "what really matters",
]


# ============================================================================
# NARRATIVE PUNCH MARKERS
# ============================================================================

# Strong action/consequence markers
PUNCH_ACTION_MARKERS = [
    # Consequences for antagonist
    "fired", "terminated", "dismissed", "resigned", "quit",
    "exposed", "revealed", "discovered", "caught", "found out",
    "confronted", "called out", "reported", "escalated",

    # Legal/official consequences
    "sued", "lawsuit", "legal", "lawyer", "attorney",
    "court", "hr", "complaint", "investigation",

    # Reputation/social consequences
    "reputation", "humiliated", "embarrassed", "shamed",
    "everyone knew", "word spread", "news traveled",

    # Power shift
    "promoted", "promotion", "took over", "replaced",
    "inherited", "owned", "bought", "acquired",
]

# Emotional impact markers (for endings)
PUNCH_EMOTIONAL_MARKERS = [
    # Realization moments
    "realized", "understood", "learned", "found out",
    "discovered", "saw", "watched", "witnessed",

    # Facial expressions / reactions
    "face when", "look on", "expression", "priceless",
    "couldn't believe", "jaw dropped", "speechless",
    "shock", "stunned", "pale", "white",

    # Irony/reversal phrases
    "didn't know", "had no idea", "turns out", "what they didn't",
    "little did", "if only", "too late",

    # Consequence descriptors
    "consequence", "consequences", "karma", "backfired",
    "cost", "price", "learned the hard way",
]


# ============================================================================
# QUALITY SCORING FUNCTIONS
# ============================================================================

def calculate_tone_preservation(story_text: str) -> float:
    """
    Score story for maintaining cold/calculated revenge tone.

    Checks for:
    - Positive markers: cold, calculated, precise, documented (increases score)
    - Negative markers: guilt, regret, apology, softening (heavily penalizes)

    Args:
        story_text: The story text to analyze

    Returns:
        Score from 0.0 to 1.0 (higher = better tone preservation)
    """
    text_lower = story_text.lower()

    # Count positive markers
    positive_count = sum(1 for marker in POSITIVE_TONE_MARKERS if marker in text_lower)

    # Count negative markers (these are critical failures)
    negative_count = sum(1 for marker in NEGATIVE_TONE_MARKERS if marker in text_lower)

    # Score calculation
    # - Each positive marker adds 0.1 (cap at 1.0)
    # - Each negative marker subtracts 0.3 (heavy penalty)
    score = min(1.0, positive_count * 0.1)
    score -= negative_count * 0.3

    # Ensure score stays in valid range
    score = max(0.0, score)

    logger.debug(
        "tone_preservation_scored",
        positive_markers=positive_count,
        negative_markers=negative_count,
        score=score,
    )

    return score


def calculate_narrative_punch(story_text: str) -> float:
    """
    Score story for satisfying payoff and ending impact.

    Checks for:
    - Action markers: fired, exposed, sued, etc. (throughout story)
    - Emotional markers: face when, turns out, etc. (especially in ending)
    - Strong ending: last 100 words should have impact markers

    Args:
        story_text: The story text to analyze

    Returns:
        Score from 0.0 to 1.0 (higher = better narrative punch)
    """
    text_lower = story_text.lower()
    words = story_text.split()

    # Count action markers throughout story
    action_count = sum(1 for marker in PUNCH_ACTION_MARKERS if marker in text_lower)

    # Count emotional markers throughout story
    emotional_count = sum(1 for marker in PUNCH_EMOTIONAL_MARKERS if marker in text_lower)

    # Check ending specifically (last 100 words)
    ending_words = words[-100:] if len(words) >= 100 else words
    ending_text = " ".join(ending_words).lower()

    ending_action_count = sum(1 for marker in PUNCH_ACTION_MARKERS if marker in ending_text)
    ending_emotional_count = sum(1 for marker in PUNCH_EMOTIONAL_MARKERS if marker in ending_text)

    # Score calculation
    # - Action markers: +0.05 each (throughout story)
    # - Emotional markers: +0.05 each (throughout story)
    # - Ending action markers: +0.15 each (bonus for strong ending)
    # - Ending emotional markers: +0.15 each (bonus for emotional landing)
    score = 0.0
    score += min(0.3, action_count * 0.05)  # Cap story-wide actions at 0.3
    score += min(0.3, emotional_count * 0.05)  # Cap story-wide emotions at 0.3
    score += min(0.3, ending_action_count * 0.15)  # Cap ending actions at 0.3
    score += min(0.3, ending_emotional_count * 0.15)  # Cap ending emotions at 0.3

    # Total possible: 1.2, but we'll cap at 1.0
    score = min(1.0, score)

    logger.debug(
        "narrative_punch_scored",
        action_markers=action_count,
        emotional_markers=emotional_count,
        ending_actions=ending_action_count,
        ending_emotions=ending_emotional_count,
        score=score,
    )

    return score


def calculate_quality_metrics(
    story_text: str,
    compliance_data: Dict,
) -> QualityMetrics:
    """
    Calculate comprehensive quality metrics for a story.

    Combines:
    - Compliance score (from validation)
    - Tone preservation score (calculated)
    - Narrative punch score (calculated)
    - Overall quality (weighted average)

    Args:
        story_text: The story text to analyze
        compliance_data: Validation results dict with compliance_score

    Returns:
        QualityMetrics dict with all scores
    """
    # Get compliance score from validation
    compliance_score = compliance_data.get("compliance_score", 0.0)

    # Calculate tone and punch scores
    tone_score = calculate_tone_preservation(story_text)
    punch_score = calculate_narrative_punch(story_text)

    # Calculate overall quality (weighted average)
    # Weights: compliance 40%, tone 30%, punch 30%
    overall = (compliance_score * 0.4) + (tone_score * 0.3) + (punch_score * 0.3)

    metrics: QualityMetrics = {
        "compliance_score": compliance_score,
        "tone_preservation_score": tone_score,
        "narrative_punch_score": punch_score,
        "overall_quality": overall,
    }

    logger.info(
        "quality_metrics_calculated",
        compliance=f"{compliance_score:.2f}",
        tone=f"{tone_score:.2f}",
        punch=f"{punch_score:.2f}",
        overall=f"{overall:.2f}",
    )

    return metrics


def should_accept_retry(
    new_metrics: QualityMetrics,
    old_metrics: Optional[QualityMetrics],
    compliance_improved: bool,
) -> Tuple[bool, str]:
    """
    Decide if a retry is acceptable or if quality degraded.

    This is the core anti-degradation gate. A retry is rejected if:
    1. Compliance did not improve when it needed to
    2. Tone dropped by more than 0.1 (softening detected)
    3. Punch dropped by more than 0.1 (ending weakened)
    4. Overall quality dropped by more than 0.05 (general degradation)

    Args:
        new_metrics: Quality metrics for the new story version
        old_metrics: Quality metrics for the previous version (None for first)
        compliance_improved: True if compliance score increased

    Returns:
        Tuple of (accept: bool, reason: str)
    """
    # First attempt always accepted
    if old_metrics is None:
        return True, "First attempt"

    # Check 1: Compliance must improve if it was failing
    if not new_metrics["compliance_score"] >= 0.8 and not compliance_improved:
        return False, "Compliance did not improve when needed"

    # Check 2: Tone must not degrade significantly
    tone_delta = new_metrics["tone_preservation_score"] - old_metrics["tone_preservation_score"]
    if tone_delta < -0.1:
        return False, f"Tone softened (was {old_metrics['tone_preservation_score']:.2f}, now {new_metrics['tone_preservation_score']:.2f})"

    # Check 3: Narrative punch must not degrade significantly
    punch_delta = new_metrics["narrative_punch_score"] - old_metrics["narrative_punch_score"]
    if punch_delta < -0.1:
        return False, f"Ending weakened (was {old_metrics['narrative_punch_score']:.2f}, now {new_metrics['narrative_punch_score']:.2f})"

    # Check 4: Overall quality must not degrade
    overall_delta = new_metrics["overall_quality"] - old_metrics["overall_quality"]
    if overall_delta < -0.05:
        return False, f"Overall quality degraded (was {old_metrics['overall_quality']:.2f}, now {new_metrics['overall_quality']:.2f})"

    # All checks passed
    logger.info(
        "retry_accepted",
        tone_delta=f"{tone_delta:+.2f}",
        punch_delta=f"{punch_delta:+.2f}",
        overall_delta=f"{overall_delta:+.2f}",
    )

    return True, "Quality maintained or improved"


def get_quality_delta_summary(
    new_metrics: QualityMetrics,
    old_metrics: Optional[QualityMetrics],
) -> Dict[str, float]:
    """
    Get a summary of quality changes between versions.

    Args:
        new_metrics: New version quality metrics
        old_metrics: Previous version quality metrics (None for first)

    Returns:
        Dict with delta values for each metric
    """
    if old_metrics is None:
        return {
            "compliance_delta": 0.0,
            "tone_delta": 0.0,
            "punch_delta": 0.0,
            "overall_delta": 0.0,
        }

    return {
        "compliance_delta": new_metrics["compliance_score"] - old_metrics["compliance_score"],
        "tone_delta": new_metrics["tone_preservation_score"] - old_metrics["tone_preservation_score"],
        "punch_delta": new_metrics["narrative_punch_score"] - old_metrics["narrative_punch_score"],
        "overall_delta": new_metrics["overall_quality"] - old_metrics["overall_quality"],
    }
