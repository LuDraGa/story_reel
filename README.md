# Story Narration Reels - MVP

Generate engaging audio stories from prompts for social media reels (TikTok, Instagram, YouTube Shorts).

## Status

- ✅ **Phase 1:** Prompt Management (COMPLETE)
- ⏳ **Phase 2:** Story Generation (Pending)
- ⏳ **Phase 3:** Audio Generation (Pending)

## Quick Start

```bash
# Activate virtual environment
source .venv/bin/activate

# Or use uv run
uv run python main.py [command]
```

## Phase 1: Prompt Management (✅ COMPLETE)

### Available Commands

```bash
# Add a new prompt
uv run python main.py add-prompt \
  --text "Your prompt here" \
  --source "r/ProRevenge" \
  --category "revenge" \
  --trope "Overcoming the Monster"

# List all prompts
uv run python main.py list-prompts

# List only unused prompts
uv run python main.py list-prompts --unused

# View detailed prompt
uv run python main.py view-prompt p001

# Get random unused prompt
uv run python main.py random-prompt

# Delete unused prompt
uv run python main.py delete-prompt p011
```

### Valid Tropes (Christopher Booker's 7 Archetypes)

- `Overcoming the Monster`
- `Rags to Riches`
- `The Quest`
- `Voyage and Return`
- `Comedy`
- `Tragedy`
- `Rebirth`

### Example: Adding a Prompt

```bash
uv run python main.py add-prompt \
  --text "I caught my partner cheating. Instead of confronting them, I documented everything for 3 months." \
  --source "r/NuclearRevenge" \
  --category "revenge" \
  --trope "Overcoming the Monster" \
  --url "https://reddit.com/r/NuclearRevenge/"
```

## Phase 2: Story Generation (Coming Next)

Commands will include:
- `generate-story --prompt-id p001`
- `list-stories`
- `view-story s001`

## Phase 3: Audio Generation (Coming Later)

Commands will include:
- `narrate --story-id s001`
- `list-audio`

## Project Structure

```
story_narration_reels/
├── data/
│   ├── prompts.json          # 11 prompts ready
│   └── stories.json          # Stories will be saved here
├── output/
│   └── audio/                # Generated audio files
├── src/
│   ├── prompt_manager.py     # ✅ Phase 1
│   ├── story_generator.py    # ⏳ Phase 2
│   └── narrator.py           # ⏳ Phase 3
└── main.py                   # CLI interface
```

## Testing Phase 1

```bash
# Test 1: List existing prompts (should show 10 seed prompts)
uv run python main.py list-prompts

# Test 2: Add a new prompt
uv run python main.py add-prompt \
  --text "Test prompt" \
  --source "Manual" \
  --category "test" \
  --trope "Comedy"

# Test 3: View the new prompt (p011)
uv run python main.py view-prompt p011

# Test 4: List unused prompts (should show 11)
uv run python main.py list-prompts --unused

# Test 5: Get random prompt
uv run python main.py random-prompt
```

## Development

See `execution_docs/2026-01-10_story_narration_mvp.md` for detailed implementation plan.

## Next Steps

Ready to implement **Phase 2: Story Generation**!
