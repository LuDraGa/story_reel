from pathlib import Path
import sys

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src import narrator
from src.config import settings
from src.framework_selector import FrameworkSelector
from src.prompt_generator import generate_ai_prompt
from src.prompt_helpers import create_transient_prompt
from src.story_generator import generate_story
from src.story_graph import generate_story_with_graph
from ui.ui_utils import (
    build_uniform_style_map,
    get_voice_profiles,
    init_page,
    render_nav,
    voice_profile_options,
)


init_page(
    "Prompt to Audio",
    "Generate a prompt, craft a story, and produce audio from the same workspace.",
)
render_nav()

selector = FrameworkSelector()

if "pipeline_prompt_text" not in st.session_state:
    st.session_state["pipeline_prompt_text"] = ""
if "pipeline_category" not in st.session_state:
    st.session_state["pipeline_category"] = "revenge"
if "pipeline_framework" not in st.session_state:
    st.session_state["pipeline_framework"] = {}
if "pipeline_story" not in st.session_state:
    st.session_state["pipeline_story"] = None
if "pipeline_audio" not in st.session_state:
    st.session_state["pipeline_audio"] = None

st.markdown("## Step 1 - Prompt")

prompt_mode = st.radio(
    "Prompt source",
    ["Manual", "AI generated"],
    horizontal=True,
)

if prompt_mode == "AI generated":
    if st.button("Generate AI prompt"):
        try:
            prompt_data = generate_ai_prompt()
            st.session_state["pipeline_prompt_text"] = prompt_data["text"]
            st.session_state["pipeline_category"] = prompt_data.get("category", "revenge")
            st.session_state["pipeline_framework"] = prompt_data.get("framework", {})
        except Exception as exc:
            st.error(f"Prompt generation failed: {exc}")

st.session_state["pipeline_prompt_text"] = st.text_area(
    "Prompt text",
    value=st.session_state["pipeline_prompt_text"],
    height=140,
)

st.session_state["pipeline_category"] = st.text_input(
    "Category",
    value=st.session_state["pipeline_category"],
)

if st.button("Suggest framework"):
    if st.session_state["pipeline_prompt_text"].strip():
        suggestion = selector.suggest_framework_components(
            st.session_state["pipeline_prompt_text"],
            st.session_state["pipeline_category"],
        )
        st.session_state["pipeline_framework"] = suggestion["recommended_framework"]
    else:
        st.warning("Enter prompt text before requesting a suggestion.")

framework = st.session_state["pipeline_framework"] or None

st.markdown("## Step 2 - Story")
use_graph = st.checkbox("Use LangGraph auto-validation", value=True)
max_retries = st.slider("Max retries", min_value=1, max_value=8, value=5)

if st.button("Generate story", type="primary"):
    if not st.session_state["pipeline_prompt_text"].strip():
        st.warning("Enter a prompt before generating a story.")
    else:
        prompt_data = create_transient_prompt(
            {
                "text": st.session_state["pipeline_prompt_text"],
                "category": st.session_state["pipeline_category"],
                "framework": framework,
            },
            "manual",
        )

        try:
            with st.spinner("Generating story..."):
                if use_graph:
                    story = generate_story_with_graph(
                        prompt_data=prompt_data,
                        framework=framework,
                        max_retries=max_retries,
                    )
                else:
                    story = generate_story(prompt_data, framework=framework)
            st.session_state["pipeline_story"] = story
        except Exception as exc:
            st.error(f"Story generation failed: {exc}")

story = st.session_state.get("pipeline_story")
if story:
    st.text_area("Story", value=story["text"], height=260)
    quality_metrics = story.get("quality_metrics")
    if quality_metrics:
        st.caption(
            f"Word count: {story['word_count']} | "
            f"Quality: {quality_metrics.get('overall_quality', 0):.2f}"
        )
    else:
        st.caption(f"Word count: {story['word_count']}")

st.markdown("## Step 3 - Audio")

profiles = get_voice_profiles()
voices = profiles.get("voices", {})
voice_key = st.selectbox(
    "Voice profile",
    voice_profile_options(profiles),
    format_func=lambda key: f"{key} - {voices[key]['description']}",
)
voice_id = voices[voice_key]["voice_id"]

express_as_styles = voices[voice_key].get("express_as_styles", [])
use_express = st.checkbox("Apply express-as style", value=bool(express_as_styles))
style_choice = None
if use_express and express_as_styles:
    style_choice = st.selectbox("Express-as style", express_as_styles)

use_ssml = st.checkbox("Use auto SSML pacing", value=True)

if st.button("Generate audio", type="primary"):
    if not story:
        st.warning("Generate a story before creating audio.")
    else:
        try:
            style_map = build_uniform_style_map(story["text"], voice_id, style_choice)
            result = narrator.generate_audio(
                story_id=story.get("id", "ui_story"),
                story_text=story["text"],
                voice_id=voice_id,
                output_dir=Path(settings.story_output_dir) / "audio",
                use_ssml=use_ssml,
                framework=framework,
                style_map=style_map,
            )
            st.session_state["pipeline_audio"] = result
        except Exception as exc:
            st.error(f"Audio generation failed: {exc}")

if st.session_state.get("pipeline_audio"):
    audio_result = st.session_state["pipeline_audio"]
    st.success(
        f"Saved: {audio_result['audio_file']} (est. {audio_result['duration_sec']}s)"
    )
    with open(audio_result["audio_file"], "rb") as audio_file:
        st.audio(audio_file.read(), format="audio/wav")

if not settings.openai_api_key:
    st.warning("OpenAI API key is missing. Add OPENAI_API_KEY in .env for story generation.")
if not settings.voice_live_endpoint or not settings.voice_live_api_key:
    st.warning("Azure Voice settings are missing. Add VOICE_LIVE_ENDPOINT and VOICE_LIVE_API_KEY in .env.")
