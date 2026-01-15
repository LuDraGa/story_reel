from pathlib import Path
import sys

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config import settings
from src.framework_selector import FrameworkSelector
from src.prompt_generator import generate_ai_prompt
from src.prompt_helpers import create_transient_prompt
from src.prompt_manager import get_prompt, list_prompts
from src.story_graph import generate_story_with_graph
from ui.ui_utils import init_page, render_nav


init_page(
    "LangGraph Lab",
    "Edit prompt inputs, adjust framework components, and run the self-correcting graph.",
)
render_nav()

selector = FrameworkSelector()

def _safe_index(options, value):
    try:
        return options.index(value)
    except ValueError:
        return 0

if "lab_prompt_text" not in st.session_state:
    st.session_state["lab_prompt_text"] = ""
if "lab_category" not in st.session_state:
    st.session_state["lab_category"] = "revenge"
if "lab_framework" not in st.session_state:
    st.session_state["lab_framework"] = {}
if "lab_story" not in st.session_state:
    st.session_state["lab_story"] = None
if "lab_nodes" not in st.session_state:
    st.session_state["lab_nodes"] = {
        "initialize": "Initialize",
        "generate": "Generate",
        "validate": "Validate",
        "build_feedback": "Build feedback",
        "increment_retry": "Increment retry",
        "enhance": "Enhance",
        "validate_enhanced": "Validate enhanced",
        "format_final": "Format final",
        "detect_styles": "Detect styles",
    }

left, right = st.columns([1.2, 1])

with left:
    st.markdown("## Prompt input")
    source_mode = st.radio(
        "Prompt source",
        ["Manual", "Existing", "AI generated"],
        horizontal=True,
    )

    if source_mode == "Existing":
        prompts = list_prompts(unused_only=False)
        prompt_labels = [f"{p['id']} - {p['text'][:70]}" for p in prompts]
        prompt_ids = [p["id"] for p in prompts]
        if prompt_labels:
            selected_label = st.selectbox("Prompt list", prompt_labels)
            selected_id = prompt_ids[prompt_labels.index(selected_label)]
        else:
            selected_id = None
            st.info("No prompts found in data/prompts.json.")

        if st.button("Load selected prompt") and selected_id:
            prompt_data = get_prompt(selected_id)
            if prompt_data:
                st.session_state["lab_prompt_text"] = prompt_data.get("text", "")
                st.session_state["lab_category"] = prompt_data.get("category", "revenge")
                st.session_state["lab_framework"] = prompt_data.get("framework", {})

    elif source_mode == "AI generated":
        if st.button("Generate AI prompt"):
            try:
                prompt_data = generate_ai_prompt()
                st.session_state["lab_prompt_text"] = prompt_data["text"]
                st.session_state["lab_category"] = prompt_data.get("category", "revenge")
                st.session_state["lab_framework"] = prompt_data.get("framework", {})
            except Exception as exc:
                st.error(f"Prompt generation failed: {exc}")

    st.session_state["lab_prompt_text"] = st.text_area(
        "Prompt text",
        value=st.session_state["lab_prompt_text"],
        height=160,
    )
    st.session_state["lab_category"] = st.text_input(
        "Category",
        value=st.session_state["lab_category"],
    )

    st.markdown("## Framework inputs")
    if st.button("Suggest framework"):
        if st.session_state["lab_prompt_text"].strip():
            suggestion = selector.suggest_framework_components(
                st.session_state["lab_prompt_text"],
                st.session_state["lab_category"],
            )
            st.session_state["lab_framework"] = suggestion["recommended_framework"]
        else:
            st.warning("Enter prompt text before requesting a suggestion.")

    framework = st.session_state["lab_framework"]

    trope_pack_options = selector.get_all_trope_packs()
    archetype_options = selector.get_all_archetypes()
    plot_options = selector.get_all_plots()
    structure_options = selector.get_all_structures()

    trope_pack = st.selectbox(
        "Trope pack",
        trope_pack_options,
        index=_safe_index(
            trope_pack_options,
            framework.get("trope_pack", trope_pack_options[0]),
        ),
    )
    archetype = st.selectbox(
        "Archetype",
        archetype_options,
        index=_safe_index(
            archetype_options,
            framework.get("archetype", archetype_options[0]),
        ),
    )
    plot = st.selectbox(
        "Plot",
        plot_options,
        index=_safe_index(
            plot_options,
            framework.get("plot", plot_options[0]),
        ),
    )
    structure = st.selectbox(
        "Structure",
        structure_options,
        index=_safe_index(
            structure_options,
            framework.get("structure", structure_options[0]),
        ),
    )

    st.session_state["lab_framework"] = {
        "trope_pack": trope_pack,
        "archetype": archetype,
        "plot": plot,
        "structure": structure,
    }

    prompt_mode = st.radio(
        "Story prompt mode",
        ["minimal", "structured"],
        index=0 if settings.story_prompt_mode == "minimal" else 1,
        horizontal=True,
    )
    settings.story_prompt_mode = prompt_mode

    max_retries = st.slider("Max retries", min_value=1, max_value=8, value=5)

    if st.button("Run LangGraph", type="primary"):
        if not st.session_state["lab_prompt_text"].strip():
            st.warning("Enter a prompt before running the graph.")
        else:
            prompt_data = create_transient_prompt(
                {
                    "text": st.session_state["lab_prompt_text"],
                    "category": st.session_state["lab_category"],
                    "framework": st.session_state["lab_framework"],
                },
                "manual",
            )

            try:
                with st.spinner("Running LangGraph..."):
                    story = generate_story_with_graph(
                        prompt_data=prompt_data,
                        framework=st.session_state["lab_framework"] or None,
                        max_retries=max_retries,
                    )
                st.session_state["lab_story"] = story
            except Exception as exc:
                st.error(f"Story generation failed: {exc}")

    if st.session_state["lab_story"]:
        story = st.session_state["lab_story"]
        st.markdown("## Output")
        edited_story = st.text_area("Story", value=story["text"], height=260)
        if st.button("Apply edits"):
            story["text"] = edited_story
            st.session_state["lab_story"] = story

        st.markdown(
            f"Quality score: {story['quality_metrics']['overall_quality']:.2f} | "
            f"Tone: {story['quality_metrics']['tone_preservation_score']:.2f} | "
            f"Punch: {story['quality_metrics']['narrative_punch_score']:.2f}"
        )

        if story.get("compliance"):
            st.markdown(
                f"Compliance: {'PASS' if story['compliance']['passed'] else 'FAIL'}"
            )

with right:
    st.markdown("## Node labels")
    st.caption("Rename these for your workspace view. The core graph stays the same.")

    node_labels = st.session_state["lab_nodes"]
    for key in list(node_labels.keys()):
        node_labels[key] = st.text_input(key, value=node_labels[key])

    flow = " -> ".join(node_labels.values())
    st.code(flow)

    st.markdown("## Graph notes")
    st.markdown(
        """
        - The graph runs generate, validate, enhance, and retry nodes in a fixed order.
        - Framework choices directly shape the system prompt used in generation.
        - If quality drops on retries, the graph keeps the best version.
        """
    )

if not settings.openai_api_key:
    st.warning("OpenAI API key is missing. Add OPENAI_API_KEY in .env to run the graph.")
