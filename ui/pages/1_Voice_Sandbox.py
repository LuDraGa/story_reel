from pathlib import Path
import sys

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src import narrator
from src.config import settings
from src.ssml_processor import SSMLProcessor
from ui.ui_utils import (
    build_uniform_style_map,
    get_voice_profiles,
    init_page,
    render_nav,
    voice_profile_options,
    wrap_ssml,
)


init_page(
    "Voice Sandbox",
    "Pick a voice, explore express-as styles, and test SSML output before generating audio.",
)
render_nav()

profiles = get_voice_profiles()
voices = profiles.get("voices", {})

left, right = st.columns([1.1, 1])

with left:
    voice_key = st.selectbox(
        "Voice profile",
        voice_profile_options(profiles),
        format_func=lambda key: f"{key} - {voices[key]['description']}",
    )

    voice_data = voices[voice_key]
    voice_id = voice_data["voice_id"]

    st.markdown(
        f"""
        <div class="app-card">
          <div class="app-chip">Voice ID</div>
          <div style="font-weight: 600;">{voice_id}</div>
          <div style="color: var(--muted); margin-top: 0.4rem;">{voice_data['description']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    express_as_styles = voice_data.get("express_as_styles", [])
    supports_express_as = bool(express_as_styles)

    st.write("")
    mode = st.radio(
        "Input mode",
        ["Plain text", "Auto SSML (express-as)", "Custom SSML"],
        horizontal=True,
    )

    default_text = (
        "I kept my voice low as the elevator hummed.\n\n"
        "\"Check the timestamp,\" I said, tapping the screen.\n\n"
        "The door slid open with a soft chime."
    )

    output_dir = Path(settings.story_output_dir) / "audio"

    if mode == "Plain text":
        text = st.text_area("Text", value=default_text, height=200)
        use_auto_ssml = st.checkbox("Add auto pacing and emphasis", value=True)

        if st.button("Generate audio", type="primary"):
            try:
                result = narrator.generate_audio(
                    story_id="voice_test",
                    story_text=text,
                    voice_id=voice_id,
                    output_dir=output_dir,
                    use_ssml=use_auto_ssml,
                )
                st.session_state["voice_audio"] = result
            except Exception as exc:
                st.error(f"Audio generation failed: {exc}")

    elif mode == "Auto SSML (express-as)":
        text = st.text_area("Text", value=default_text, height=200)

        if supports_express_as:
            style = st.selectbox("Express-as style", express_as_styles)
        else:
            style = None
            st.info("This voice does not support express-as styles.")

        show_ssml = st.checkbox("Show SSML preview", value=True)
        style_map = build_uniform_style_map(text, voice_id, style) if style else None

        if show_ssml and text:
            ssml = SSMLProcessor().process_story_to_ssml(
                text,
                voice_id,
                style_map=style_map,
            )
            st.code(ssml, language="xml")

        if st.button("Generate audio", type="primary"):
            try:
                result = narrator.generate_audio(
                    story_id="voice_test",
                    story_text=text,
                    voice_id=voice_id,
                    output_dir=output_dir,
                    use_ssml=True,
                    style_map=style_map,
                )
                st.session_state["voice_audio"] = result
            except Exception as exc:
                st.error(f"Audio generation failed: {exc}")

    else:
        ssml_sample = wrap_ssml(
            "<prosody rate=\"1.1\">The lights buzzed above me.</prosody>",
            voice_id,
        )
        ssml_input = st.text_area("SSML", value=ssml_sample, height=240)
        auto_wrap = st.checkbox("Auto-wrap with speak and voice tags", value=True)

        if st.button("Generate audio", type="primary"):
            try:
                ssml = wrap_ssml(ssml_input, voice_id) if auto_wrap else ssml_input
                result = narrator.generate_audio_from_text(
                    story_id="voice_test",
                    text=ssml,
                    voice_id=voice_id,
                    output_dir=output_dir,
                    input_is_ssml=True,
                )
                st.session_state["voice_audio"] = result
            except Exception as exc:
                st.error(f"Audio generation failed: {exc}")

    if "voice_audio" in st.session_state:
        audio_result = st.session_state["voice_audio"]
        st.success(
            f"Saved: {audio_result['audio_file']} (est. {audio_result['duration_sec']}s)"
        )
        with open(audio_result["audio_file"], "rb") as audio_file:
            st.audio(audio_file.read(), format="audio/wav")

with right:
    st.markdown(
        """
        <div class="app-card">
          <h3>Expressive SSML guide</h3>
          <p>Use these patterns to shape the delivery.</p>
          <div style="margin-top: 0.8rem;">
            <div class="app-chip">Express-as</div>
            <div>Wrap a passage in mstts:express-as to set tone.</div>
          </div>
          <div style="margin-top: 0.8rem;">
            <div class="app-chip">Prosody</div>
            <div>Adjust rate and pitch for tension or calm.</div>
          </div>
          <div style="margin-top: 0.8rem;">
            <div class="app-chip">Breaks</div>
            <div>Use breaks to land reveals or reset pace.</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.code(
        """<mstts:express-as style=\"unfriendly\">
  <prosody rate=\"1.05\" pitch=\"-2%\">
    I let the silence settle.<break time=\"600ms\"/>
    Then I spoke.
  </prosody>
</mstts:express-as>""",
        language="xml",
    )

    st.markdown(
        """
        <div class="app-card">
          <h3>Notes</h3>
          <ul>
            <li>Express-as styles are voice-specific. Aria offers the widest range.</li>
            <li>Custom SSML needs a speak tag. Use auto-wrap if you are drafting.</li>
            <li>Plain text mode can still apply automatic pacing and emphasis.</li>
          </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

if not settings.voice_live_endpoint or not settings.voice_live_api_key:
    st.warning("Azure Voice settings are missing. Add VOICE_LIVE_ENDPOINT and VOICE_LIVE_API_KEY in .env.")
