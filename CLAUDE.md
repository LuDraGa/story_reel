# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Story Narration Reels** - An AI-powered pipeline to generate engaging sub-3-minute audio stories for social media reels (TikTok, Instagram, YouTube Shorts).

**Tech Stack:**
- Python 3.12+ with `uv` for dependency management
- LangChain + OpenAI GPT-4o-mini for story generation
- LangGraph for self-correcting generation workflow
- Azure Cognitive Services TTS (Voice Live API) for audio narration
- Rich + Typer for CLI interface

## Development Commands

### Environment Setup
```bash
# Activate virtual environment
source .venv/bin/activate

# Install/update dependencies (using uv)
uv pip install -e .

# Run commands (without activating venv)
uv run python main.py [command]
```

### Common Operations

**Prompt Management:**
```bash
# Add prompt
uv run python main.py add-prompt --text "..." --source "..." --category "..." --trope "..."

# List prompts
uv run python main.py list-prompts [--unused] [--verbose]

# View/delete prompt
uv run python main.py view-prompt p001
uv run python main.py delete-prompt p011
```

**Story Generation:**
```bash
# Generate from specific prompt
uv run python main.py generate-story --prompt-id p001

# Generate from random unused prompt
uv run python main.py generate-story --random

# Generate with manual prompt entry
uv run python main.py generate-story --manual

# Generate with AI-generated prompt
uv run python main.py generate-story --generate-prompt

# Skip auto-validation (legacy mode)
uv run python main.py generate-story --prompt-id p001 --skip-validation

# List/view stories
uv run python main.py list-stories [--verbose]
uv run python main.py view-story s001
uv run python main.py validate-story s001
```

**Framework Suggestions:**
```bash
# Get framework suggestions for a prompt
uv run python main.py suggest-framework p001

# List all available frameworks
uv run python main.py list-frameworks
```

**Audio Generation:**
```bash
# Generate audio with SSML
uv run python main.py narrate --story-id s001

# Generate audio without SSML (plain text)
uv run python main.py narrate --story-id s001 --no-ssml

# Manual voice override
uv run python main.py narrate --story-id s001 --voice american_male_young

# Preview SSML without generating audio
uv run python main.py preview-ssml s001

# List all audio files
uv run python main.py list-audio
```

## Architecture

### Three-Phase Pipeline

1. **Prompt Management** (`src/prompt_manager.py`)
   - JSON-based prompt storage in `data/prompts.json`
   - Tracks usage state (used/unused)
   - Supports transient prompts (manual/AI-generated, not saved to file)

2. **Story Generation** (`src/story_generator.py`, `src/story_graph.py`)
   - **Framework Synthesis:** Combines Archetypes (12), Plots (7), Structures (4) into 30+ Trope Packs
   - **Self-Correcting Workflow:** LangGraph-based retry loop with quality validation
   - **Master Story Prompt:** Comprehensive prompt template with framework variable injection
   - **Target:** 360-500 words, first-person, 3-5 scenes, audio-optimized
   - Stories saved to `data/stories.json`

3. **Audio Generation** (`src/narrator.py`, `src/ssml_processor.py`)
   - Auto-selects voice based on story tone/content
   - SSML processing for expressiveness (1.2x pace, emphasis, pauses)
   - Azure TTS via Voice Live API
   - Output: WAV files in `output/audio/`

### Core Modules

**Framework System:**
- `framework_selector.py` - Trope pack definitions, component selection logic
- `graph_nodes.py` - LangGraph nodes for generation/validation/feedback
- `story_graph.py` - Orchestrates self-correcting generation workflow
- `quality_scorer.py` - Multi-metric quality scoring (compliance, tone, narrative punch)
- `feedback_builder.py` - Generates actionable feedback for failed validations

**Audio System:**
- `voice_selector.py` - Auto-selects voice profiles based on story analysis
- `ssml_processor.py` - Converts plain text to SSML with prosody/emphasis
- `narrator.py` - Azure TTS client (WebSocket-based)
- `config/voice_profiles.yaml` - Voice definitions (age, gender, accent)
- `config/prosody_profiles.yaml` - SSML prosody settings per story element

**Utilities:**
- `style_detector.py` - Detects narrative tone (tense, nostalgic, etc.)
- `story_processor.py` - Text cleaning, word counting
- `prompt_helpers.py` - Interactive prompt entry, transient prompt creation
- `prompt_generator.py` - AI-powered prompt generation

### LangGraph Workflow

The story generation uses a **self-correcting graph with enhancement** that automatically retries on quality failures and polishes weak areas:

```
initialize → generate → validate
                           ↓
                    [passed? quality?]
                           ↓
         (perfect)      (has issues)      (failed, retries left)
            ↓                ↓                     ↓
       format_final     enhance            build_feedback
            ↓                ↓                     ↓
       detect_styles   validate_enhanced    increment_retry
            ↓                ↓                     ↓
           END          format_final        ← (loop to generate)
                             ↓
                        detect_styles
                             ↓
                            END
```

**Quality Thresholds** (configurable in CLI):
- Overall Quality: ≥90% (default)
- Compliance Score: ≥75% (default)
- Tone Preservation: ≥70% (default)
- Narrative Punch: ≥85% (default)

**Degradation Detection:** If quality drops on retry, workflow rolls back to previous best version.

**Enhancement Node (NEW):** Runs AFTER retry loop when:
- Story passes validation but has quality issues (punch < 85%, tone < 70%)
- Max retries exhausted (last resort polish)
- **Strategy:** Surgically improve weak areas (endings, tone markers, word count) while preserving strong content
- **Result:** ~24% token savings vs additional retries, +1-5% quality improvement

### Configuration

**Environment Variables** (`.env` file):
```bash
OPENAI_API_KEY=sk-...           # For story generation
VOICE_LIVE_ENDPOINT=wss://...   # Azure TTS endpoint
VOICE_LIVE_API_KEY=...          # Azure TTS key
```

**Settings** (`src/config.py`):
- Uses `pydantic-settings` for validation
- Quality thresholds, retry limits, word count targets
- Override via CLI flags (e.g., `--min-quality 0.85`)

### Data Structure

**Prompts** (`data/prompts.json`):
```json
{
  "id": "p001",
  "text": "...",
  "source": "r/ProRevenge",
  "category": "revenge",
  "trope": "Overcoming the Monster",
  "used": false,
  "framework": {...}  // optional
}
```

**Stories** (`data/stories.json`):
```json
{
  "id": "s001",
  "prompt_id": "p001",
  "title": "...",
  "text": "...",
  "word_count": 525,
  "framework": {...},
  "quality_metrics": {...},
  "compliance": {...},
  "voice_id": "en-US-GuyNeural",
  "audio_file": "output/audio/s001_20260112.wav"
}
```

## Narrative Framework

### Valid Tropes (Christopher Booker's 7 Archetypes)
- Overcoming the Monster
- Rags to Riches
- The Quest
- Voyage and Return
- Comedy
- Tragedy
- Rebirth

### Framework Components
- **12 Archetypes:** The Hero, The Everyman, The Rebel, The Lover, etc.
- **7 Basic Plots:** Overcoming the Monster, Rags to Riches, The Quest, etc.
- **4 Audio Structures:** The Cold Open, The Escalation Hook, The Slow Burn, The Puzzle Box
- **30+ Trope Packs:** Pre-configured combinations for specific story types

### Story Requirements
- **Length:** 360-500 words (≤3 minutes audio)
- **Perspective:** First-person or third-person (consistent)
- **Scenes:** 3-5 scenes with clear sound anchors
- **Dialogue:** 2-4 short lines (natural, not theatrical)
- **Sensory Cues:** 3+ sound descriptions (phone buzz, crowd murmur, etc.)
- **Ending:** Final "button" line with emotional payoff
- **Tone:** "Relatable wound → aspirational hero moment → dignified justice"

## Logging

Uses `structlog` for structured logging. Key events:
- `story_generation_started`, `story_generation_complete`
- `validation_passed`, `validation_failed`
- `retry_triggered`, `degradation_detected`
- `quality_threshold_override`

## File Organization

```
story_reels/
├── main.py                   # CLI entry point (Typer app)
├── data/
│   ├── prompts.json          # Prompt database
│   └── stories.json          # Generated stories
├── output/
│   └── audio/                # Generated audio files (WAV)
├── src/
│   ├── prompt_manager.py     # Prompt CRUD
│   ├── story_generator.py    # Story generation (direct)
│   ├── story_graph.py        # LangGraph workflow
│   ├── graph_nodes.py        # Graph node implementations
│   ├── framework_selector.py # Framework synthesis
│   ├── quality_scorer.py     # Quality validation
│   ├── feedback_builder.py   # Feedback generation
│   ├── narrator.py           # Azure TTS client
│   ├── ssml_processor.py     # SSML conversion
│   ├── voice_selector.py     # Voice auto-selection
│   └── ...
├── config/
│   ├── voice_profiles.yaml   # Voice definitions
│   └── prosody_profiles.yaml # SSML prosody settings
└── execution_docs/           # Task tracking and planning
```

## Important Notes

- **Transient Prompts:** Manual/AI-generated prompts are NOT saved to `prompts.json`. Full prompt data is embedded in story metadata.
- **Quality Override:** Use CLI flags (`--min-quality`, `--min-compliance`, etc.) to adjust thresholds per run.
- **Backward Compatibility:** Use `--skip-validation` to bypass LangGraph workflow (legacy direct generation).
- **Audio Regeneration:** Narrate command will prompt for confirmation if audio already exists.
- **SSML Preview:** Use `preview-ssml` to inspect SSML markup before generating audio.

## Advanced Topics

### Prompt Engineering

**XML Tags for LLM Adherence:**
- The Master Story Prompt uses XML tags for semantic structure (`src/story_generator.py:51-227`)
- Critical requirements are wrapped in `<requirement id="..." priority="CRITICAL">` tags
- This improves GPT-4o-mini instruction following from ~0% to ~85% (dialogue compliance)

**TOON Notation (Token Optimization):**
- See `docs/TOON_NOTATION.md` for comprehensive guide on Token-Oriented Object Notation
- TOON can reduce prompt tokens by 30-60% vs JSON/XML for structured data
- Currently NOT implemented (XML tags working well), but available for future optimization
- Best for: uniform arrays of objects, framework data injection, cost-sensitive applications
