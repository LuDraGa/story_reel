"""
LangGraph nodes for self-correcting story generation.

Implements the node functions for the story generation graph, including
quality checking, degradation detection, and automatic rollback.
"""

from typing import Dict, List, Optional, TypedDict
from datetime import datetime
import time

import structlog
from langchain_openai import ChatOpenAI

from src.config import settings
from src.story_processor import clean_story, count_words
from src import story_generator as story_gen
from src.quality_scorer import (
    QualityMetrics,
    calculate_quality_metrics,
    should_accept_retry,
    get_quality_delta_summary,
)

logger = structlog.get_logger()


# ============================================================================
# STATE TYPE DEFINITIONS
# ============================================================================


class StoryVersion(TypedDict):
    """A single version attempt with quality metrics."""

    text: str
    word_count: int
    compliance: Dict
    quality: QualityMetrics
    retry_count: int


class StoryGenerationState(TypedDict):
    """State for the story generation graph."""

    # Input
    prompt_data: Dict  # Original prompt from prompts.json
    framework: Optional[Dict]  # Framework metadata (archetype, plot, etc.)

    # Generation state
    story_text: str  # Current story text
    story_metadata: Dict  # Title, word count, etc.

    # Validation state
    compliance_data: Optional[Dict]  # Validation results
    validation_passed: bool  # True if all checks passed

    # Quality tracking
    story_versions: List[StoryVersion]  # All attempted versions
    quality_scores: List[QualityMetrics]  # Quality metrics per version
    best_story_index: int  # Index of highest quality version

    # Degradation detection
    degradation_detected: bool  # True if retry made it worse
    rollback_to_previous: bool  # True if should use previous version

    # Retry management
    retry_count: int  # Number of regeneration attempts (0 = first try)
    max_retries: int  # Configuration (default 3)
    feedback_history: List[str]  # Feedback from each validation failure

    # Enhancement tracking (NEW)
    enhancement_applied: bool  # True if enhancement node ran
    pre_enhancement_story: Optional[str]  # Original story before enhancement
    pre_enhancement_quality: Optional[QualityMetrics]  # Quality before enhancement
    enhancement_strategies: List[
        str
    ]  # Strategies applied (e.g., ["WEAK ENDING", "LOW TONE"])
    enhancement_improved: bool  # True if enhancement increased quality

    # Output
    final_story: Optional[Dict]  # Complete story object if successful
    failure_reason: Optional[str]  # Why it failed if max retries hit

    # Audio enhancement
    style_map: Optional[Dict]  # Express-as style assignments (from style_detector)


# ============================================================================
# NODE IMPLEMENTATIONS
# ============================================================================


def initialize_state(state: StoryGenerationState) -> StoryGenerationState:
    """
    Initialize the state for story generation.

    Sets up all initial values and prepares for the generation loop.
    """
    logger.info(
        "graph_initialize",
        prompt_id=state.get("prompt_data", {}).get("id"),
        has_framework=state.get("framework") is not None,
    )

    # Initialize retry management
    state["retry_count"] = 0
    state["max_retries"] = state.get("max_retries", settings.max_story_retries)
    state["feedback_history"] = []
    state["validation_passed"] = False

    # Initialize quality tracking
    state["story_versions"] = []
    state["quality_scores"] = []
    state["best_story_index"] = 0

    # Initialize degradation detection
    state["degradation_detected"] = False
    state["rollback_to_previous"] = False

    # Initialize output
    state["final_story"] = None
    state["failure_reason"] = None

    return state


def get_generation_temperature(retry_count: int) -> float:
    """
    Get temperature for LLM generation based on retry attempt.

    Lower temperature on retries to stay closer to instructions.
    """
    if retry_count == 0:
        return 0.8  # Original: creative but grounded
    elif retry_count == 1:
        return 0.7  # First retry: slightly more constrained
    else:
        return 0.6  # Later retries: focus on compliance


def generate_story_node(state: StoryGenerationState) -> StoryGenerationState:
    """
    Generate a story using the LLM.

    On first attempt, generates from scratch.
    On retries, includes feedback from previous validation failures.
    """
    prompt_data = state["prompt_data"]
    framework = state.get("framework")
    retry_count = state["retry_count"]
    feedback_history = state.get("feedback_history", [])

    logger.info(
        "node_generate_story",
        prompt_id=prompt_data.get("id"),
        retry_count=retry_count,
        has_feedback=len(feedback_history) > 0,
    )

    # Get temperature for this attempt
    temperature = get_generation_temperature(retry_count)

    # Extract framework components
    archetype = (
        framework.get("archetype", "The Everyman") if framework else "The Everyman"
    )
    plot = (
        framework.get("plot", "Overcoming the Monster")
        if framework
        else "Overcoming the Monster"
    )
    structure = (
        framework.get("structure", "The Cold Open (In Media Res)")
        if framework
        else "The Cold Open (In Media Res)"
    )
    trope_pack = (
        framework.get("trope_pack", "Dignified Karma")
        if framework
        else "Dignified Karma"
    )

    # Determine setting from prompt
    setting = (
        story_gen.extract_setting(prompt_data.get("text", ""))
        or "Modern urban/office environment"
    )
    topic = prompt_data.get("text", "")

    # Build system prompt (mode-aware: minimal for flow, structured for compliance)
    if settings.story_prompt_mode == "minimal":
        system_prompt = story_gen.build_minimal_story_prompt(
            archetype=archetype,
            plot=plot,
            structure=structure,
            setting=setting,
            topic=topic,
        )
        logger.debug(
            "using_minimal_prompt", mode="minimal", optimizes_for="natural_flow"
        )
    else:
        system_prompt = story_gen.build_master_story_prompt(
            archetype=archetype,
            plot=plot,
            structure=structure,
            setting=setting,
            topic=topic,
        )
        logger.debug(
            "using_structured_prompt", mode="structured", optimizes_for="compliance"
        )

    # Add retry feedback if this is a retry
    if retry_count > 0 and feedback_history:
        latest_feedback = feedback_history[-1]
        system_prompt += f"\n\n{latest_feedback}"

    # Initialize LLM with retry-specific temperature
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=temperature,
        max_tokens=1200,
    )

    # Generate story
    logger.debug("calling_openai", model=settings.openai_model, temperature=temperature)
    response = llm.invoke(system_prompt)
    story_text = response.content.strip()

    # Clean story
    story_text = clean_story(story_text)

    # Count words
    word_count = count_words(story_text)

    # Generate title
    title = story_gen.generate_title(story_text, topic, trope_pack)

    # Update state
    state["story_text"] = story_text
    state["story_metadata"] = {
        "title": title,
        "word_count": word_count,
        "perspective": "first_person",
        "category": prompt_data.get("category", "revenge"),
    }

    logger.info(
        "story_generated",
        prompt_id=prompt_data.get("id"),
        retry_count=retry_count,
        word_count=word_count,
        temperature=temperature,
    )

    # Add delay if configured (to avoid rate limits)
    if settings.validation_retry_delay_sec > 0 and retry_count > 0:
        time.sleep(settings.validation_retry_delay_sec)

    return state


def validate_story_node(state: StoryGenerationState) -> StoryGenerationState:
    """
    Validate story compliance AND quality.

    This node:
    1. Runs compliance validation
    2. Calculates quality metrics (tone, punch, overall)
    3. Checks for degradation vs previous version
    4. Rolls back if quality degraded
    5. Saves version to history
    """
    story_text = state["story_text"]
    framework = state.get("framework", {})
    retry_count = state["retry_count"]

    logger.info(
        "node_validate_story",
        retry_count=retry_count,
        story_length=len(story_text),
    )

    # Run compliance validation
    compliance_data = story_gen.validate_compliance(story_text, framework)

    # Calculate quality metrics
    quality_metrics = calculate_quality_metrics(story_text, compliance_data)

    # ========================================================================
    # QUALITY THRESHOLD ENFORCEMENT
    # ========================================================================
    # Check if story meets minimum quality thresholds
    quality_issues = []

    if quality_metrics["overall_quality"] < settings.min_overall_quality:
        quality_issues.append(
            f"Overall quality {quality_metrics['overall_quality']:.1%} below minimum {settings.min_overall_quality:.0%}"
        )

    if quality_metrics["compliance_score"] < settings.min_compliance_score:
        quality_issues.append(
            f"Compliance {quality_metrics['compliance_score']:.1%} below minimum {settings.min_compliance_score:.0%}"
        )

    if quality_metrics["tone_preservation_score"] < settings.min_tone_preservation:
        quality_issues.append(
            f"Tone preservation {quality_metrics['tone_preservation_score']:.1%} below minimum {settings.min_tone_preservation:.0%}"
        )

    if quality_metrics["narrative_punch_score"] < settings.min_narrative_punch:
        quality_issues.append(
            f"Narrative punch {quality_metrics['narrative_punch_score']:.1%} below minimum {settings.min_narrative_punch:.0%}"
        )

    # If quality issues found, add to compliance and mark as failed
    if quality_issues:
        logger.info(
            "quality_thresholds_not_met",
            retry_count=retry_count,
            issues=len(quality_issues),
            overall=f"{quality_metrics['overall_quality']:.2f}",
            compliance=f"{quality_metrics['compliance_score']:.2f}",
            tone=f"{quality_metrics['tone_preservation_score']:.2f}",
            punch=f"{quality_metrics['narrative_punch_score']:.2f}",
        )

        # Add quality issues to compliance issues
        compliance_data["issues"].extend(quality_issues)
        compliance_data["passed"] = False
        compliance_data["quality_gate_failed"] = True

    # ========================================================================
    # DEGRADATION CHECK
    # ========================================================================
    # Check for degradation if this is a retry
    if retry_count > 0 and state["quality_scores"]:
        previous_quality = state["quality_scores"][-1]
        current_quality = quality_metrics

        # Check if compliance improved
        compliance_improved = (
            quality_metrics["compliance_score"] > previous_quality["compliance_score"]
        )

        # Check if retry is acceptable
        accept, reason = should_accept_retry(
            current_quality,
            previous_quality,
            compliance_improved,
        )

        if not accept:
            # Quality degraded - ROLLBACK to previous version
            logger.warning(
                "quality_degradation_detected",
                retry_count=retry_count,
                reason=reason,
                compliance_old=f"{previous_quality['compliance_score']:.2f}",
                compliance_new=f"{current_quality['compliance_score']:.2f}",
                tone_old=f"{previous_quality['tone_preservation_score']:.2f}",
                tone_new=f"{current_quality['tone_preservation_score']:.2f}",
                punch_old=f"{previous_quality['narrative_punch_score']:.2f}",
                punch_new=f"{current_quality['narrative_punch_score']:.2f}",
            )

            state["degradation_detected"] = True
            state["rollback_to_previous"] = True

            # Restore previous version
            previous_version = state["story_versions"][-1]
            state["story_text"] = previous_version["text"]
            state["story_metadata"]["word_count"] = previous_version["word_count"]
            state["compliance_data"] = previous_version["compliance"]
            state["validation_passed"] = previous_version["compliance"]["passed"]

            # Don't save this degraded version
            return state

    # No degradation (or first attempt) - save this version
    version: StoryVersion = {
        "text": story_text,
        "word_count": state["story_metadata"]["word_count"],
        "compliance": compliance_data,
        "quality": quality_metrics,
        "retry_count": retry_count,
    }

    state["story_versions"].append(version)
    state["quality_scores"].append(quality_metrics)

    # Update best story index if this is the best so far
    if (
        quality_metrics["overall_quality"]
        > state["quality_scores"][state["best_story_index"]]["overall_quality"]
    ):
        state["best_story_index"] = len(state["story_versions"]) - 1
        logger.info(
            "new_best_story",
            index=state["best_story_index"],
            quality=quality_metrics["overall_quality"],
        )

    # Update state with results
    state["compliance_data"] = compliance_data
    state["validation_passed"] = compliance_data["passed"]

    # Log quality deltas if this is a retry
    if retry_count > 0 and len(state["quality_scores"]) > 1:
        delta = get_quality_delta_summary(quality_metrics, state["quality_scores"][-2])
        logger.info(
            "retry_quality_delta",
            retry_count=retry_count,
            compliance_delta=f"{delta['compliance_delta']:+.2f}",
            tone_delta=f"{delta['tone_delta']:+.2f}",
            punch_delta=f"{delta['punch_delta']:+.2f}",
            overall_delta=f"{delta['overall_delta']:+.2f}",
        )

    return state


def build_feedback_node(state: StoryGenerationState) -> StoryGenerationState:
    """
    Build feedback for the LLM based on validation failures.

    Converts validation issues into actionable instructions.
    """
    from src.feedback_builder import build_improvement_feedback

    compliance_data = state["compliance_data"]
    retry_count = state["retry_count"]
    max_retries = state["max_retries"]

    # Get latest quality metrics
    quality_metrics = state["quality_scores"][-1] if state["quality_scores"] else None

    logger.info(
        "node_build_feedback",
        retry_count=retry_count,
        issues_count=len(compliance_data.get("issues", [])),
    )

    # Build feedback
    feedback = build_improvement_feedback(
        compliance_data=compliance_data,
        retry_count=retry_count,
        max_retries=max_retries,
        previous_story_text=state["story_text"],
        quality_metrics=quality_metrics,
    )

    # Add to history
    state["feedback_history"].append(feedback)

    return state


def increment_retry_node(state: StoryGenerationState) -> StoryGenerationState:
    """
    Increment retry counter.

    Simple node to track number of attempts.
    """
    state["retry_count"] += 1

    logger.info(
        "node_increment_retry",
        retry_count=state["retry_count"],
        max_retries=state["max_retries"],
    )

    return state


def format_final_story_node(state: StoryGenerationState) -> StoryGenerationState:
    """
    Package the final story for output.

    Uses the BEST version (highest quality), not necessarily the last.
    """
    # Use best version
    best_index = state["best_story_index"]
    best_version = state["story_versions"][best_index]

    prompt_data = state["prompt_data"]
    framework = state.get("framework", {})

    logger.info(
        "node_format_final",
        best_version_index=best_index,
        total_versions=len(state["story_versions"]),
        final_quality=f"{best_version['quality']['overall_quality']:.2f}",
        passed=best_version["compliance"]["passed"],
    )

    # Build final story object
    final_story = {
        "prompt_id": prompt_data.get("id"),
        "title": state["story_metadata"]["title"],
        "text": best_version["text"],
        "word_count": best_version["word_count"],
        "perspective": "first_person",
        "category": prompt_data.get("category", "revenge"),
        "framework": framework,
        "compliance": best_version["compliance"],
        "quality_metrics": best_version["quality"],
        "generated_date": datetime.now().isoformat(),
        "retry_count": state["retry_count"],
        "total_versions": len(state["story_versions"]),
        "best_version_used": best_index,
        "voice_profile": None,
        "voice_id": None,
        "audio_file": None,
        "audio_duration_sec": None,
    }

    # Set failure reason if validation didn't pass
    if not best_version["compliance"]["passed"]:
        state["failure_reason"] = (
            f"Max retries ({state['max_retries']}) reached without passing validation"
        )

    state["final_story"] = final_story

    return state


def enhance_story_node(state: StoryGenerationState) -> StoryGenerationState:
    """
    Enhance a validated story by surgically improving weak areas.

    This node runs AFTER retry loop (either passed validation with issues,
    or exhausted retries). It preserves strong content while amplifying
    weak areas like endings, tone markers, and narrative punch.

    Philosophy: "Polish the diamond, don't remake it"

    Args:
        state: Current graph state with validated story

    Returns:
        Updated state with enhanced story and enhancement metadata

    Enhancement Strategy:
        - Detect weak areas (punch < 85%, tone < 70%, word count off)
        - Build targeted enhancement prompt
        - Call LLM with specific improvement instructions
        - Preserve original as fallback
    """
    story_text = state["story_text"]
    framework = state.get("framework", {})
    compliance_data = state.get("compliance_data", {})

    # Get current quality metrics from best version
    best_index = state["best_story_index"]
    best_version = state["story_versions"][best_index]
    quality_metrics = best_version["quality"]

    logger.info(
        "node_enhance_story_start",
        overall_quality=f"{quality_metrics['overall_quality']:.2f}",
        tone=f"{quality_metrics['tone_preservation_score']:.2f}",
        punch=f"{quality_metrics['narrative_punch_score']:.2f}",
    )

    # Save pre-enhancement version for fallback
    state["pre_enhancement_story"] = story_text
    state["pre_enhancement_quality"] = quality_metrics

    # Detect issues and build enhancement strategies
    issues = []
    strategies = []

    # Issue 1: Weak ending (low punch)
    if quality_metrics["narrative_punch_score"] < 0.85:
        issues.append(
            f"Weak ending/climax (punch score: {quality_metrics['narrative_punch_score']:.0%})"
        )
        strategies.append(
            """
WEAK ENDING - Enhance final 2-3 paragraphs:
- Add concrete ACTIONS showing protagonist's power (not just reflection)
- Make antagonist's realization visceral and immediate
- Show the victory through visible events, not internal monologue
- End with a crisp action or image that cements the win
"""
        )

    # Issue 2: Low tone preservation
    if quality_metrics["tone_preservation_score"] < 0.70:
        issues.append(
            f"Insufficient tone markers (tone score: {quality_metrics['tone_preservation_score']:.0%})"
        )
        strategies.append(
            """
LOW TONE - Weave in competence markers throughout:
- Show evidence gathering: "documented", "recorded", "catalogued"
- Show planning: "methodically", "systematically", "calculated each step"
- Show execution: "calmly delivered", "precisely timed", "coldly efficient"
- Avoid mechanical keyword stuffing - integrate naturally into actions
"""
        )

    # Issue 3: Too short
    word_count = best_version["word_count"]
    if word_count < 450:
        issues.append(f"Story too short ({word_count} words, target: 450-600)")
        strategies.append(
            """
TOO SHORT - Expand middle section (preparation phase):
- Add sensory details: sounds, textures, visual cues
- Show strategic planning steps: research, evidence gathering, timing
- Develop the leverage moment: how protagonist gains upper hand
- Target: 450-600 words total
"""
        )

    # Issue 4: Too long
    if word_count > 600:
        issues.append(f"Story too long ({word_count} words, target: 450-600)")
        strategies.append(
            """
TOO LONG - Tighten prose throughout:
- Remove unnecessary adjectives and adverbs
- Use strong action verbs instead of verb phrases
- Cut redundant descriptions
- Compress dialogue to essential exchanges
- Target: 450-600 words total
"""
        )

    # Issue 5: Missing archetype
    if not compliance_data.get("checks", {}).get("archetype_presence", True):
        archetype = framework.get("archetype", "The Ruler")
        issues.append(f"Archetype '{archetype}' not clearly represented")
        strategies.append(
            f"""
MISSING ARCHETYPE - Weave '{archetype}' throughout protagonist's choices:
- Show their core desire/fear driving decisions
- Reveal archetype through REACTIONS to events (not exposition)
- Make their archetype motivation visible in 2-3 key moments
"""
        )

    # If no issues, skip enhancement
    if not issues:
        logger.info("no_enhancement_needed", quality="already_high")
        state["enhancement_applied"] = False
        return state

    # Build enhancement prompt
    archetype = framework.get("archetype", "The Ruler")
    plot = framework.get("plot", "Overcoming the Monster")
    structure = framework.get("structure", "The Cold Open")

    enhancement_prompt = f"""You are a story enhancement specialist. Your job: surgically improve weak areas while preserving strong content.

ORIGINAL STORY (PRESERVE WHAT WORKS):
{story_text}

CURRENT QUALITY ANALYSIS:
- Overall Quality: {quality_metrics['overall_quality']:.0%}
- Tone Preservation: {quality_metrics['tone_preservation_score']:.0%}
- Narrative Punch: {quality_metrics['narrative_punch_score']:.0%}
- Compliance: {quality_metrics['compliance_score']:.0%}

IDENTIFIED ISSUES:
{chr(10).join(f'{i+1}. {issue}' for i, issue in enumerate(issues))}

ENHANCEMENT STRATEGIES:
{chr(10).join(strategies)}

REQUIREMENTS:
1. PRESERVE all strong paragraphs (setup, middle if working well)
2. ENHANCE ONLY the weak areas identified above
3. Maintain first-person perspective throughout
4. Keep framework consistent: {archetype} + {plot} + {structure}
5. Target word count: 450-600 words
6. Output the COMPLETE enhanced story (not just changes)
7. Focus on amplifying impact WITHOUT losing natural flow

Your goal: Take this good story and make it GREAT by fixing only what's weak.
"""

    # Call LLM for enhancement
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0.7,  # Lower temp for focused edits
        max_tokens=1200,
    )

    logger.debug("calling_openai_for_enhancement", model=settings.openai_model)
    response = llm.invoke(enhancement_prompt)
    enhanced_text = response.content.strip()

    # Clean enhanced story
    enhanced_text = clean_story(enhanced_text)

    # Update state with enhanced version
    state["story_text"] = enhanced_text
    state["enhancement_applied"] = True
    state["enhancement_strategies"] = [s.split("-")[0].strip() for s in strategies]

    logger.info(
        "node_enhance_story_complete",
        issues_fixed=len(issues),
        strategies_applied=len(strategies),
        new_word_count=count_words(enhanced_text),
    )

    return state


def validate_enhanced_story_node(state: StoryGenerationState) -> StoryGenerationState:
    """
    Validate the enhanced story and decide whether to use it.

    Compares enhanced version against pre-enhancement version.
    If enhancement degraded quality, falls back to original.

    Args:
        state: Current graph state with enhanced story

    Returns:
        Updated state with enhancement decision
    """
    # If enhancement wasn't applied, skip validation
    if not state.get("enhancement_applied", False):
        logger.info("skipping_enhanced_validation", reason="no_enhancement_applied")
        state["enhancement_improved"] = False
        return state

    enhanced_text = state["story_text"]
    original_text = state["pre_enhancement_story"]
    framework = state.get("framework", {})

    # Validate enhanced version (using same validation as main node)
    enhanced_compliance = story_gen.validate_compliance(enhanced_text, framework)

    enhanced_quality = calculate_quality_metrics(
        story_text=enhanced_text,
        compliance_data=enhanced_compliance,
    )

    # Get pre-enhancement metrics
    original_quality = state["pre_enhancement_quality"]

    # Compare quality
    overall_delta = (
        enhanced_quality["overall_quality"] - original_quality["overall_quality"]
    )
    tone_delta = (
        enhanced_quality["tone_preservation_score"]
        - original_quality["tone_preservation_score"]
    )
    punch_delta = (
        enhanced_quality["narrative_punch_score"]
        - original_quality["narrative_punch_score"]
    )

    logger.info(
        "enhancement_quality_comparison",
        overall_delta=f"{overall_delta:+.2f}",
        tone_delta=f"{tone_delta:+.2f}",
        punch_delta=f"{punch_delta:+.2f}",
        enhanced_overall=f"{enhanced_quality['overall_quality']:.2f}",
        original_overall=f"{original_quality['overall_quality']:.2f}",
    )

    # Decision: Use enhanced if improved OR at least didn't degrade significantly
    if overall_delta >= 0 or overall_delta >= -0.05:  # Allow 5% tolerance
        logger.info("enhancement_accepted", delta=f"{overall_delta:+.2%}")
        state["enhancement_improved"] = True

        # Update story_versions with enhanced version
        enhanced_version: StoryVersion = {
            "text": enhanced_text,
            "word_count": count_words(enhanced_text),
            "compliance": enhanced_compliance,
            "quality": enhanced_quality,
            "retry_count": state["retry_count"],
        }
        state["story_versions"].append(enhanced_version)
        state["quality_scores"].append(enhanced_quality)
        state["best_story_index"] = len(state["story_versions"]) - 1

        # Update validation status
        state["validation_passed"] = enhanced_compliance["passed"]
        state["compliance_data"] = enhanced_compliance
    else:
        logger.warning(
            "enhancement_rejected",
            delta=f"{overall_delta:+.2%}",
            using="original",
        )
        state["enhancement_improved"] = False
        # Restore original story
        state["story_text"] = original_text

    return state


def detect_styles_node(state: StoryGenerationState) -> StoryGenerationState:
    """
    Detect express-as styles for story sections using LLM analysis.

    This node runs AFTER story finalized (quality passed or max retries hit).
    Analyzes emotional tone of each paragraph and maps to Azure TTS styles.

    Non-blocking: If style detection fails, story still proceeds.
    """
    from src.style_detector import detect_story_styles

    logger.info(
        "node_detect_styles_start",
        story_length=len(state.get("story_text", "")),
        has_framework=state.get("framework") is not None,
    )

    story_text = state.get("story_text")
    framework = state.get("framework")

    # Get voice_id from final_story if available
    final_story = state.get("final_story")
    voice_id = None

    if final_story:
        voice_id = final_story.get("voice_id")

    # Fallback: Auto-select voice if not set
    if not voice_id:
        from src.voice_selector import select_voice_profile

        _, voice_id = select_voice_profile(story_text)
        logger.info("voice_auto_selected_for_style_detection", voice_id=voice_id)

    # Detect styles
    try:
        style_map = detect_story_styles(
            story_text,
            voice_id,
            framework,
        )

        if style_map:
            state["style_map"] = style_map

            # Also add to final_story if it exists
            if final_story:
                final_story["style_map"] = style_map

            logger.info(
                "node_detect_styles_complete",
                voice_id=voice_id,
                num_sections=len(style_map.get("sections", [])),
                global_style=style_map.get("global_style"),
            )
        else:
            logger.info(
                "voice_does_not_support_styles",
                voice_id=voice_id,
            )
            state["style_map"] = None

    except Exception as e:
        logger.error(
            "node_detect_styles_failed",
            error=str(e),
            voice_id=voice_id,
        )
        # Non-blocking: Continue without styles
        state["style_map"] = None

    return state
