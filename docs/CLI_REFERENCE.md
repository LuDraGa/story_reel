# Story Narration Reels - CLI Reference

Complete command-line interface reference for the Story Narration Reels system.

Run the UI:

```bash
streamlit run ui/streamlit_app.py
```

---

## Table of Contents

1. [Prompt Management](#prompt-management)
2. [Story Generation](#story-generation)
3. [Story Management](#story-management)
4. [Audio Generation](#audio-generation)
5. [Framework Tools](#framework-tools)
6. [Quality &amp; Validation](#quality--validation)

---

## Prompt Management

### Add Prompt

Add a new story prompt to the database.

```bash
uv run python main.py add-prompt \
  --text "Your story prompt here..." \
  --source "r/ProRevenge" \
  --category revenge \
  --trope "Overcoming the Monster" \
  --url "https://..."
```

**Options:**

- `--text, -t` (required): Prompt text
- `--source, -s` (required): Source (e.g., r/ProRevenge)
- `--category, -c` (required): Category (revenge, underdog, comeback, etc.)
- `--trope` (required): Christopher Booker archetype
- `--url, -u` (optional): Source URL

### List Prompts

List all prompts or filter by unused.

```bash
# List all prompts
uv run python main.py list-prompts

# List only unused prompts
uv run python main.py list-prompts --unused

# Verbose mode (show full details)
uv run python main.py list-prompts --verbose
```

**Options:**

- `--unused`: Show only unused prompts
- `--verbose, -v`: Show full details

### View Prompt

View detailed information about a specific prompt.

```bash
uv run python main.py view-prompt p001
```

### Delete Prompt

Delete a prompt from the database.

```bash
uv run python main.py delete-prompt p001
```

---

## Story Generation

### Generate Story (4 Modes)

Generate a story with flexible prompt selection.

#### Mode 1: Explicit Prompt ID

```bash
uv run python main.py generate-story --prompt-id p001
```

#### Mode 2: Random Selection

```bash
# Random unused prompt
uv run python main.py generate-story --random

# Short form
uv run python main.py generate-story -r
```

#### Mode 3: Manual Entry (Interactive)

```bash
# Interactive prompt entry
uv run python main.py generate-story --manual

# Short form
uv run python main.py generate-story -m
```

**Interactive Steps:**

1. Enter prompt text (2-3 sentences)
2. Enter category (optional, default: revenge)
3. Review auto-suggested framework
4. Accept or customize framework
5. Story generated with transient ID (`p_manual_001`)

#### Mode 4: AI-Generated Prompt

```bash
# AI generates realistic prompt
uv run python main.py generate-story --generate-prompt

# Short form
uv run python main.py generate-story -g
```

**Advanced Options:**

```bash
# Override max retries (default 5)
uv run python main.py generate-story --random --max-retries 8

# Skip validation loop (old behavior)
uv run python main.py generate-story --prompt-id p001 --skip-validation

# Custom quality thresholds
uv run python main.py generate-story --random \
  --min-quality 0.85 \
  --min-tone 0.65 \
  --min-punch 0.80

# Regenerate existing story
uv run python main.py generate-story --prompt-id p001 --regenerate
```

**Quality Threshold Flags:**

- `--min-quality`: Minimum overall quality (default 0.90)
- `--min-compliance`: Minimum compliance score (default 0.75)
- `--min-tone`: Minimum tone preservation (default 0.70)
- `--min-punch`: Minimum narrative punch (default 0.85)

---

## Story Management

### List Stories

List all generated stories.

```bash
# List all stories
uv run python main.py list-stories

# Verbose mode (show full details)
uv run python main.py list-stories --verbose
```

### View Story

View detailed information about a story.

```bash
uv run python main.py view-story s003
```

### Delete Story

Delete a story from the database.

```bash
uv run python main.py delete-story s003
```

---

## Audio Generation

### Preview SSML

Preview SSML markup for a story (without generating audio).

```bash
uv run python main.py preview-ssml s006
```

**Output:**

- Syntax-highlighted SSML markup
- Validation status
- Character count
- Preview of emphasis tags, pauses, prosody

**Use Case:** Check SSML before generating audio, debug emphasis placement.

### Generate Audio (Narrate)

Generate audio narration from a story.

```bash
# Generate with SSML (default - 1.2x pace, emphasis, pauses)
uv run python main.py narrate --story-id s006

# Generate without SSML (plain text, for comparison)
uv run python main.py narrate --story-id s006 --no-ssml

# Manual voice override
uv run python main.py narrate --story-id s006 --voice american_male_young
```

**Options:**

- `--story-id` (required): Story ID to narrate
- `--voice` (optional): Manual voice profile override
- `--no-ssml`: Disable SSML markup (use plain text)

**SSML Features (when enabled):**

- Base rate: 1.2x (20% faster than normal)
- Emphasis: Strong emphasis on action/emotional words
- Pauses: 300ms paragraph breaks, 600ms dramatic pauses
- Dialogue: +8% pitch, strong emphasis

### List Audio

List all generated audio files.

```bash
uv run python main.py list-audio
```

**Output:**

- Story ID, title, voice profile
- Duration (MM:SS format)
- Audio filename

---

## Framework Tools

### Suggest Framework

Get framework suggestions for a prompt.

```bash
uv run python main.py suggest-framework p001
```

**Output:**

- Top 3 trope pack recommendations with scores
- Recommended framework (archetype, plot, structure, trope pack)
- Required story beats
- Reasoning for suggestions

### List Frameworks

List all available framework components.

```bash
uv run python main.py list-frameworks
```

**Output:**

- 12 Character Archetypes with descriptions
- 7 Basic Plots with descriptions
- 4 Audio Structures with descriptions
- 30 Trope Packs

---

## Quality & Validation

### Validate Story

Validate story compliance and quality.

```bash
uv run python main.py validate-story s006
```

**Output:**

- Compliance score (0-100%)
- Pass/fail status
- Individual check results (word count, dialogue, perspective, etc.)
- Quality metrics (overall, tone, punch)
- Detailed issue list
- Recommendations for improvement

---

## Common Workflows

### End-to-End: Prompt → Story → Audio

```bash
# 1. Generate story with AI prompt
uv run python main.py generate-story --generate-prompt

# 2. Validate quality (optional - done automatically)
uv run python main.py validate-story s006

# 3. Preview SSML (optional)
uv run python main.py preview-ssml s006

# 4. Generate audio with SSML
uv run python main.py narrate --story-id s006
```

### Quality Testing: With vs. Without SSML

```bash
# Generate audio with SSML (default)
uv run python main.py narrate --story-id s006

# Generate audio without SSML (for comparison)
uv run python main.py narrate --story-id s006 --no-ssml

# Compare audio files in output/audio/
```

### Batch Generation

```bash
# Generate 5 stories with random prompts
for i in {1..5}; do
  uv run python main.py generate-story --random
done

# Generate audio for all stories without audio
uv run python main.py list-stories --verbose | \
  grep "Audio: ❌" | \
  awk '{print $3}' | \
  xargs -I {} uv run python main.py narrate --story-id {}
```

### Testing Quality Thresholds

```bash
# Strict quality (harder to pass)
uv run python main.py generate-story --random \
  --min-quality 0.95 --min-tone 0.80

# Relaxed quality (easier to pass)
uv run python main.py generate-story --random \
  --min-quality 0.80 --min-tone 0.60
```

---

## Environment Variables

Required in `.env` file:

```bash
# OpenAI (for story generation)
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini  # or gpt-4o

# Azure TTS (for audio generation)
VOICE_LIVE_ENDPOINT=https://....services.ai.azure.com/
VOICE_LIVE_API_KEY=...

# Optional
STORY_OUTPUT_DIR=output  # Audio output directory
LOG_LEVEL=INFO           # Logging level
```

---

## Tips & Best Practices

### Story Generation

1. **Use Auto-Validation:** Let LangGraph retry until quality thresholds met (default behavior)
2. **Monitor Retries:** Check logs for retry count - if consistently hitting max retries (5), consider lowering thresholds
3. **Transient Prompts:** Manual/AI-generated prompts use `p_manual_XXX` or `p_gen_XXX` IDs and are NOT saved to prompts.json
4. **Framework Metadata:** All stories include framework data in metadata for SSML processing

### Audio Generation

1. **Use SSML by Default:** Provides 1.2x pace and better expressiveness
2. **Preview First:** Use `preview-ssml` to check emphasis placement before generating audio
3. **Compare:** Generate both SSML and non-SSML versions to hear difference
4. **Voice Selection:** Let auto-select choose voice based on story content, or override with `--voice`

### Quality Thresholds

1. **Default Thresholds (Recommended):**

   - Overall Quality: ≥90% (composite score)
   - Compliance: ≥75% (structure checks)
   - Tone Preservation: ≥70% (cold/calculated language)
   - Narrative Punch: ≥85% (strong ending)

2. **Adjustment Guidelines:**

   - Lower thresholds if consistently failing after 5 retries
   - Raise thresholds for higher quality output (more retries, higher cost)
   - Monitor cost: Each retry = 1 OpenAI API call (~$0.01-0.03)

### Debugging

1. **Check Logs:** Structured logging shows quality scores, validation results, retry reasons
2. **Validate Manually:** Use `validate-story` command to see detailed compliance report
3. **Preview SSML:** Use `preview-ssml` to debug emphasis/pause placement
4. **Skip Validation:** Use `--skip-validation` flag to test story generation without quality gates

---

## Command Quick Reference

| Command             | Description         | Example                                                            |
| ------------------- | ------------------- | ------------------------------------------------------------------ |
| `add-prompt`        | Add new prompt      | `--text "..." --source "..." --category revenge`                   |
| `list-prompts`      | List prompts        | `--unused --verbose`                                               |
| `view-prompt`       | View prompt details | `p001`                                                             |
| `delete-prompt`     | Delete prompt       | `p001`                                                             |
| `generate-story`    | Generate story      | `--random` / `--manual` / `--generate-prompt` / `--prompt-id p001` |
| `list-stories`      | List stories        | `--verbose`                                                        |
| `view-story`        | View story details  | `s003`                                                             |
| `delete-story`      | Delete story        | `s003`                                                             |
| `preview-ssml`      | Preview SSML markup | `s006`                                                             |
| `narrate`           | Generate audio      | `--story-id s006` / `--no-ssml` / `--voice american_male_young`    |
| `list-audio`        | List audio files    | (no args)                                                          |
| `suggest-framework` | Suggest framework   | `p001`                                                             |
| `list-frameworks`   | List all frameworks | (no args)                                                          |
| `validate-story`    | Validate story      | `s006`                                                             |

---

## Troubleshooting

### OpenAI API Errors

**Error:** "OpenAI API key not found"
**Solution:** Set `OPENAI_API_KEY` in `.env` file

**Error:** "Rate limit exceeded"
**Solution:** Reduce `max_retries` or wait before generating more stories

### Azure TTS Errors

**Error:** "Voice Live configuration not found"
**Solution:** Set `VOICE_LIVE_ENDPOINT` and `VOICE_LIVE_API_KEY` in `.env`

**Error:** "Speech synthesis canceled"
**Solution:** Check Azure TTS quota, verify credentials, check network connection

### SSML Errors

**Error:** "SSML validation failed"
**Solution:** Use `preview-ssml` to inspect markup, check logs for specific error

**Fallback:** If SSML processing fails, system automatically falls back to plain text

### Quality Threshold Issues

**Issue:** Stories consistently fail quality gates
**Solution:** Lower thresholds with `--min-quality`, `--min-tone`, etc.

**Issue:** Max retries reached (5 attempts)
**Solution:** Increase `--max-retries` or lower quality thresholds

---

**Last Updated:** 2026-01-12
**Version:** 1.0
