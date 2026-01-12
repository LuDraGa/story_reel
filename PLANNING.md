# Story Narration Reels - Planning Document

**Created:** 2026-01-10
**Status:** Planning
**Target Audio Length:** 3-4 minutes (~600-800 words)

---

## Overview

A self-contained system to create engaging short-form story reels with AI-generated narratives and voice synthesis, designed for platforms like TikTok, Instagram Reels, YouTube Shorts.

---

## Project Structure

```
story_narration_reels/
├── PLANNING.md                          # This file
├── README.md                            # User guide & quick start
│
├── config/
│   ├── voice_profiles.yaml              # Voice selection mappings
│   ├── story_settings.yaml              # Length, style preferences
│   └── llm_config.yaml                  # API keys, model settings
│
├── sources/
│   ├── prompt_sources.md                # Curated sources for prompts
│   └── integration_helpers.md           # Reddit API, scraping guides
│
├── data/
│   ├── prompts/
│   │   ├── raw_prompts.json             # Manual input prompts
│   │   ├── used_prompts.json            # Usage tracking
│   │   └── metadata.json                # Prompt metadata (source, date)
│   └── stories/
│       ├── raw_stories.json             # Manual input stories
│       ├── generated_stories.json       # LLM-generated stories
│       └── metadata.json                # Story metadata (prompt_id, voice, date)
│
├── output/
│   ├── audio/                           # Generated .wav/.mp3 files
│   │   └── [story_id]_[timestamp].wav
│   └── transcripts/                     # Text versions with metadata
│       └── [story_id]_transcript.json
│
├── src/
│   ├── __init__.py
│   ├── prompt_generator.py              # Generate new prompts via LLM
│   ├── story_generator.py               # Generate stories from prompts
│   ├── story_processor.py               # Clean stories (remove "let's call her")
│   ├── voice_selector.py                # Analyze story → suggest voices
│   ├── narrator.py                      # Voice Live TTS integration
│   └── utils.py                         # De-dupe, storage, helpers
│
├── main.py                              # CLI interface
└── requirements.txt                     # Python dependencies

VVImp NOTE: Obviously the uv,env, and other files for this should also be in this dir.
```

## Core Features

### 1. Prompt Management

- **Manual Input:** Copy/paste prompts from Reddit, Twitter, etc.
- **Auto-Generation:** LLM creates unique writing prompts
- **De-duplication:** Hash-based checking to prevent repeats
- **Source Tracking:** Record where each prompt came from
- **Usage Tracking:** Mark prompts as used, track generation date

### 2. Story Generation

- **From Prompt:** LLM generates 600-800 word story
- **Manual Input:** Accept pre-written stories
- **Processing Rules:**
  - Remove "let's call her/him [Name]" patterns
  - Replace real names with generic descriptors (the woman, the detective, etc.)
  - Ensure engaging narrative flow
  - Allow cliffhangers (but not overdone)
  - First or third person perspective
- **Quality Control:** Length validation, coherence check

### 3. Voice Selection (Interactive)

- **Automatic Analysis:** Extract demographic cues from story
  - Gender (pronouns, character names)
  - Age (young adult, middle-aged, elderly)
  - Accent/Region (American, British, Spanish-English, etc.)
  - Tone (dramatic, casual, suspenseful)
- **Suggestion System:** If insufficient details detected:
  ```
  Story lacks clear gender cues. Suggested voices:
  1. [American Female, Young Adult] - Fits neutral/ambiguous narrator (60% confidence)
  2. [American Male, Middle-Aged] - Good for general storytelling (55% confidence)
  3. [British Female, Young Adult] - Adds stylistic flair (40% confidence)
  ```
- **User Override:** Allow manual voice selection and tweaking
- **Voice Profiles:** Map to Voice Live API voice IDs

### 4. Narration Generation

- **Integration:** Reuse `application/comms/voice_live_client.py` patterns
- **Voice Live TTS:** Convert story text to speech
- **Output Formats:** WAV (primary), MP3 (optional)
- **Metadata Storage:** Track voice used, generation timestamp, audio duration

---

## Data Schemas

### Prompt Schema (`data/prompts/raw_prompts.json`)

```json
{
  "prompts": [
    {
      "id": "uuid-v4",
      "text": "You wake up with a superpower...",
      "source": "r/WritingPrompts",
      "source_url": "https://reddit.com/...",
      "added_date": "2026-01-10T10:30:00Z",
      "used": false,
      "used_date": null,
      "story_ids": []
    }
  ]
}
```

### Story Schema (`data/stories/generated_stories.json`)

```json
{
  "stories": [
    {
      "id": "uuid-v4",
      "prompt_id": "uuid-v4",
      "title": "The Last Train",
      "text": "Full story text...",
      "word_count": 720,
      "perspective": "first_person",
      "generated_date": "2026-01-10T11:00:00Z",
      "voice_profile": {
        "selected": "american_female_young",
        "voice_id": "en-US-AvaMultilingualNeural",
        "suggestions": [...],
        "manual_override": false
      },
      "audio_file": "output/audio/story_uuid_20260110.wav",
      "audio_duration_sec": 210
    }
  ]
}
```

### Voice Profile Schema (`config/voice_profiles.yaml`)

```yaml
voices:
  american_female_young:
    voice_id: 'en-US-AvaMultilingualNeural'
    gender: female
    age: young_adult
    accent: american
    description: 'Energetic, clear American female'
    use_cases: ['general', 'contemporary', 'casual']

  american_male_middle:
    voice_id: 'en-US-AndrewMultilingualNeural'
    gender: male
    age: middle_aged
    accent: american
    description: 'Authoritative, warm American male'
    use_cases: ['dramatic', 'serious', 'professional']

  british_female_young:
    voice_id: 'en-GB-SoniaNeural'
    gender: female
    age: young_adult
    accent: british
    description: 'Sophisticated British female'
    use_cases: ['literary', 'mystery', 'elegant']

  spanish_english_male:
    voice_id: 'en-US-GuyNeural' # Adjust to actual Spanish-English voice
    gender: male
    age: adult
    accent: spanish_english
    description: 'Spanish-accented English male'
    use_cases: ['diverse', 'cultural', 'unique']
```

---

## CLI Interface

### Main Commands

```bash
# 1. Create new prompt (auto-generate)
python main.py create-prompt
# Prompts:
#   - Generate a unique writing prompt? [Y/n]
#   - (Generates prompt, saves to data/prompts/raw_prompts.json)

# 2. Add prompt manually
python main.py add-prompt --text "Your prompt here" --source "r/WritingPrompts"
# Prompts:
#   - Source URL (optional):
#   - (Saves with metadata)

# 3. Create story from prompt
python main.py create-story --prompt-id <uuid>
# Or interactively:
python main.py create-story
# Prompts:
#   - Select from unused prompts (displays list)
#   - Or enter new prompt text
#   - Generate story? [Y/n]

# 4. Add story manually
python main.py add-story --file story.txt --prompt-id <uuid>
# Prompts:
#   - Perspective [first_person/third_person]:
#   - (Processes and saves)

# 5. Generate narration (interactive voice selection)
python main.py narrate --story-id <uuid>
# Prompts:
#   - Analyzing story for voice cues...
#   - Detected: [Gender: ambiguous, Age: young_adult, Accent: none]
#   - Suggested voices:
#       1. American Female, Young Adult (60% fit) - Neutral, engaging
#       2. American Male, Middle-Aged (55% fit) - Authoritative
#       3. British Female, Young Adult (40% fit) - Adds flair
#   - Select voice [1-3] or enter custom voice_id:
#   - (Generates audio, saves to output/audio/)

# 6. Full pipeline (prompt → story → audio)
python main.py generate-reel
# Interactive prompts through entire flow

# 7. List unused prompts
python main.py list-prompts --unused

# 8. List stories
python main.py list-stories --no-audio
```

---

## Voice Selection Logic

### Analysis Steps

1. **Gender Detection:**

   - Search for pronouns: he/him, she/her, they/them
   - Character name analysis (if any)
   - Narrator perspective cues

2. **Age Detection:**

   - Vocabulary complexity
   - References (modern slang vs. formal)
   - Character age mentions

3. **Accent/Region Detection:**

   - Setting clues (London, Texas, etc.)
   - Dialogue patterns
   - Cultural references

4. **Tone Detection:**

   - Genre (horror, romance, sci-fi)
   - Pacing (fast-paced, contemplative)
   - Emotional weight

### Confidence Scoring

```python
# Example output
{
  "analysis": {
    "gender": {"detected": "female", "confidence": 0.75},
    "age": {"detected": "young_adult", "confidence": 0.60},
    "accent": {"detected": "american", "confidence": 0.50},
    "tone": {"detected": "suspenseful", "confidence": 0.80}
  },
  "suggestions": [
    {
      "voice_id": "american_female_young",
      "fit_score": 0.70,
      "reasoning": "Strong gender match, good age fit, neutral accent works for ambiguous setting"
    },
    {
      "voice_id": "american_female_middle",
      "fit_score": 0.65,
      "reasoning": "Gender match, slightly older voice adds gravitas to suspenseful tone"
    },
    {
      "voice_id": "british_female_young",
      "fit_score": 0.55,
      "reasoning": "Gender and age match, British accent adds stylistic variety"
    }
  ]
}
```

### User Tweaking Options

```bash
# During narrate command:
> Select voice [1-3], or:
>   [c] Customize voice parameters
>   [l] List all available voices
>   [m] Manual voice_id entry

# If 'c' selected:
> Adjust parameters for 'american_female_young':
>   Speed [0.8-1.2, default 1.0]: 1.1
>   Pitch [0.8-1.2, default 1.0]: 0.95
>   Style [casual/dramatic/calm]: dramatic
```

---

## Story Processing Rules

### Auto-Cleaning Patterns

1. **Remove "Let's call" phrases:**

   - `Let's call him John` → Remove, use "he" or "the man"
   - `We'll call her Sarah` → Remove, use "she" or "the woman"

2. **Generic Name Replacement:**

   - Real names → Context-based descriptors
   - `John walked...` → `The detective walked...` (if context supports)
   - `Sarah laughed...` → `She laughed...`

3. **Length Control:**

   - Target: 600-800 words (3-4 min at ~200 wpm)
   - Trim excessive descriptions if >900 words
   - Warn if <500 words (too short for reel)

4. **Cliffhanger Check:**

   - Detect unresolved endings (questions, "and then...", etc.)
   - Ensure no more than 1 major cliffhanger per story
   - Flag for user review if excessive

---

## Prompt Sources

### Primary Sources (Manual Copy/Paste - Phase 1)

1. **Reddit Subreddits:**

   - r/WritingPrompts (weekly top posts)
   - r/shortstories
   - r/nosleep (horror/suspense)
   - r/HFY (sci-fi/fantasy)
   - r/SimplePrompts

2. **Twitter/X:**

   - #writingprompts hashtag
   - @writing_prompts account
   - Writing communities

3. **Writing Websites:**

   - Reedsy prompts (weekly)
   - Writers Digest prompts
   - Creative Writing Prompts blog

4. **Other:**

   - Story cubes/generators (manual selection)
   - News headlines (creative twists)

### Future Integration (Phase 2)

- Reddit API (PRAW) for auto-fetching top posts
- RSS feeds from writing sites
- Scheduled scraping scripts

**Details:** See `sources/prompt_sources.md` and `sources/integration_helpers.md`

---

## Technical Integration

### Voice Live TTS Integration

**Reference:** `application/comms/voice_live_client.py`

**Approach:**

1. Extract Voice Live WebSocket client patterns
2. Create standalone `narrator.py` module
3. Reuse authentication and connection logic
4. Map voice profiles to Voice Live API voice IDs

**Key Considerations:**

- Use same Azure credentials (Key Vault or env vars)
- Handle WebSocket errors gracefully
- Support streaming if needed (future)
- Save raw audio output (WAV format)

**Config Reuse:**

```python
# In src/narrator.py
from pathlib import Path
import sys

# Import Voice Live client patterns
sys.path.append(str(Path(__file__).parent.parent.parent / "application"))
from comms.voice_live_client import VoiceLiveClient  # Or extract needed parts
```

---

## LLM Configuration

### Supported Providers

- OpenAI (GPT-4, GPT-3.5-turbo)
- Anthropic (Claude 3.5 Sonnet, Haiku)
- Azure OpenAI (if already configured)

### Configuration (`config/llm_config.yaml`)

```yaml
llm:
  provider: 'openai' # openai | anthropic | azure_openai
  model: 'gpt-4'
  api_key_source: 'env' # env | key_vault
  api_key_env_var: 'OPENAI_API_KEY'

  # Generation parameters
  temperature: 0.8
  max_tokens: 1000

  # Prompts
  story_generation_prompt: |
    You are a creative short story writer. Generate an engaging {perspective} story
    based on this prompt, targeting 600-800 words. Make it suitable for audio narration
    (3-4 minutes). Avoid using "let's call her/him [name]" or real proper names.
    Use generic descriptors or pronouns. Create vivid scenes and allow for cliffhangers
    if natural, but don't overdo it.

    Prompt: {prompt_text}

    Story:

  prompt_generation_prompt: |
    Generate a unique, engaging writing prompt for a short story (600-800 words).
    The prompt should inspire mystery, drama, sci-fi, or suspense. Be creative and
    specific enough to guide a story, but open-ended for interpretation.

    Prompt:
```

---

## De-duplication Strategy

### Prompt De-duplication

1. **Hash-Based:**

   - Normalize text (lowercase, trim whitespace)
   - Generate SHA-256 hash
   - Check against `used_prompts.json` hashes

2. **Semantic (Phase 2):**

   - Embedding similarity (OpenAI embeddings)
   - Threshold: >90% similarity = duplicate

### Story De-duplication

1. **By Prompt ID:** Track which prompts generated which stories
2. **Content Hash:** Prevent accidental re-generation of same story

---

## Workflow Examples

### Example 1: Full Auto-Generation

```bash
$ python main.py generate-reel

> Generating new writing prompt...
> Prompt: "A time traveler discovers their actions didn't change history—they created it."
> Save this prompt? [Y/n]: y
> Prompt saved (ID: abc123)

> Generating story from prompt...
> Story generated (780 words, first person)
> Title: "The Loop"
> Preview: "I stepped out of the pod, expecting to see..."
> Save story? [Y/n]: y
> Story saved (ID: def456)

> Analyzing story for voice selection...
> Detected: Gender: male (0.85), Age: young_adult (0.70), Accent: american (0.60)
> Suggested voices:
>   1. American Male, Young Adult (85% fit) - Strong gender/age match
>   2. American Male, Middle-Aged (70% fit) - Adds maturity
>   3. British Male, Young Adult (65% fit) - Stylistic variation
> Select voice [1-3]: 1

> Generating audio with 'American Male, Young Adult'...
> Audio saved: output/audio/def456_20260110_103045.wav
> Duration: 3:42
> Done! 🎙️
```

### Example 2: Manual Prompt, Custom Voice

```bash
$ python main.py add-prompt --text "The last library on Earth is powered by forgotten memories" --source "Custom"
> Prompt saved (ID: xyz789)

$ python main.py create-story --prompt-id xyz789
> Generating story...
> Story saved (ID: ghi012)

$ python main.py narrate --story-id ghi012
> Analyzing story...
> Detected: Gender: ambiguous (0.40), Age: adult (0.55), Accent: none (0.30)
> Low confidence detected. Suggested voices:
>   1. American Female, Young Adult (50% fit) - Neutral choice
>   2. British Female, Middle-Aged (48% fit) - Literary tone
>   3. American Male, Middle-Aged (47% fit) - Authoritative
> Select voice [1-3] or [c] customize: c

> Select base voice [1-3]: 2
> Adjust parameters for 'British Female, Middle-Aged':
>   Speed [0.8-1.2]: 0.95
>   Pitch [0.8-1.2]: 1.0
>   Style [casual/dramatic/calm]: calm

> Generating audio...
> Done!
```

---

## Phase Plan

### Phase 1: Core Functionality (Week 1)

- ✅ Project structure setup
- ⬜ Data schemas and storage (JSON)
- ⬜ CLI interface (`main.py`)
- ⬜ Manual prompt/story input
- ⬜ Basic voice selection (manual)
- ⬜ Voice Live TTS integration
- ⬜ Basic de-duplication (hash-based)

### Phase 2: Intelligence (Week 2)

- ⬜ LLM prompt generation
- ⬜ LLM story generation
- ⬜ Story processing (auto-clean names)
- ⬜ Voice analysis and suggestions
- ⬜ Confidence scoring for voice selection

### Phase 3: Automation (Week 3+)

- ⬜ Reddit API integration (PRAW)
- ⬜ Automated prompt sourcing (weekly top posts)
- ⬜ Semantic de-duplication (embeddings)
- ⬜ Batch processing
- ⬜ Quality metrics (engagement prediction)

---

## Success Metrics

- **Prompt Quality:** 90% of generated prompts are unique and engaging
- **Story Quality:** 80% of stories require no manual editing
- **Voice Accuracy:** 70% of auto-suggestions accepted without tweaking
- **Audio Quality:** 95% of audio outputs are usable without re-generation
- **Efficiency:** Full reel generation (prompt → audio) in <5 minutes

---

## Open Questions

1. **LLM Provider:** OpenAI or Anthropic? (Requires API key decision)
2. **Voice Live Access:** Existing Azure credentials sufficient?
3. **Storage:** JSON files OK for MVP, or prefer SQLite/database?
4. **Audio Format:** WAV only, or also export MP3?
5. **Prompt Seeding:** Need initial 40-50 prompts provided, or start with LLM generation?

---

## Next Steps

1. ✅ Review and approve this plan
2. Create `README.md` with quick start guide
3. Set up project structure (dirs, config files)
4. Implement Phase 1 core functionality
5. Test with sample prompt → story → audio workflow
6. Iterate based on results

---

**Status:** Awaiting approval to proceed with implementation.
