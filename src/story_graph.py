"""
LangGraph story generation workflow with self-correction.

Implements a stateful graph that:
1. Generates stories
2. Validates for compliance and quality
3. Provides feedback on failures
4. Retries with feedback until passing or max retries
5. Detects and rolls back quality degradation
"""

import structlog
from langgraph.graph import StateGraph, END

from src.graph_nodes import (
    StoryGenerationState,
    initialize_state,
    generate_story_node,
    validate_story_node,
    build_feedback_node,
    increment_retry_node,
    format_final_story_node,
    detect_styles_node,
)

logger = structlog.get_logger()


# ============================================================================
# CONDITIONAL ROUTING
# ============================================================================

def should_retry(state: StoryGenerationState) -> str:
    """
    Decide whether to retry generation or finish.

    Routes to:
    - "format_final" if validation passed (success)
    - "format_final" if max retries reached (give up)
    - "build_feedback" if validation failed and retries left (retry)

    Args:
        state: Current graph state

    Returns:
        Next node name to route to
    """
    validation_passed = state.get("validation_passed", False)
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)
    degradation_detected = state.get("degradation_detected", False)

    logger.debug(
        "routing_decision",
        validation_passed=validation_passed,
        retry_count=retry_count,
        max_retries=max_retries,
        degradation_detected=degradation_detected,
    )

    # Success path: validation passed
    if validation_passed:
        logger.info("routing_to_success", retry_count=retry_count)
        return "format_final"

    # Degradation detected: keep previous version and end
    if degradation_detected:
        logger.warning("routing_to_end_after_degradation", retry_count=retry_count)
        return "format_final"

    # Give up path: max retries reached
    if retry_count >= max_retries:
        logger.warning(
            "routing_to_max_retries",
            retry_count=retry_count,
            max_retries=max_retries,
        )
        return "format_final"

    # Retry path: validation failed, retries left
    logger.info("routing_to_retry", retry_count=retry_count, remaining=max_retries - retry_count)
    return "build_feedback"


# ============================================================================
# GRAPH CREATION
# ============================================================================

def create_story_generation_graph() -> StateGraph:
    """
    Create the story generation graph with self-correction loop.

    Graph flow:
    1. initialize → 2. generate → 3. validate
                                      ↓
                                  (passed?)
                                      ↓
              YES ←──────────────────┴────────────────→ NO
               ↓                                        ↓
          6. format_final                      (retries left?)
               ↓                                        ↓
          7. detect_styles (NEW)          YES ←────────┴──────→ NO
               ↓                            ↓                    ↓
              END                      4. build_feedback    6. format_final
                                            ↓                    ↓
                                       5. increment_retry   7. detect_styles
                                            ↓                    ↓
                                       ← (loop to 2. generate)  END

    Returns:
        Compiled LangGraph workflow
    """
    logger.info("creating_story_generation_graph")

    # Define graph with state type
    workflow = StateGraph(StoryGenerationState)

    # Add nodes
    workflow.add_node("initialize", initialize_state)
    workflow.add_node("generate", generate_story_node)
    workflow.add_node("validate", validate_story_node)
    workflow.add_node("build_feedback", build_feedback_node)
    workflow.add_node("increment_retry", increment_retry_node)
    workflow.add_node("format_final", format_final_story_node)
    workflow.add_node("detect_styles", detect_styles_node)  # NEW: Style detection

    # Add edges
    # Linear path: initialize → generate → validate
    workflow.add_edge("initialize", "generate")
    workflow.add_edge("generate", "validate")

    # Conditional routing after validation
    workflow.add_conditional_edges(
        "validate",
        should_retry,
        {
            "format_final": "format_final",      # Success or give up
            "build_feedback": "build_feedback",  # Retry needed
        }
    )

    # Retry loop: build_feedback → increment_retry → generate
    workflow.add_edge("build_feedback", "increment_retry")
    workflow.add_edge("increment_retry", "generate")

    # Style detection after finalization → END
    workflow.add_edge("format_final", "detect_styles")
    workflow.add_edge("detect_styles", END)

    # Set entry point
    workflow.set_entry_point("initialize")

    logger.info("graph_created", nodes=7, entry="initialize")

    # Compile and return
    return workflow.compile()


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def generate_story_with_graph(
    prompt_data: dict,
    framework: dict = None,
    max_retries: int = None,
) -> dict:
    """
    Generate a story using the LangGraph workflow.

    This is the main entry point for story generation with automatic
    validation and retry.

    Args:
        prompt_data: Prompt dictionary from prompts.json
        framework: Framework dict (archetype, plot, structure, trope_pack)
        max_retries: Override default max retries (optional)

    Returns:
        Final story dict with quality metrics and retry info

    Example:
        ```python
        prompt = prompt_manager.get_prompt("p001")
        framework = prompt.get("framework")

        story = generate_story_with_graph(
            prompt_data=prompt,
            framework=framework,
            max_retries=3,
        )

        print(f"Story: {story['id']}")
        print(f"Quality: {story['quality_metrics']['overall_quality']:.2f}")
        print(f"Retries: {story['retry_count']}")
        ```
    """
    from src.config import settings

    logger.info(
        "generate_story_with_graph_started",
        prompt_id=prompt_data.get("id"),
        has_framework=framework is not None,
    )

    # Create graph
    graph = create_story_generation_graph()

    # Prepare initial state
    initial_state: StoryGenerationState = {
        "prompt_data": prompt_data,
        "framework": framework,
        "max_retries": max_retries if max_retries is not None else settings.max_story_retries,
        # Other fields will be initialized by initialize_state node
        "story_text": "",
        "story_metadata": {},
        "compliance_data": None,
        "validation_passed": False,
        "story_versions": [],
        "quality_scores": [],
        "best_story_index": 0,
        "degradation_detected": False,
        "rollback_to_previous": False,
        "retry_count": 0,
        "feedback_history": [],
        "final_story": None,
        "failure_reason": None,
        "style_map": None,  # Will be set by detect_styles_node
    }

    # Run graph
    logger.info("invoking_graph", prompt_id=prompt_data.get("id"))
    result = graph.invoke(initial_state)

    # Extract final story
    final_story = result["final_story"]

    logger.info(
        "generate_story_with_graph_complete",
        prompt_id=prompt_data.get("id"),
        retry_count=result["retry_count"],
        validation_passed=result["validation_passed"],
        quality_score=final_story["quality_metrics"]["overall_quality"],
    )

    return final_story
