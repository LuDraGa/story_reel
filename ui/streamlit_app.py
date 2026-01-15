from pathlib import Path
import sys

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config import settings
from ui.ui_utils import init_page, render_nav


init_page(
    "Story Reels Studio",
    "Three workspaces to test voices, inspect the LangGraph flow, and run end to end generation.",
)
render_nav()

col_a, col_b, col_c = st.columns([1.2, 1, 1])
with col_a:
    st.markdown(
        """
        <div class="app-card">
          <div class="app-chip">Workspace</div>
          <h3>Voice Sandbox</h3>
          <p>Try different voice models, play with express-as styles, and inspect SSML output.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/1_Voice_Sandbox.py", label="Open Voice Sandbox")

with col_b:
    st.markdown(
        """
        <div class="app-card">
          <div class="app-chip">Workflow</div>
          <h3>LangGraph Lab</h3>
          <p>Generate prompts, tune framework inputs, and run the self-correcting graph.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/2_LangGraph_Lab.py", label="Open LangGraph Lab")

with col_c:
    st.markdown(
        """
        <div class="app-card">
          <div class="app-chip">Pipeline</div>
          <h3>Prompt to Audio</h3>
          <p>Go from prompt to story to audio in one guided flow.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/3_Prompt_to_Audio.py", label="Open Prompt to Audio")

st.write("")

status_col, info_col = st.columns([1, 2])
with status_col:
    st.markdown(
        """
        <div class="app-card">
          <h3>Config Status</h3>
        </div>
        """,
        unsafe_allow_html=True,
    )

    openai_ok = bool(settings.openai_api_key)
    azure_ok = bool(settings.voice_live_endpoint and settings.voice_live_api_key)

    st.metric("OpenAI", "Ready" if openai_ok else "Missing")
    st.metric("Azure Voice", "Ready" if azure_ok else "Missing")

with info_col:
    st.markdown(
        """
        <div class="app-card">
          <h3>What is wired in</h3>
          <p>
            This UI reuses the existing framework selector, LangGraph story workflow, SSML processor,
            and Azure narration pipeline. Nothing is stubbed or mocked.
          </p>
          <p>
            If a key is missing, the related actions will surface a clear error.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
