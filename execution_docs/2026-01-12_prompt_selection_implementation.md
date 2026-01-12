# Prompt Selection Enhancement - Implementation Log

**Date:** 2026-01-12
**Feature:** Multi-mode prompt selection with transient prompts
**Status:** ✅ IMPLEMENTATION COMPLETE - Ready for Testing

---

## Summary

Implemented 4 mutually exclusive prompt selection modes for story generation:
1. **--prompt-id p001** - Explicit ID selection (existing, backward compatible)
2. **--random / -r** - Random unused prompt selection
3. **--manual / -m** - Interactive manual prompt entry
4. **--generate-prompt / -g** - AI-generated prompts using OpenAI

Transient prompts (manual/generated) use IDs like `p_manual_001`, `p_gen_001` and are NOT saved to prompts.json. Full prompt data is stored in story metadata.

---

## Files Created

### 1. `src/prompt_generator.py` (220 lines) ✅

**Purpose:** AI prompt generation using OpenAI

**Key Functions:**
- `generate_ai_prompt(trope_pack, category)` - Generate single prompt
- `generate_batch_prompts(count, trope_packs, categories)` - Batch generation

**Features:**
- Uses OpenAI with temperature=0.9 for variety
- Random trope pack selection if not specified
- Auto-suggests framework based on generated text
- Validates and cleans AI responses
- Reddit-style prompt templates (r/ProRevenge, r/NuclearRevenge)

**Example Usage:**
```python
from src.prompt_generator import generate_ai_prompt

prompt_data = generate_ai_prompt()
# Returns: {"text": "...", "category": "revenge", "framework": {...}}
```

---

### 2. `src/prompt_helpers.py` (368 lines) ✅

**Purpose:** Manual entry, transient ID management, prompt utilities

**Key Functions:**
- `get_next_transient_id(prefix)` - Sequential ID generation
- `get_manual_prompt()` - Interactive prompt entry with framework suggestion
- `create_transient_prompt(prompt_data, type)` - Transient prompt object creation
- `display_prompt_summary(prompt)` - Formatted prompt display

**Features:**
- Rich interactive CLI with tables and colors
- Auto-suggests framework based on prompt text
- User can accept or customize framework
- Validates minimum prompt length (20 chars)
- Scans stories.json for existing transient IDs to maintain sequence

**Example Flow:**
```bash
Enter your story prompt: My boss took credit for my work...
Category: revenge

Auto-Suggested Framework:
  Trope Pack: Credit Thief Reversal
  Archetype: The Sage
  Plot: Overcoming the Monster
  Structure: Cold Open

Use this framework? [Y/n]
```

---

### 3. `main.py` - Updated `generate_story` command ✅

**Changes:**
- Made `--prompt-id` optional (was required)
- Added 3 new flags: `--random`, `--manual`, `--generate-prompt`
- Implemented mutually exclusive validation
- Added mode-specific logic for each selection type
- Enhanced story metadata for transient prompts
- Only marks non-transient prompts as used

**New Signature:**
```python
@app.command()
def generate_story(
    # Mutually exclusive modes
    prompt_id: Optional[str] = typer.Option(None, "--prompt-id"),
    random: bool = typer.Option(False, "--random", "-r"),
    manual: bool = typer.Option(False, "--manual", "-m"),
    generate_prompt: bool = typer.Option(False, "--generate-prompt", "-g"),

    # Other options
    max_retries: Optional[int] = typer.Option(None, "--max-retries"),
    skip_validation: bool = typer.Option(False, "--skip-validation"),
    regenerate: bool = typer.Option(False, "--regenerate"),
):
```

---

## Implementation Details

### Transient Prompt Strategy

**ID Format:**
- Manual: `p_manual_001`, `p_manual_002`, ...
- Generated: `p_gen_001`, `p_gen_002`, ...

**Storage:**
- NOT saved to `prompts.json`
- Full data stored in story metadata under `prompt_data` field
- Includes: text, category, source, added_date, framework

**Metadata Example:**
```json
{
  "id": "s010",
  "prompt_id": "p_manual_003",
  "prompt_source": "manual_entry",
  "prompt_data": {
    "text": "User entered prompt text...",
    "category": "revenge",
    "source": "manual_entry",
    "added_date": "2026-01-12",
    "framework": {...}
  },
  "title": "Story Title",
  "text": "..."
}
```

### Mode Selection Logic

**Validation:**
1. Count active modes (sum of boolean flags)
2. If > 1: Error - only one mode allowed
3. If == 0: Error - must specify a mode
4. If == 1: Proceed with selected mode

**Mode 1: Random (`--random`)**
1. Try to get unused prompts first
2. If none available, select from all prompts
3. Use `random.choice()` for selection
4. Display selected prompt info

**Mode 2: Manual (`--manual`)**
1. Call `get_manual_prompt()` for interactive entry
2. If cancelled, exit gracefully
3. Create transient prompt with `p_manual_XXX` ID
4. Display prompt summary

**Mode 3: AI-Generated (`--generate-prompt`)**
1. Call `generate_ai_prompt()` with OpenAI
2. Create transient prompt with `p_gen_XXX` ID
3. Display generated text and framework
4. Handle API errors gracefully

**Mode 4: Explicit ID (`--prompt-id p001`)**
1. Get prompt from prompts.json via prompt_manager
2. Error if not found
3. Use existing framework if available

### Framework Auto-Suggestion

All modes use `FrameworkSelector.suggest_framework_components()`:
- Analyzes prompt text
- Scores trope pack matches
- Returns recommended framework (archetype, plot, structure, trope_pack)
- Provides reasoning for suggestion

---

## Testing Plan

### Test 1: Random Selection ⏳
```bash
uv run python main.py generate-story --random
```
**Expected:**
- Picks random unused prompt (or any if all used)
- Shows selected prompt ID and text
- Generates story successfully
- Story has `prompt_source: "file"`

### Test 2: Manual Entry ⏳
```bash
uv run python main.py generate-story --manual
```
**Expected:**
- Interactive prompts appear
- Framework auto-suggested and shown
- Prompt accepted/customized by user
- Transient ID created: `p_manual_001`
- Story has `prompt_source: "manual_entry"` and `prompt_data`
- Prompt NOT in prompts.json

### Test 3: AI-Generated ⏳
```bash
uv run python main.py generate-story --generate-prompt
```
**Expected:**
- AI generates realistic prompt
- Framework auto-suggested
- Transient ID created: `p_gen_001`
- Story has `prompt_source: "ai_generated"` and `prompt_data`
- Prompt NOT in prompts.json

### Test 4: Explicit ID (Backward Compatibility) ⏳
```bash
uv run python main.py generate-story --prompt-id p001
```
**Expected:**
- Works exactly as before
- Prompt marked as used in prompts.json
- Story has `prompt_source: "file"`

### Test 5: Mutually Exclusive Validation ⏳
```bash
uv run python main.py generate-story --random --manual
```
**Expected:**
- Error message: "Only one mode allowed"
- Lists available modes
- Exits with error code

### Test 6: No Mode Specified ⏳
```bash
uv run python main.py generate-story
```
**Expected:**
- Error message: "Must specify a mode"
- Lists available modes with examples
- Exits with error code

### Test 7: Transient ID Sequencing ⏳
```bash
uv run python main.py generate-story --manual  # Creates p_manual_001
uv run python main.py generate-story --manual  # Creates p_manual_002
uv run python main.py generate-story --generate-prompt  # Creates p_gen_001
```
**Expected:**
- IDs increment correctly
- No collisions
- Sequence maintained across restarts

---

## Usage Examples

### Generate with Random Prompt
```bash
uv run python main.py generate-story --random
```

### Generate with Manual Entry
```bash
uv run python main.py generate-story --manual
# Follow interactive prompts
```

### Generate with AI Prompt
```bash
uv run python main.py generate-story --generate-prompt
```

### Generate with Explicit ID (Existing Behavior)
```bash
uv run python main.py generate-story --prompt-id p005
```

### Override Max Retries
```bash
uv run python main.py generate-story --random --max-retries 5
```

### Skip Validation (Old Behavior)
```bash
uv run python main.py generate-story --manual --skip-validation
```

---

## Integration with LangGraph

All modes work seamlessly with the self-correcting LangGraph workflow:
- Prompt selection happens first
- Prompt object (transient or file-based) passed to `generate_story_with_graph()`
- Validation, retry, anti-degradation work identically
- Quality metrics displayed regardless of prompt source

---

## Backward Compatibility

✅ **Fully Backward Compatible**
- `--prompt-id` still works exactly as before
- Existing scripts/workflows unaffected
- Old stories remain unchanged
- `skip_validation` flag preserved

---

## Error Handling

**Missing OpenAI Key:**
- AI generation shows error message
- Suggests checking .env file
- Exits gracefully

**No Prompts Available (Random Mode):**
- Shows error: "No prompts available"
- Suggests adding prompts first
- Exits gracefully

**Prompt Not Found (Explicit ID):**
- Shows error with prompt ID
- Exits gracefully

**Manual Entry Cancelled:**
- User can cancel by entering short text
- Shows "Prompt entry cancelled"
- Exits gracefully

**Duplicate Mode Flags:**
- Detects multiple modes
- Shows clear error message
- Lists valid options
- Exits gracefully

---

## Logging

**New Log Events:**
- `generating_ai_prompt` - AI generation started
- `ai_prompt_generated` - AI generation succeeded
- `ai_prompt_generation_failed` - AI generation failed
- `transient_id_generated` - New transient ID created
- `manual_prompt_entered` - User completed manual entry
- `transient_prompt_created` - Transient prompt object created
- `transient_prompt_stored_in_story` - Full prompt data saved in story
- `transient_prompt_not_marked_used` - Skipped marking transient as used

---

## Next Steps

1. **Testing** ⏳
   - Run all 7 test cases
   - Verify transient ID sequencing
   - Validate story metadata structure
   - Test error conditions

2. **Documentation** ⏳
   - Update README with new usage examples
   - Add CLI help text improvements
   - Document transient prompt format

3. **Future Enhancements** (Optional)
   - Command to list transient prompts from stories
   - Command to convert transient → permanent
   - Batch AI prompt generation command
   - Custom trope pack selection for AI generation

---

## Success Criteria

✅ **Implementation Complete**
- [x] Created `src/prompt_generator.py`
- [x] Created `src/prompt_helpers.py`
- [x] Updated `main.py` with 4 modes
- [x] Implemented mutually exclusive validation
- [x] Implemented transient prompt strategy
- [x] Added story metadata for transient prompts
- [x] Preserved backward compatibility

⏳ **Testing Pending**
- [ ] Test 1: Random selection
- [ ] Test 2: Manual entry
- [ ] Test 3: AI-generated
- [ ] Test 4: Explicit ID
- [ ] Test 5: Mutually exclusive validation
- [ ] Test 6: No mode specified
- [ ] Test 7: Transient ID sequencing

---

**Status:** ✅ Implementation complete, ready for user testing

**Estimated Testing Time:** 15-20 minutes

**Ready for:** User acceptance testing and validation
