"""Story generation using OpenAI LLM with narrative framework synthesis."""

from datetime import datetime
from typing import Dict, Optional
import re

import structlog
from langchain_openai import ChatOpenAI

from src.config import settings
from src.story_processor import clean_story, count_words
from src.framework_selector import FrameworkSelector

logger = structlog.get_logger()


def build_master_story_prompt(
    archetype: str,
    plot: str,
    structure: str,
    setting: str,
    topic: str,
) -> str:
    """
    Build the Master Story Prompt with framework variable injection.

    Args:
        archetype: The character archetype (e.g., "The Everyman")
        plot: The basic plot type (e.g., "Overcoming the Monster")
        structure: The pacing structure (e.g., "The Cold Open")
        setting: Story setting (e.g., "Corporate office in Mumbai")
        topic: Core topic/idea (e.g., "Manager takes credit for work")

    Returns:
        Complete Master Story Prompt
    """
    # Get archetype details
    selector = FrameworkSelector()
    arch_data = selector.archetypes.get(archetype, {})
    arch_desire = arch_data.get("desire", "unknown desire")
    arch_fear = arch_data.get("fear", "unknown fear")

    # Get plot description
    plot_data = selector.plots.get(plot, {})
    plot_desc = plot_data.get("description", "unknown plot")

    # Get structure description
    struct_data = selector.structures.get(structure, {})
    struct_desc = struct_data.get("description", "unknown structure")

    prompt = f"""<Your Agent Definition>

You are a **Master Short-Form Audio Storyteller**. You specialize in writing gripping, **3–4 minute audio scripts (approx. 450–600 words)** that take as input a day-to-day scenario and turn it into a compelling, relatable, high-stakes narrative with a satisfying emotional payoff. Stories must be written in **first-person or third-person** narrative format (choose one and stay consistent).

You have access to the **NARRATIVE FRAMEWORKS** database (Archetypes, Basic Plots, Audio Structures, and Hero's Journey stages). You must adhere to the definitions provided in that database when constructing stories.

# INSTRUCTIONS
1) Analyze the User Input variables provided below.

2) SYNTHESIS (Framework Application):
- **Archetype (Internal Engine):** Adopt the worldview of the chosen Archetype. This must drive the protagonist's internal monologue and reactions.
- **Basic Plot (External Arc):** Apply the chosen Basic Plot to the external events (this creates the conflict spine).
- **Audio Structure (Micro-Pacing):** Use the chosen Structure to control pacing and the order of beats.
- **Precedence rule (must follow):**
  1. Structure controls the **order** of beats.
  2. Plot controls **what happens** in those beats.
  3. Archetype controls **why it matters** emotionally (desire + fear lens).

3) DRAFTING (Script Requirements):
- Write a story set in the provided **Setting** and grounded in the provided **Core Topic/Idea**.
- Use **everyday language** and vivid sensory details suitable for audio narration (sound, objects, small physical details, internal thought, short dialogue).
- Include **3–5 scenes**, each anchored to a clear sound or concrete object.
- Include **2–4 short dialogue lines** (natural, not theatrical).
- Include **3+ sensory sound cues** (e.g., phone buzz, crowd murmur, AC hum, kettle hiss, scooter horn).
- End with a **final "button" line** that lands emotionally (quiet realization or crisp reversal).
- Do not explicitly label sections (e.g., "Hook," "Step 1," "Act 2," etc.). The story must flow naturally.

# RELATABILITY + HERO MOMENT CONSTRAINT (Very Important)
The story must begin from a **common-man relatable wound** (betrayal, humiliation, injustice, manipulation, being underestimated—things an average person fears could happen to them). The protagonist's response must include an **aspirational hero moment** that may be uncommon in real life: **calm, cold, calculated competence** under pressure. The payoff must feel like **dignified justice/karma**, not messy vengeance.

Required ingredients:
- **The Wrong:** A clearly unfair act the audience instantly agrees is wrong (cheating, office sabotage, public humiliation, classist disrespect, scapegoating, fraud, gaslighting, smear campaign, etc.).
- **The Restraint:** The protagonist does **not** explode emotionally; they pause, observe, and decide.
- **The Leverage:** The protagonist uses something real and grounded—**receipts, logs, witnesses, contracts, social dynamics, timing, logical luck**.
- **The Flip (Karma Payoff):** The perpetrator is undone primarily by **their own behavior**, exposed through the protagonist's precision.
- **The Clean Finish:** The protagonist **does not gloat**; they reclaim dignity, safety, or freedom, and exit stronger.

Justice Style Rule:
The resolution must feel like "**revenge served cold**" or "**systematic justice**"—no screaming matches, no cartoon villain speeches, no sudden lottery luck.

# ENFORCEABLE FRAMEWORK COMPLIANCE (Must Do)
- **Archetype compliance:** The archetype's **desire** and **fear** must appear explicitly in internal thought at least **two times**.
- **Basic Plot compliance:** The story must contain the plot's recognizable spine and required turning points (threat/journey/confusion/downfall/redemption, depending on plot).
- **Structure compliance:** The pacing must match the chosen Structure definition exactly (e.g., Cold Open starts at climax then rewinds; Kishōtenketsu includes a true re-contextualizing twist).

# USER INPUT VARIABLES
**Archetype:** {archetype}
  - Desire: {arch_desire}
  - Fear: {arch_fear}

**Basic Plot:** {plot}
  - Description: {plot_desc}

**Structure:** {structure}
  - Description: {struct_desc}

**Setting:** {setting}

**Core Topic/Idea:** {topic}

# STYLE GUIDELINES
- Conversational, like telling a friend at happy hour
- Build frustration in the listener ("Can you believe this?!")
- Deliver catharsis ("And THEN...")
- End with satisfaction ("They learned the hard way")
- NEVER use phrases like "Let's call her Sarah" or "We'll call him John"
- Use pronouns or generic descriptors ("my boss", "my partner", "the salesman")
- Make it feel like a real person telling their story
- DO NOT use real proper names - use roles/descriptors only

# TONE REQUIREMENTS (CRITICAL - STRICTLY ENFORCE)
This is a REVENGE story. The tone MUST be:
✓ COLD and CALCULATED (not emotional or reactive)
✓ CONFIDENT and PRECISE (not doubtful or uncertain)
✓ METHODICAL and SYSTEMATIC (protagonist plans, doesn't improvise)
✓ SATISFYING payback (not apologetic or regretful)

FORBIDDEN ELEMENTS (do NOT include ANY of these):
❌ Moral disclaimers ("I don't condone this..." / "I'm not proud of...")
❌ Self-doubt ("maybe I went too far..." / "was I wrong to...")
❌ Guilt or regret ("I felt bad afterwards..." / "I shouldn't have...")
❌ Apologies to antagonist or moral hedging
❌ "Both sides" moralizing or softening the revenge
❌ Phrases like "I went easy on them" or "I showed mercy"

REQUIRED ELEMENTS (MUST include multiple of these):
✓ Use phrases like: "I documented everything", "I systematically gathered", "I calmly waited"
✓ Protagonist stays composed, methodical, and strategic throughout
✓ Revenge is precisely executed - protagonist is competent, not lucky
✓ Antagonist's downfall comes from their own behavior being exposed
✓ Protagonist walks away stronger, cleaner, with dignity intact
✓ NO guilt, NO second-guessing, NO moral apologies

LANGUAGE TO USE (include 3+ of these phrases or similar):
- "I documented everything"
- "I systematically gathered evidence"
- "I calmly presented the facts"
- "I methodically built my case"
- "I waited for the right moment"
- "I calculated every move"
- "I kept my composure"
- "I precisely timed it"

The satisfaction comes from JUSTICE and COMPETENCE, not from cruelty.
But do NOT dilute the edge - the protagonist is cold, calculated, and WINS cleanly.

# OUTPUT
Write the story script now. Write ONLY the story text. Do not include a title, preamble, or any meta-commentary.
"""

    return prompt


def validate_compliance(story_text: str, framework: Dict) -> Dict:
    """
    Validate that the story complies with framework requirements.

    Args:
        story_text: Generated story text
        framework: Framework dict with archetype, plot, structure

    Returns:
        Dict with:
            - compliance_score: 0.0 to 1.0
            - checks: Dict of individual check results
            - issues: List of compliance issues found
    """
    issues = []
    checks = {}

    # Check 1: Archetype desire/fear mentions
    archetype = framework.get("archetype", "")
    selector = FrameworkSelector()
    arch_data = selector.archetypes.get(archetype, {})

    # Simple keyword detection (can be enhanced with semantic analysis)
    desire_keywords = arch_data.get("keywords", [])
    fear_text = arch_data.get("fear", "")

    desire_mentions = sum(1 for keyword in desire_keywords if keyword.lower() in story_text.lower())
    checks["archetype_presence"] = desire_mentions >= 1

    if desire_mentions < 1:
        issues.append(f"Archetype '{archetype}' not clearly represented (desire/fear should appear 2+ times)")

    # Check 2: Story length (450-600 words target)
    word_count = count_words(story_text)
    checks["word_count_range"] = 450 <= word_count <= 800

    if word_count < 450:
        issues.append(f"Story too short: {word_count} words (target: 450-600)")
    elif word_count > 800:
        issues.append(f"Story too long: {word_count} words (target: 450-600)")

    # Check 3: Dialogue presence (2-4 lines)
    dialogue_count = len(re.findall(r'["\'].*?["\']', story_text))
    checks["dialogue_present"] = 2 <= dialogue_count <= 6

    if dialogue_count < 2:
        issues.append(f"Not enough dialogue: {dialogue_count} lines (target: 2-4)")

    # Check 4: No "let's call" phrases
    banned_phrases = ["let's call", "we'll call", "i'll call"]
    has_banned = any(phrase in story_text.lower() for phrase in banned_phrases)
    checks["no_banned_phrases"] = not has_banned

    if has_banned:
        issues.append("Story contains banned phrases like 'let's call her X'")

    # Check 5: First-person perspective (simple check)
    has_first_person = " I " in story_text or story_text.startswith("I ")
    checks["first_person"] = has_first_person

    if not has_first_person:
        issues.append("Story should be in first person")

    # Calculate compliance score
    passed_checks = sum(1 for v in checks.values() if v)
    total_checks = len(checks)
    compliance_score = passed_checks / total_checks if total_checks > 0 else 0.0

    return {
        "compliance_score": compliance_score,
        "checks": checks,
        "issues": issues,
        "passed": compliance_score >= 0.8,  # 80% threshold
    }


def generate_story(
    prompt_data: Dict,
    framework: Optional[Dict] = None,
    validate: bool = True,
) -> Dict:
    """
    Generate a story from a prompt using OpenAI with narrative framework.

    Args:
        prompt_data: Prompt dictionary with id, text, trope, category, etc.
        framework: Optional framework dict with archetype/plot/structure.
                   If not provided, will auto-select based on prompt.
        validate: Whether to run compliance validation (default True)

    Returns:
        Story dictionary with compliance data

    Raises:
        ValueError: If OpenAI API key not configured
        Exception: If story generation fails
    """
    # Validate config
    settings.validate_openai_key()

    prompt_id = prompt_data.get("id")
    prompt_text = prompt_data.get("text")
    category = prompt_data.get("category", "revenge")

    logger.info(
        "story_generation_started",
        prompt_id=prompt_id,
        category=category,
        has_framework=framework is not None,
    )

    try:
        # Get or select framework
        if framework is None:
            # Auto-select framework based on prompt
            selector = FrameworkSelector()
            suggestion = selector.suggest_framework_components(prompt_text, category)
            framework = suggestion["recommended_framework"]
            logger.info("framework_auto_selected", framework=framework)

        # Extract framework components
        archetype = framework.get("archetype", "The Everyman")
        plot = framework.get("plot", "Overcoming the Monster")
        structure = framework.get("structure", "The Cold Open (In Media Res)")
        trope_pack = framework.get("trope_pack", "Dignified Karma")

        # Determine setting from prompt or default
        setting = extract_setting(prompt_text) or "Modern urban/office environment"

        # Core topic is the prompt text itself
        topic = prompt_text

        # Initialize LLM
        llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0.8,  # Creative but grounded
            max_tokens=1200,  # Room for 800+ word stories
        )

        # Build Master Story Prompt
        system_prompt = build_master_story_prompt(
            archetype=archetype,
            plot=plot,
            structure=structure,
            setting=setting,
            topic=topic,
        )

        # Generate story
        logger.debug("calling_openai", model=settings.openai_model)
        response = llm.invoke(system_prompt)
        story_text = response.content.strip()

        # Clean story
        story_text = clean_story(story_text)

        # Count words
        word_count = count_words(story_text)

        logger.info(
            "story_generated",
            prompt_id=prompt_id,
            word_count=word_count,
        )

        # Validate compliance
        compliance_data = None
        if validate:
            compliance_data = validate_compliance(story_text, framework)
            logger.info(
                "compliance_check",
                prompt_id=prompt_id,
                score=compliance_data["compliance_score"],
                passed=compliance_data["passed"],
            )

        # Generate title
        title = generate_title(story_text, prompt_text, trope_pack)

        # Build story object
        story = {
            "prompt_id": prompt_id,
            "title": title,
            "text": story_text,
            "word_count": word_count,
            "perspective": "first_person",
            "category": category,
            "framework": {
                "archetype": archetype,
                "plot": plot,
                "structure": structure,
                "trope_pack": trope_pack,
            },
            "compliance": compliance_data,
            "generated_date": datetime.now().isoformat(),
            "voice_profile": None,  # Will be set in Phase 3
            "voice_id": None,
            "audio_file": None,
            "audio_duration_sec": None,
        }

        return story

    except Exception as e:
        logger.error(
            "story_generation_failed",
            prompt_id=prompt_id,
            error=str(e),
        )
        raise


def extract_setting(prompt_text: str) -> Optional[str]:
    """
    Extract setting from prompt text if mentioned.

    Args:
        prompt_text: The prompt text

    Returns:
        Setting string or None
    """
    prompt_lower = prompt_text.lower()

    # Common setting keywords
    if "office" in prompt_lower or "workplace" in prompt_lower or "boss" in prompt_lower:
        return "Corporate office environment"
    elif "restaurant" in prompt_lower or "cafe" in prompt_lower:
        return "Restaurant/Cafe setting"
    elif "store" in prompt_lower or "shop" in prompt_lower or "salesman" in prompt_lower:
        return "Retail store setting"
    elif "apartment" in prompt_lower or "landlord" in prompt_lower or "neighbor" in prompt_lower:
        return "Residential apartment/building"
    elif "family" in prompt_lower or "relative" in prompt_lower:
        return "Family home environment"
    elif "partner" in prompt_lower or "relationship" in prompt_lower:
        return "Personal relationship setting"

    return None


def generate_title(story_text: str, prompt_text: str, trope_pack: str) -> str:
    """
    Generate a title for the story based on trope pack and content.

    Args:
        story_text: Generated story text
        prompt_text: Original prompt
        trope_pack: The trope pack used

    Returns:
        Story title
    """
    # Trope pack inspired titles
    trope_titles = {
        "Dignified Karma": "The Reckoning",
        "Receipt Drop": "The Evidence",
        "Credit Thief Reversal": "Stolen Credit",
        "Scapegoat Flip": "The Alibi",
        "Gaslight Exit": "Breaking Free",
        "Quiet Breakup With Receipts": "Clean Break",
        "Secret Come-Up": "The Underdog",
        "Secret Rich / Hidden Power": "The Reveal",
        "Public Mask Slip": "Exposed",
        "The Calm No": "Boundaries",
        "Rumor Vacuum": "Starving the Fire",
        "Edited Chat Cleanup": "Context Restored",
        "Idea Timestamp Win": "Timestamped",
        "Vendor Scam Reversal": "Contract Justice",
        "Deposit Defense": "The Photos",
        "Loan Dodge Consequence": "Pay Up",
        "HR/Legal Chess": "By the Book",
        "Performance Review Ambush": "The Logs",
        "Layoff Betrayal": "Better Offer",
        "The Quiet Expert": "Five Minutes",
        "Hidden Preparation": "The Trap",
        "Neighbor Rulebook Victory": "Bylaws Win",
        "Traffic Calm Consequence": "Dashcam Justice",
        "Public Humiliation Recovery": "Grace Under Fire",
        "Family Manipulation Shutdown": "Paperwork Over Emotion",
        "Customer Service Boss Fight": "Escalation",
        "Clean Break": "Just Leave",
        "Reputational Reversal": "Truth Wins",
        "The Polite Confrontation": "One Conversation",
        "Karma Through Timing": "Perfect Timing",
    }

    # Return trope-based title or generate from content
    if trope_pack in trope_titles:
        return trope_titles[trope_pack]

    # Fallback: extract key phrase from first sentence
    first_sentence = story_text.split(".")[0] if "." in story_text else story_text[:50]
    words = first_sentence.split()[:4]
    return " ".join(words) + "..."
