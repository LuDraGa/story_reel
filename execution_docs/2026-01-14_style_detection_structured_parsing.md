# Style Detection: Structured Parsing Migration

**Date:** 2026-01-14
**Status:** ✅ Completed

## Problem

Story s024 had JSON parse errors in its `style_map` for paragraphs 0, 6, 7, and 8. Investigation revealed that GPT-4o-mini intermittently wraps JSON responses in markdown code blocks (` ```json ... ``` `), causing `json.loads()` to fail.

**Example failing response:**
```
'```json\n{\n    "style": "angry",\n    "reasoning": "..."\n}\n```'
```

## Root Cause Analysis

**Location:** `src/style_detector.py:analyze_paragraph_emotion()` (lines 106-202)

The function used:
1. Plain text prompt asking for JSON response
2. Manual `json.loads()` parsing
3. No enforcement of JSON format

This resulted in ~36% of LLM responses being wrapped in markdown code blocks, leading to parse failures.

## Solution Implemented

### 1. Pydantic Model Definition (lines 20-33)

```python
class StyleDetectionResponse(BaseModel):
    """Structured response for style detection."""

    style: str = Field(description="The selected emotional style name")
    reasoning: str = Field(
        description="Brief explanation for the style selection (10-15 words)",
        min_length=10,
        max_length=100,
    )
```

### 2. Structured Parsing with OpenAI SDK (lines 145-174)

Replaced manual JSON parsing with OpenAI's structured output API:

```python
# OLD (manual parsing)
response = client.chat.completions.create(...)
result_text = response.choices[0].message.content.strip()
result = json.loads(result_text)  # ❌ Fails on markdown

# NEW (structured parsing)
completion = client.chat.completions.parse(
    model="gpt-4o-mini",
    messages=[...],
    response_format=StyleDetectionResponse,  # ✅ Enforces schema
    temperature=0.3,
    max_tokens=150,
)
parsed_response = completion.choices[0].message.parsed  # ✅ Always valid
```

### 3. Simplified Error Handling (lines 195-202)

Removed JSON-specific error handling since structured parsing guarantees valid output:

```python
# OLD
except json.JSONDecodeError as e:
    # Complex fallback logic
except Exception as e:
    # Generic error

# NEW
except Exception as e:
    logger.error("style_detection_failed", error=str(e), error_type=type(e).__name__)
    return available_styles[0], "Parse error, using default"
```

### 4. Cleanup

- Removed unused `import json`
- Removed markdown stripping workaround (no longer needed)
- Updated logging to use `style_detection_structured_response` event

## Testing

### Test Suite 1: Basic Functionality (8/8 passed)

Comprehensive tests with different emotional tones:
- ✅ Angry confrontation scene
- ✅ Sad nostalgic reflection
- ✅ Professional narration
- ✅ Cold calculated planning
- ✅ Hopeful resolution
- ✅ Terrified panic
- ✅ Limited styles (DavisNeural)
- ✅ Dialogue-heavy scene

**Test file:** `test_structured_parsing.py`

### Test Suite 2: Edge Cases (8/8 passed)

Boundary conditions and error scenarios:
- ✅ Very short paragraph (3 words)
- ✅ Very long paragraph (500+ words)
- ✅ Special characters and unicode (emojis, quotes)
- ✅ No available styles (fallback voices)
- ✅ Single style option
- ✅ All voice profiles validation
- ✅ Framework context handling
- ✅ Reasoning length validation (10-100 chars)

**Test file:** `test_edge_cases.py`

### Test Suite 3: Integration Test (✅ passed)

Full story style detection (s023 "The Reckoning"):
- ✅ 13 paragraphs processed successfully
- ✅ All reasoning within 10-100 character range
- ✅ Valid style assignments from available set
- ✅ Proper fallback for invalid styles ("cold" → "angry")
- ✅ Global style correctly determined

### Real-World Validation: s024 "The Trap"

Re-ran style detection for s024 with structured parsing:

**Results:**
- ✅ All 11 paragraphs parsed successfully (was 4 failures)
- ✅ Zero markdown code block issues (was 36% failure rate)
- ✅ Proper style assignments: 6× "angry", 5× "sad"
- ✅ Validation working: Para 3 tried invalid style "cold", fell back to "angry"

**Before (with JSON parse errors):**
```
Para 0: "JSON parse error, using default"
Para 6: "JSON parse error, using default"
Para 7: "JSON parse error, using default"
Para 8: "JSON parse error, using default"
```

**After (structured parsing):**
```
Para 0: "The tension and betrayal suggest a buildup of anger in the narrative."
Para 6: "The tone conveys cold satisfaction and calculated confrontation."
Para 7: "The tone reflects gratitude and regret, fitting a sad emotional style."
Para 8: "The scene reflects a calm yet melancholic atmosphere, hinting at loss."
```

### Performance Notes

- **Reliability:** 100% success rate (was 64%)
- **No retries needed:** Structured parsing eliminates JSON parse errors
- **Response times:** ~1-2s per paragraph (unchanged)
- **Token usage:** Similar to previous implementation

## Benefits

1. **Reliability:** 0% parse failures (was ~36%)
2. **Type Safety:** Pydantic validation ensures schema compliance
3. **Cleaner Code:** Removed 15+ lines of parsing/error handling
4. **Better Logging:** Structured objects instead of raw text
5. **Future-Proof:** OpenAI's recommended approach for structured output

## Files Modified

- `src/style_detector.py`: Added Pydantic model, migrated to structured parsing
- `data/stories.json`: Updated s024 style_map with corrected data

## Migration Notes

This pattern should be applied to other LLM JSON responses in the codebase:
- `src/story_generator.py` - Story generation response
- `src/quality_scorer.py` - Quality metrics response
- `src/feedback_builder.py` - Feedback generation response

**Recommendation:** Create a `src/models/` directory for reusable Pydantic schemas.
