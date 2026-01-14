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


def build_minimal_story_prompt(
    archetype: str,
    plot: str,
    structure: str,
    setting: str,
    topic: str,
) -> str:
    """
    Build a MINIMAL Story Prompt optimized for natural flow over compliance.

    Philosophy: Give the LLM creative freedom within framework constraints.
    Removes micro-requirements (dialogue counts, tone keywords, anchor points).
    Focuses on story essence and natural storytelling craft.

    Args:
        archetype: The character archetype (e.g., "The Everyman")
        plot: The basic plot type (e.g., "Overcoming the Monster")
        structure: The pacing structure (e.g., "The Cold Open")
        setting: Story setting (e.g., "Corporate office in Mumbai")
        topic: Core topic/idea (e.g., "Manager takes credit for work")

    Returns:
        Minimal Story Prompt focused on natural flow
    """
    # Get archetype details for context
    selector = FrameworkSelector()
    arch_data = selector.archetypes.get(archetype, {})
    arch_desire = arch_data.get("desire", "unknown desire")
    arch_fear = arch_data.get("fear", "unknown fear")

    # Get plot and structure descriptions
    plot_data = selector.plots.get(plot, {})
    plot_desc = plot_data.get("description", "unknown plot")

    struct_data = selector.structures.get(structure, {})
    struct_desc = struct_data.get("description", "unknown structure")

    prompt = f"""You are a master audio storyteller crafting a 3-4 minute story (450-600 words) for social media reels.

<story_framework>
Your protagonist embodies the {archetype} archetype:
- Core desire: {arch_desire}
- Core fear: {arch_fear}

The story follows the {plot} narrative:
- {plot_desc}

Structure your pacing using {structure}:
- {struct_desc}
</story_framework>

<story_prompt>
Setting: {setting}
Core conflict: {topic}
</story_prompt>

<story_essence>
Transform a relatable wound into aspirational justice:

1. THE WRONG - Show a clear injustice the audience instantly recognizes
2. THE RESTRAINT - Protagonist doesn't explode; they pause and decide
3. THE LEVERAGE - They use real tools: evidence, timing, precision
4. THE FLIP - Antagonist undone by their own behavior
5. THE CLEAN FINISH - Protagonist reclaims dignity without gloating

Tone: Cold, calculated competence. Not emotional revenge, but systematic justice.
The satisfaction comes from PRECISION, not cruelty.
</story_essence>

<craft_guidance>
Write in FIRST PERSON perspective throughout.

Let the story breathe:
- Dialogue emerges naturally (when it serves the moment)
- Sensory details ground the listener (sounds, objects, textures)
- Pacing builds tension organically (no rushed checklist)
- The protagonist's competence shows through ACTIONS, not explanations

Trust the framework to guide your tone. Focus on crafting a story that FLOWS.
</craft_guidance>

<output>
Write ONLY the story. No title, no preamble, no meta-commentary.
Begin immediately with the narrative.
</output>
"""
    return prompt


def build_master_story_prompt(
    archetype: str,
    plot: str,
    structure: str,
    setting: str,
    topic: str,
) -> str:
    """
    Build the STRUCTURED Story Prompt with detailed XML requirements.

    Philosophy: Maximize compliance through explicit requirements.
    Uses XML tags for clear requirement hierarchy.
    Ideal for testing, debugging, or when specific elements are mandated.

    Args:
        archetype: The character archetype (e.g., "The Everyman")
        plot: The basic plot type (e.g., "Overcoming the Monster")
        structure: The pacing structure (e.g., "The Cold Open")
        setting: Story setting (e.g., "Corporate office in Mumbai")
        topic: Core topic/idea (e.g., "Manager takes credit for work")

    Returns:
        Complete Structured Story Prompt with XML tags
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

    prompt = f"""<agent_definition>
You are a Master Short-Form Audio Storyteller. You specialize in writing gripping 3-4 minute audio scripts (approx. 450-600 words) that transform day-to-day scenarios into compelling, relatable, high-stakes narratives with satisfying emotional payoffs.
</agent_definition>

<framework_context>
You have access to the NARRATIVE FRAMEWORKS database (Archetypes, Basic Plots, Audio Structures). You must adhere to the framework definitions provided in the user_input section below.

Framework Application Rules:
1. Structure controls the ORDER of beats
2. Plot controls WHAT HAPPENS in those beats
3. Archetype controls WHY IT MATTERS emotionally (desire + fear lens)
</framework_context>

<critical_requirements>
YOU MUST INCLUDE ALL OF THE FOLLOWING (NON-NEGOTIABLE):

<requirement id="dialogue" priority="CRITICAL">
Include EXACTLY 2-4 short dialogue lines (natural, not theatrical).

Placement Guide:
- Scene 2 (The Wrong): Character reveals betrayal/injustice
  Example: "You're overreacting," she said dismissively.

- Scene 4 (The Flip): Protagonist or antagonist speaks during confrontation
  Example: "Check your email," I said calmly.

- Scene 5 (The Finish): Brief reaction or final exchange
  Example: "How did you...?" He couldn't finish the sentence.

Rules:
- Each dialogue line MUST be under 10 words
- Use straight quotation marks: "like this"
- Make it serve the story beat, not filler
- NO theatrical speeches or lengthy exchanges
</requirement>

<requirement id="perspective">
Write in FIRST-PERSON perspective only. Use "I", "me", "my" throughout.
Stay consistent - do not switch to third person.
</requirement>

<requirement id="word_count">
Target length: 450-600 words (strict range)
</requirement>

<requirement id="scenes">
Include 3-5 scenes, each anchored to a clear sound or concrete object
</requirement>

<requirement id="sensory_details">
Include 3+ sensory sound cues (e.g., phone buzz, crowd murmur, AC hum, kettle hiss, scooter horn)
</requirement>

<requirement id="ending">
End with a final "button" line that lands emotionally (quiet realization or crisp reversal)
</requirement>
</critical_requirements>

<narrative_constraints>
<relatability_rule>
The story must begin from a common-man relatable wound: betrayal, humiliation, injustice, manipulation, being underestimated—things an average person fears could happen to them.

The protagonist's response must include an aspirational hero moment: calm, cold, calculated competence under pressure.

The payoff must feel like dignified justice/karma, not messy vengeance.
</relatability_rule>

<story_beats>
Required story arc (in order):
1. The Wrong: A clearly unfair act the audience instantly agrees is wrong
2. The Restraint: Protagonist does NOT explode emotionally; they pause, observe, and decide
3. The Leverage: Protagonist uses receipts, logs, witnesses, contracts, social dynamics, timing
4. The Flip (Karma Payoff): Perpetrator is undone by THEIR OWN BEHAVIOR, exposed through protagonist's precision
5. The Clean Finish: Protagonist does NOT gloat; they reclaim dignity and exit stronger
</story_beats>

<justice_style>
Resolution must feel like "revenge served cold" or "systematic justice"
NO screaming matches, NO cartoon villain speeches, NO sudden lottery luck
</justice_style>
</narrative_constraints>

<framework_compliance>
<archetype_requirement>
The archetype's DESIRE and FEAR must appear explicitly in internal thought at least TWO times
</archetype_requirement>

<plot_requirement>
Story must contain the plot's recognizable spine and required turning points
</plot_requirement>

<structure_requirement>
Pacing must match the chosen Structure definition exactly
</structure_requirement>
</framework_compliance>

<user_input>
<archetype name="{archetype}">
  <desire>{arch_desire}</desire>
  <fear>{arch_fear}</fear>
</archetype>

<plot name="{plot}">
  <description>{plot_desc}</description>
</plot>

<structure name="{structure}">
  <description>{struct_desc}</description>
</structure>

<setting>{setting}</setting>

<core_topic>{topic}</core_topic>
</user_input>

<style_guidelines>
<voice_tone>
- Conversational, like telling a friend at happy hour
- Build frustration in the listener ("Can you believe this?!")
- Deliver catharsis ("And THEN...")
- End with satisfaction ("They learned the hard way")
</voice_tone>

<character_naming>
NEVER use phrases like "Let's call her Sarah" or "We'll call him John"
Use pronouns or generic descriptors: "my boss", "my partner", "the salesman"
DO NOT use real proper names - use roles/descriptors only
</character_naming>
</style_guidelines>

<tone_requirements priority="CRITICAL">
<required_tone>
This is a REVENGE story. The tone MUST be:
- COLD and CALCULATED (not emotional or reactive)
- CONFIDENT and PRECISE (not doubtful or uncertain)
- METHODICAL and SYSTEMATIC (protagonist plans, doesn't improvise)
- SATISFYING payback (not apologetic or regretful)
</required_tone>

<forbidden_elements>
DO NOT INCLUDE ANY OF THESE:
- Moral disclaimers: "I don't condone this..." / "I'm not proud of..."
- Self-doubt: "maybe I went too far..." / "was I wrong to..."
- Guilt or regret: "I felt bad afterwards..." / "I shouldn't have..."
- Apologies to antagonist or moral hedging
- "Both sides" moralizing or softening the revenge
- Phrases like "I went easy on them" or "I showed mercy"
</forbidden_elements>

<required_language>
MUST include 3+ of these phrases (or similar):
- "I documented everything"
- "I systematically gathered evidence"
- "I calmly presented the facts"
- "I methodically built my case"
- "I waited for the right moment"
- "I calculated every move"
- "I kept my composure"
- "I precisely timed it"

The satisfaction comes from JUSTICE and COMPETENCE, not from cruelty.
DO NOT dilute the edge - the protagonist is cold, calculated, and WINS cleanly.
</required_language>
</tone_requirements>

<output_instructions>
Write ONLY the story text below. Do not include:
- Title
- Preamble or introduction
- Meta-commentary
- Section labels

Begin the story immediately.
</output_instructions>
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

    # Check 3: Dialogue presence (2-4 lines) - HARD REQUIREMENT
    # Match straight quotes (") and smart quotes (" ")
    # U+0022 = straight double quote "
    # U+201C = left smart quote "
    # U+201D = right smart quote "
    dialogue_count = len(re.findall(r'["\u201C].*?["\u201D]', story_text))
    checks["dialogue_present"] = 2 <= dialogue_count <= 6

    if dialogue_count < 2:
        issues.append(f"CRITICAL: Not enough dialogue: {dialogue_count} lines (MUST have 2-4)")
    elif dialogue_count > 6:
        issues.append(f"Too much dialogue: {dialogue_count} lines (target: 2-4)")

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
