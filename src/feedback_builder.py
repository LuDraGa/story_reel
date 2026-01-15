"""
Feedback builder for story regeneration with anti-softening enforcement.

Converts validation issues into actionable instructions for the LLM,
with explicit anti-softening and tone preservation requirements.
"""

from typing import Dict, Optional

import structlog

logger = structlog.get_logger()


# ============================================================================
# ANTI-SOFTENING INSTRUCTION BLOCK
# ============================================================================

ANTI_SOFTENING_BLOCK = """
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️ TONE REQUIREMENTS - STRICTLY ENFORCE ⚠️
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This is a REVENGE story. The tone must be:
✓ COLD and CALCULATED (not emotional)
✓ CONFIDENT and PRECISE (not doubtful)
✓ SATISFYING payback (not apologetic)

FORBIDDEN ELEMENTS (do NOT include):
❌ Moral disclaimers ("I don't condone this...")
❌ Self-doubt ("maybe I went too far...")
❌ Guilt or regret ("I felt bad afterwards...")
❌ Apologies to antagonist
❌ "Both sides" moralizing
❌ Softening the revenge ("I went easy on them...")

REQUIRED ELEMENTS:
✓ Protagonist stays calm and methodical
✓ Revenge is precisely executed
✓ Antagonist's downfall is their own doing
✓ Protagonist walks away stronger/cleaner
✓ No guilt, no second-guessing

The satisfaction comes from JUSTICE and COMPETENCE,
not from cruelty. But do NOT dilute the edge.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


# ============================================================================
# CHECK-SPECIFIC INSTRUCTIONS
# ============================================================================

# Map validation checks to actionable fix instructions
CHECK_TO_INSTRUCTION = {
    "word_count_range": """
        **Word Count Fix:**
        - Current: {current_count} words
        - Required: 360-500 words
        - Action: {action}

        How to fix:
        - Expand scenes with sensory details (sounds, objects, physical sensations)
        - Add internal monologue showing protagonist's calculations
        - Include 1-2 more concrete details about the revenge setup
        - DO NOT add unnecessary subplots or dialogue
        """,

    "dialogue_present": """
        **Dialogue Fix:**
        - Current: {current_count} dialogue lines
        - Required: 2-4 short dialogue lines
        - Action: Add {needed} more dialogue line(s)

        How to fix:
        - Add short, natural exchanges (5-10 words each)
        - Examples: "That's not my responsibility.", "We need to talk.", "Check your email."
        - Keep it crisp and relevant to the story beats
        - DO NOT add theatrical speeches
        """,

    "archetype_presence": """
        **Archetype Strengthening:**
        - Archetype: {archetype}
        - Desire: {desire}
        - Fear: {fear}

        How to fix:
        - Add 2-3 internal monologue moments showing protagonist's desire
        - Include protagonist's fear being overcome or managed
        - Example: "I needed to prove I was more than they thought." (desire for proving worth)
        - Keep it subtle, not preachy
        """,

    "first_person": """
        **Perspective Fix:**
        - Current: Third person or mixed
        - Required: First person only

        How to fix:
        - Change all pronouns to first person (I, me, my, mine)
        - Example: "She felt angry" → "I felt the anger building"
        - Maintain the same story beats and events
        """,

    "no_banned_phrases": """
        **Language Cleanup:**
        - Issue: Story contains "let's call her X" or similar phrases

        How to fix:
        - Replace with generic descriptors: "my boss", "my partner", "the salesman"
        - Use roles and relationships, not fake names
        - Example: "Let's call her Sarah" → "my coworker" or "she"
        """,
}


# ============================================================================
# PRESERVATION INSTRUCTIONS
# ============================================================================

# Map passed checks to preservation instructions
PRESERVATION_MAP = {
    "word_count_range": "✓ Story length is perfect (360-500 words) - DO NOT make significantly longer or shorter",
    "dialogue_present": "✓ Dialogue amount is good (2-4 lines) - DO NOT add more dialogue beyond what's needed",
    "archetype_presence": "✓ Archetype is clear - DO NOT change protagonist's core motivations or fears",
    "first_person": "✓ Perspective is correct (first person) - DO NOT change pronouns or viewpoint",
    "no_banned_phrases": "✓ Language is clean - DO NOT introduce 'let's call her X' or similar phrases",
}


# ============================================================================
# FEEDBACK BUILDER
# ============================================================================

def build_improvement_feedback(
    compliance_data: Dict,
    retry_count: int,
    max_retries: int,
    previous_story_text: str,
    quality_metrics: Optional[Dict] = None,
) -> str:
    """
    Build actionable feedback for story regeneration.

    Args:
        compliance_data: Validation results with issues
        retry_count: Current retry attempt (0-indexed)
        max_retries: Maximum allowed retries
        previous_story_text: The story that failed validation
        quality_metrics: Optional quality metrics dict

    Returns:
        Formatted feedback string for the LLM
    """
    issues = compliance_data.get("issues", [])
    checks = compliance_data.get("checks", {})
    score = compliance_data.get("compliance_score", 0.0)

    logger.info(
        "building_feedback",
        retry_count=retry_count,
        issues_count=len(issues),
        score=score,
    )

    # Build feedback sections
    feedback_parts = []

    # Header
    feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    feedback_parts.append(f"⚠️ STORY VALIDATION FAILED - REGENERATION REQUIRED")
    feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

    feedback_parts.append(f"Attempt: {retry_count + 1} of {max_retries + 1}")
    feedback_parts.append(f"Previous Compliance Score: {score:.1%}\n")

    # Quality Scores (if provided)
    if quality_metrics:
        from src.config import settings

        feedback_parts.append("QUALITY SCORES (Current vs Required):")
        feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

        scores = [
            ("Overall Quality", quality_metrics.get("overall_quality", 0.0), settings.min_overall_quality),
            ("Compliance", quality_metrics.get("compliance_score", 0.0), settings.min_compliance_score),
            ("Tone Preservation", quality_metrics.get("tone_preservation_score", 0.0), settings.min_tone_preservation),
            ("Narrative Punch", quality_metrics.get("narrative_punch_score", 0.0), settings.min_narrative_punch),
        ]

        for name, current_score, threshold in scores:
            status = "✓" if current_score >= threshold else "✗"
            feedback_parts.append(f"  {status} {name}: {current_score:.1%} (need ≥{threshold:.0%})")

        feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

        # Add specific instructions for failing quality metrics
        if quality_metrics.get("tone_preservation_score", 1.0) < settings.min_tone_preservation:
            feedback_parts.append("⚠️ TONE PRESERVATION LOW - Add more 'cold, calculated, methodical' language:")
            feedback_parts.append('  • Use phrases like: "I documented everything", "I systematically gathered", "I calmly waited"')
            feedback_parts.append("  • Protagonist must stay composed and methodical")
            feedback_parts.append("  • NO guilt, regret, or moral disclaimers\n")

        if quality_metrics.get("narrative_punch_score", 1.0) < settings.min_narrative_punch:
            feedback_parts.append("⚠️ NARRATIVE PUNCH LOW - Strengthen the ending:")
            feedback_parts.append("  • Add 2-3 action verbs in the final paragraph")
            feedback_parts.append("  • Include clear emotional reaction to payoff")
            feedback_parts.append("  • Make the antagonist's downfall specific and satisfying")
            feedback_parts.append('  • End with a final "button" line that lands hard\n')

    # Issues found
    feedback_parts.append("COMPLIANCE ISSUES FOUND:")
    for i, issue in enumerate(issues, 1):
        feedback_parts.append(f"{i}. {issue}")
    feedback_parts.append("")

    # Required fixes (actionable instructions)
    feedback_parts.append("REQUIRED FIXES:\n")

    for check_name, passed in checks.items():
        if not passed:
            # Get instruction template for this check
            instruction_template = CHECK_TO_INSTRUCTION.get(check_name, "")

            if instruction_template:
                # Format with specific details
                if check_name == "word_count_range":
                    current_count = len(previous_story_text.split())
                    if current_count < 360:
                        action = f"Add {360 - current_count} to {500 - current_count} more words"
                    elif current_count > 500:
                        action = f"Reduce by {current_count - 500} to {current_count - 360} words"
                    else:
                        action = "Stay tightly within the 360-500 word window while addressing other issues"

                    instruction = instruction_template.format(
                        current_count=current_count,
                        action=action,
                    )

                elif check_name == "dialogue_present":
                    import re
                    current_count = len(re.findall(r'["\'].*?["\']', previous_story_text))
                    needed = max(0, 2 - current_count)

                    instruction = instruction_template.format(
                        current_count=current_count,
                        needed=needed,
                    )

                elif check_name == "archetype_presence":
                    # Would need to extract archetype from framework
                    # For now, use placeholder
                    instruction = instruction_template.format(
                        archetype="(from framework)",
                        desire="(see framework)",
                        fear="(see framework)",
                    )

                else:
                    instruction = instruction_template

                feedback_parts.append(instruction)
                feedback_parts.append("")

    # Preservation instructions (what NOT to change)
    passed_checks = [check for check, passed in checks.items() if passed]
    if passed_checks:
        feedback_parts.append("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        feedback_parts.append("✅ PRESERVE THESE ELEMENTS (already passing):")
        feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

        for check in passed_checks:
            preservation = PRESERVATION_MAP.get(check)
            if preservation:
                feedback_parts.append(preservation)

        feedback_parts.append("")

    # Previous story for context
    feedback_parts.append("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    feedback_parts.append("PREVIOUS STORY TEXT (for reference):")
    feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
    feedback_parts.append(previous_story_text[:500] + "..." if len(previous_story_text) > 500 else previous_story_text)
    feedback_parts.append("")

    # Core instructions
    feedback_parts.append("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    feedback_parts.append("IMPORTANT INSTRUCTIONS:")
    feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

    feedback_parts.append("1. Keep the SAME core story premise and ending")
    feedback_parts.append("2. Keep the SAME protagonist and antagonist")
    feedback_parts.append("3. Keep the SAME emotional arc (setup → pain → leverage → payoff)")
    feedback_parts.append("4. ONLY modify to fix the issues listed above")
    feedback_parts.append("5. Do NOT change elements that were working (preserved checks)\n")

    feedback_parts.append("Your task: Regenerate the story with ONLY the required fixes applied.")
    feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

    # Add anti-softening block
    feedback_parts.append(ANTI_SOFTENING_BLOCK)

    # Combine all parts
    feedback = "\n".join(feedback_parts)

    logger.debug(
        "feedback_built",
        feedback_length=len(feedback),
        issues_count=len(issues),
    )

    return feedback


def build_preservation_instructions(compliance_data: Dict) -> str:
    """
    Generate instructions for what to preserve (passed checks).

    Args:
        compliance_data: Validation results

    Returns:
        Formatted preservation instructions
    """
    passed_checks = [
        check for check, passed in compliance_data["checks"].items()
        if passed
    ]

    if not passed_checks:
        return ""

    instructions = [
        "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "✅ PRESERVE THESE ELEMENTS (already passing):",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n",
    ]

    for check in passed_checks:
        preservation = PRESERVATION_MAP.get(check)
        if preservation:
            instructions.append(preservation)

    instructions.append("")

    return "\n".join(instructions)
