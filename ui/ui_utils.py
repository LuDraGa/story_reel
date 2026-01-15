from __future__ import annotations

from typing import Dict, List, Optional

import streamlit as st

from src.voice_selector import load_voice_profiles


_BASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=IBM+Plex+Mono:wght@400;600&display=swap');

:root {
  --bg-1: #f4f2ed;
  --bg-2: #e6edf0;
  --ink: #161b21;
  --muted: #4b5a63;
  --card: #ffffff;
  --accent: #225b5a;
  --accent-2: #b36a37;
  --border: #c7d0d4;
  --border-strong: #aab6bc;
  --field: #f8fafb;
  --field-border: #b9c4ca;
}

.stApp {
  background:
    radial-gradient(1200px 700px at 5% 8%, #f8ead8 0%, transparent 60%),
    radial-gradient(900px 520px at 95% 0%, #dff1f0 0%, transparent 55%),
    linear-gradient(180deg, var(--bg-1) 0%, var(--bg-2) 100%);
  color: var(--ink);
  font-family: 'Space Grotesk', 'Segoe UI', sans-serif;
}

#MainMenu, footer, header { visibility: hidden; }

.stMarkdown, .stText, .stCaption {
  color: var(--ink);
}

h1, h2, h3 {
  font-family: 'Space Grotesk', 'Segoe UI', sans-serif;
  letter-spacing: -0.02em;
}

small, .stCaption {
  color: var(--muted);
}

.block-container {
  padding-top: 2.2rem;
  padding-bottom: 4rem;
  max-width: 1200px;
}

.app-hero {
  padding: 1.5rem 1.8rem;
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: 0 12px 32px rgba(14, 21, 25, 0.08);
  animation: fadeUp 0.6s ease both;
}

.app-card {
  padding: 1.2rem 1.3rem;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: 0 10px 24px rgba(14, 21, 25, 0.08);
  animation: fadeUp 0.6s ease both;
}

.app-chip {
  display: inline-block;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  background: rgba(34, 91, 90, 0.12);
  color: var(--accent);
  font-size: 0.75rem;
  margin-right: 0.4rem;
}

div[data-testid="stPageLink"] a {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.4rem 0.85rem;
  border-radius: 999px;
  border: 1px solid var(--border-strong);
  background: rgba(255, 255, 255, 0.92);
  color: var(--ink) !important;
  font-weight: 600;
  text-decoration: none !important;
  transition: all 0.2s ease;
}

div[data-testid="stPageLink"] {
  margin-bottom: 0.6rem;
}

div[data-testid="stPageLink"] a:hover {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff !important;
}

.stButton > button {
  border-radius: 10px;
  border: 1px solid var(--border-strong);
  padding: 0.55rem 1rem;
  font-weight: 600;
  background: #ffffff;
  color: var(--ink);
}

.stButton > button[kind="primary"] {
  background: var(--accent);
  color: #ffffff;
  border: none;
}

.stTextArea textarea, .stTextInput input, .stSelectbox select {
  border-radius: 10px;
  background: var(--field);
  color: var(--ink);
  border: 1px solid var(--field-border);
}

div[data-baseweb="select"] > div {
  border-radius: 10px;
  background: var(--field);
  border: 1px solid var(--field-border);
}

div[data-testid="stTextArea"] label,
div[data-testid="stTextInput"] label,
div[data-testid="stSelectbox"] label,
div[data-testid="stMultiSelect"] label,
div[data-testid="stRadio"] label,
div[data-testid="stCheckbox"] label,
div[data-testid="stSlider"] label {
  color: var(--ink) !important;
  font-weight: 600;
}

.code-preview code, pre {
  font-family: 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace;
}

@keyframes fadeUp {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
"""


def init_page(title: str, subtitle: Optional[str] = None) -> None:
    st.set_page_config(
        page_title=title,
        page_icon="SR",
        layout="wide",
    )
    st.markdown(_BASE_CSS, unsafe_allow_html=True)

    if subtitle:
        st.markdown(
            f"""
            <div class="app-hero">
              <div style="font-size: 1.9rem; font-weight: 700;">{title}</div>
              <div style="color: var(--muted); margin-top: 0.4rem;">{subtitle}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
    else:
        st.markdown(f"# {title}")


def render_nav() -> None:
    cols = st.columns(4, gap="small")
    with cols[0]:
        st.page_link("streamlit_app.py", label="Home")
    with cols[1]:
        st.page_link("pages/1_Voice_Sandbox.py", label="Voice Sandbox")
    with cols[2]:
        st.page_link("pages/2_LangGraph_Lab.py", label="LangGraph Lab")
    with cols[3]:
        st.page_link("pages/3_Prompt_to_Audio.py", label="Prompt to Audio")


def get_voice_profiles() -> Dict:
    return load_voice_profiles()


def voice_profile_options(profiles: Dict) -> List[str]:
    voices = profiles.get("voices", {})
    return sorted(voices.keys())


def build_uniform_style_map(text: str, voice_id: str, style: str) -> Optional[Dict]:
    if not text or not style:
        return None

    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        return None

    sections = [
        {
            "paragraph_index": idx,
            "style": style,
            "reasoning": "manual style",
        }
        for idx, _ in enumerate(paragraphs)
    ]

    return {
        "voice_id": voice_id,
        "global_style": style,
        "sections": sections,
    }


def wrap_ssml(text: str, voice_id: str) -> str:
    stripped = text.strip()
    if stripped.lower().startswith("<speak"):
        return stripped

    return (
        "<speak version=\"1.0\" xmlns=\"http://www.w3.org/2001/10/synthesis\" "
        "xmlns:mstts=\"http://www.w3.org/2001/mstts\" xml:lang=\"en-US\">\n"
        f"<voice name=\"{voice_id}\">\n"
        f"{stripped}\n"
        "</voice>\n"
        "</speak>"
    )
