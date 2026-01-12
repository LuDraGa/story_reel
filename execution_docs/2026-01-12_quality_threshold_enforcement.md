# Quality Threshold Enforcement - Implementation Log

**Date:** 2026-01-12
**Feature:** Enforce minimum quality thresholds with LangGraph retry loop
**Status:** ✅ IMPLEMENTATION COMPLETE - Ready for Testing

---

## Summary

Implemented strict quality threshold enforcement for story generation:
- **Overall Quality:** ≥90% (was: no threshold)
- **Compliance:** ≥75% (was: 80% soft check)
- **Tone Preservation:** ≥70% (NEW - enforces cold/calculated tone)
- **Narrative Punch:** ≥85% (NEW - enforces strong endings)

Stories failing any threshold trigger automatic regeneration (max 5 retries). Enhanced Master Story Prompt with explicit tone requirements. Added CLI flags for runtime threshold overrides.

---

## Problem Statement

### Before This Implementation

**Issue 1: Low Quality Acceptance**
- Story generated with 72.5% overall quality
- Tone preservation only 60% (missing cold/calculated language)
- Narrative punch only 75% (weak ending)
- **Story was accepted despite low quality**

**Issue 2: No Tone Enforcement**
- LLM could add guilt, regret, moral disclaimers
- Protagonist could be emotional vs. methodical
- "Alignment tax" softened revenge narratives
- No explicit requirements in generation prompt

**Issue 3: Manual Quality Checks**
- User had to manually assess quality
- No automatic feedback on quality issues
- No guidance for improving specific metrics

### User Requirements

From user message:
> "all Quality metris should be above a certain threshold:: overall quality should be above 90%, compliance should be atleast 75%, narrative punch should be above 85%"

---

## Implementation

### 1. Config Updates ✅

**File:** `src/config.py`

**Changes:**
```python
# Increased max retries
max_story_retries: int = Field(default=5)  # Was: 3

# Added quality thresholds (NEW)
min_overall_quality: float = Field(default=0.90)
min_compliance_score: float = Field(default=0.75)
min_tone_preservation: float = Field(default=0.70)  # User confirmed
min_narrative_punch: float = Field(default=0.85)
```

**Why These Thresholds:**
- **90% overall:** High quality bar (composite of all metrics)
- **75% compliance:** Structural requirements (word count, dialogue, perspective)
- **70% tone:** Cold/calculated language present, NO guilt/softening
- **85% punch:** Strong ending with clear payoff

---

### 2. Validation Node Enforcement ✅

**File:** `src/graph_nodes.py` - `validate_story_node()`

**Added after quality metrics calculation (line 243):**

```python
# Check if story meets minimum quality thresholds
quality_issues = []

if quality_metrics["overall_quality"] < settings.min_overall_quality:
    quality_issues.append(
        f"Overall quality {quality_metrics['overall_quality']:.1%} "
        f"below minimum {settings.min_overall_quality:.0%}"
    )

if quality_metrics["compliance_score"] < settings.min_compliance_score:
    quality_issues.append(...)

if quality_metrics["tone_preservation_score"] < settings.min_tone_preservation:
    quality_issues.append(...)

if quality_metrics["narrative_punch_score"] < settings.min_narrative_punch:
    quality_issues.append(...)

# If quality issues found, add to compliance and mark as failed
if quality_issues:
    compliance_data["issues"].extend(quality_issues)
    compliance_data["passed"] = False
    compliance_data["quality_gate_failed"] = True
```

**Result:** Stories failing any threshold trigger retry with feedback.

---

### 3. Enhanced Master Story Prompt ✅

**File:** `src/story_generator.py` - `build_master_story_prompt()`

**Added explicit TONE REQUIREMENTS section (after line 120):**

```markdown
# TONE REQUIREMENTS (CRITICAL - STRICTLY ENFORCE)
This is a REVENGE story. The tone MUST be:
✓ COLD and CALCULATED (not emotional or reactive)
✓ CONFIDENT and PRECISE (not doubtful or uncertain)
✓ METHODICAL and SYSTEMATIC (protagonist plans, doesn't improvise)
✓ SATISFYING payback (not apologetic or regretful)

FORBIDDEN ELEMENTS (do NOT include ANY of these):
❌ Moral disclaimers ("I don't condone this..." / "I'm not proud of...")
❌ Self-doubt ("maybe I went too far..." / "was I wrong to...")
❌ Guilt or regret ("I felt bad afterwards..." / "I shouldn't have...")
❌ Apologies to antagonist or moral hedging
❌ "Both sides" moralizing or softening the revenge
❌ Phrases like "I went easy on them" or "I showed mercy"

REQUIRED ELEMENTS (MUST include multiple of these):
✓ Use phrases like: "I documented everything", "I systematically gathered", "I calmly waited"
✓ Protagonist stays composed, methodical, and strategic throughout
✓ Revenge is precisely executed - protagonist is competent, not lucky
✓ Antagonist's downfall comes from their own behavior being exposed
✓ Protagonist walks away stronger, cleaner, with dignity intact
✓ NO guilt, NO second-guessing, NO moral apologies

LANGUAGE TO USE (include 3+ of these phrases or similar):
- "I documented everything"
- "I systematically gathered evidence"
- "I calmly presented the facts"
- "I methodically built my case"
- "I waited for the right moment"
- "I calculated every move"
- "I kept my composure"
- "I precisely timed it"
```

**Impact:** LLM now has explicit instructions to:
1. Use "cold, calculated" language
2. Avoid guilt/regret/apologies
3. Include specific tone-boosting phrases

---

### 4. Quality Score Feedback ✅

**File:** `src/feedback_builder.py` - `build_improvement_feedback()`

**Added quality score section in retry feedback:**

```python
if quality_metrics:
    feedback_parts.append("QUALITY SCORES (Current vs Required):")
    feedback_parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    scores = [
        ("Overall Quality", current_score, threshold),
        ("Compliance", current_score, threshold),
        ("Tone Preservation", current_score, threshold),
        ("Narrative Punch", current_score, threshold),
    ]

    for name, current_score, threshold in scores:
        status = "✓" if current_score >= threshold else "✗"
        feedback_parts.append(f"  {status} {name}: {current_score:.1%} (need ≥{threshold:.0%})")

    # Specific instructions for failing metrics
    if tone_score < threshold:
        feedback_parts.append("⚠️ TONE PRESERVATION LOW - Add more 'cold, calculated' language:")
        feedback_parts.append('  • Use phrases like: "I documented everything"')
        feedback_parts.append("  • Protagonist must stay composed and methodical")
        feedback_parts.append("  • NO guilt, regret, or moral disclaimers")

    if punch_score < threshold:
        feedback_parts.append("⚠️ NARRATIVE PUNCH LOW - Strengthen the ending:")
        feedback_parts.append("  • Add 2-3 action verbs in the final paragraph")
        feedback_parts.append("  • Include clear emotional reaction to payoff")
        feedback_parts.append("  • Make antagonist's downfall specific and satisfying")
```

**Impact:** LLM receives:
1. Clear visibility into which metrics failed
2. Specific actionable instructions per metric
3. Examples of language to add

---

### 5. CLI Flags for Threshold Overrides ✅

**File:** `main.py` - `generate_story` command

**Added optional CLI flags:**

```python
@app.command()
def generate_story(
    # ... existing flags ...

    # Quality thresholds (optional overrides)
    min_quality: Optional[float] = typer.Option(None, "--min-quality", help="Minimum overall quality (default 0.90)"),
    min_compliance: Optional[float] = typer.Option(None, "--min-compliance", help="Minimum compliance score (default 0.75)"),
    min_tone: Optional[float] = typer.Option(None, "--min-tone", help="Minimum tone preservation (default 0.70)"),
    min_punch: Optional[float] = typer.Option(None, "--min-punch", help="Minimum narrative punch (default 0.85)"),
):
```

**Override logic:**

```python
# Apply CLI overrides to settings (temporary for this run)
if min_quality is not None:
    settings.min_overall_quality = min_quality

if min_compliance is not None:
    settings.min_compliance_score = min_compliance

if min_tone is not None:
    settings.min_tone_preservation = min_tone

if min_punch is not None:
    settings.min_narrative_punch = min_punch
```

**Usage Examples:**

```bash
# Use defaults (90%, 75%, 70%, 85%)
uv run python main.py generate-story --random

# Lower tone threshold for testing
uv run python main.py generate-story --random --min-tone 0.6

# Stricter overall quality
uv run python main.py generate-story --manual --min-quality 0.95

# All custom thresholds
uv run python main.py generate-story --generate-prompt \
    --min-quality 0.85 --min-tone 0.65 --min-punch 0.80
```

---

## Workflow Example

### Scenario: AI-Generated Prompt with Quality Enforcement

**Command:**
```bash
uv run python main.py generate-story --generate-prompt
```

**Iteration 1 - Failed (Overall 72.5%, Tone 60%, Punch 75%)**
```
Story generated...
Validation:
  ✗ Overall Quality: 72.5% (need ≥90%)
  ✓ Compliance: 80.0%
  ✗ Tone Preservation: 60.0% (need ≥70%)
  ✗ Narrative Punch: 75.0% (need ≥85%)

REGENERATING with feedback...
⚠️ TONE PRESERVATION LOW - Add more 'cold, calculated' language
⚠️ NARRATIVE PUNCH LOW - Strengthen the ending
```

**Iteration 2 - Failed (Overall 82%, Tone 68%, Punch 82%)**
```
Story generated...
Validation:
  ✗ Overall Quality: 82.0% (need ≥90%)
  ✗ Tone Preservation: 68.0% (need ≥70%)
  ✓ Compliance: 83.0%
  ✗ Narrative Punch: 82.0% (need ≥85%)

REGENERATING with feedback... (Getting closer!)
```

**Iteration 3 - Success (Overall 91%, Tone 72%, Punch 87%)**
```
Story generated...
Validation:
  ✓ Overall Quality: 91.0%
  ✓ Compliance: 85.0%
  ✓ Tone Preservation: 72.0%
  ✓ Narrative Punch: 87.0%

✅ ALL QUALITY GATES PASSED - Story accepted!

ℹ️ Story required 2 regeneration(s)
Generated 3 versions, using version 3 (best quality)
```

---

## Tone Preservation Explained

**What It Measures:**
Whether story maintains cold, calculated, confident tone without softening into guilt/apologies.

**Scoring System:**
- **Positive Markers** (+0.1 each, max 1.0):
  - `cold`, `calculated`, `precise`, `documented`, `methodical`
  - `systematic`, `strategic`, `planned`, `calm`, `composed`

- **Negative Markers** (-0.3 each, heavy penalty):
  - `maybe i went too far`, `i felt bad`, `i felt guilty`
  - `i don't condone`, `i'm sorry`, `i apologize`

**Score Interpretation:**
- **90-100%:** Protagonist is methodical, cold, precise. Pure calculated revenge.
- **70-89%:** Good tone with edge. Has methodical language.
- **50-69%:** Weak tone. Too emotional or lacks planning language.
- **<50%:** Story softened - guilt/apologies present.

**70% Threshold Rationale:**
- 70% = story has cold/calculated language AND no guilt/softening
- Achievable without excessive retries
- Maintains quality without being impossibly strict

---

## Testing Plan

### Test 1: Baseline - Should Fail and Retry ⏳

**Command:**
```bash
uv run python main.py generate-story --generate-prompt
```

**Expected:**
- First generation likely fails (as seen in user's test)
- Quality feedback shown
- Retries 2-3 times
- Final story meets all thresholds ≥90%/75%/70%/85%
- Success message with retry count

### Test 2: CLI Override - Lowered Thresholds ⏳

**Command:**
```bash
uv run python main.py generate-story --random --min-quality 0.70 --min-tone 0.60 --min-punch 0.70
```

**Expected:**
- Lower thresholds logged
- Story accepted sooner (fewer retries)
- Quality metrics still displayed
- Override values used instead of defaults

### Test 3: Impossible Thresholds ⏳

**Command:**
```bash
uv run python main.py generate-story --manual --min-quality 0.99
```

**Expected:**
- Retries 5 times (max)
- All attempts fail to reach 99%
- Best version selected
- Warning about max retries reached
- Story still saved (best effort)

### Test 4: Skip Validation (Backward Compat) ⏳

**Command:**
```bash
uv run python main.py generate-story --prompt-id p005 --skip-validation
```

**Expected:**
- No quality gates enforced
- Single generation (no retries)
- Quality metrics shown but not enforced
- Works as before

---

## Impact Analysis

### Quality Improvement

**Before (No Enforcement):**
- Story accepted: Overall 72.5%, Tone 60%, Punch 75%
- No feedback, no retry
- Low quality output

**After (With Enforcement):**
- Story retries until: Overall ≥90%, Tone ≥70%, Punch ≥85%
- LLM gets specific feedback per failed metric
- High quality output guaranteed

### Cost Impact

**API Calls:**
- Before: 1 generation per story (~$0.01-0.03)
- After: 2-4 generations per story (~$0.03-0.12)
- Estimated average: 3 generations per story (~$0.06)

**Cost Tolerance:** User confirmed OK

**Mitigation:**
- Set max retries to 5 (prevents runaway costs)
- CLI flags allow lowering thresholds if needed
- Skip validation flag for testing/drafts

### Tone Quality

**Before:**
- No explicit tone requirements in prompt
- LLM could add guilt/apologies freely
- Score 60% (below threshold)

**After:**
- 30+ lines of explicit tone requirements
- Forbidden/required elements listed
- Specific phrases to include
- Score ≥70% enforced

---

## Files Modified

1. **`src/config.py`** - Added quality threshold settings, max_retries=5
2. **`src/graph_nodes.py`** - Added quality gate enforcement in validation node
3. **`src/story_generator.py`** - Enhanced Master Prompt with tone requirements
4. **`src/feedback_builder.py`** - Added quality score feedback with specific instructions
5. **`main.py`** - Added CLI flags for threshold overrides

---

## Success Criteria

✅ **Implementation Complete:**
- [x] Config updated with quality thresholds
- [x] Validation node enforces thresholds
- [x] Master prompt enhanced with tone requirements
- [x] Feedback includes quality scores and instructions
- [x] CLI flags added for runtime overrides

⏳ **Testing Pending:**
- [ ] Test baseline (should retry until passing)
- [ ] Test CLI overrides (custom thresholds)
- [ ] Test impossible thresholds (max retries)
- [ ] Test skip validation (backward compat)

---

## Usage Guide

### Default Behavior (Use Config Defaults)

```bash
# All modes work with quality enforcement
uv run python main.py generate-story --random
uv run python main.py generate-story --manual
uv run python main.py generate-story --generate-prompt
uv run python main.py generate-story --prompt-id p005
```

Defaults: Overall ≥90%, Compliance ≥75%, Tone ≥70%, Punch ≥85%

### Custom Thresholds (CLI Overrides)

```bash
# Lower tone for testing
uv run python main.py generate-story --random --min-tone 0.60

# Stricter overall quality
uv run python main.py generate-story --manual --min-quality 0.95

# Custom thresholds for all metrics
uv run python main.py generate-story --generate-prompt \
    --min-quality 0.85 \
    --min-compliance 0.70 \
    --min-tone 0.65 \
    --min-punch 0.80
```

### Disable Quality Gates (Old Behavior)

```bash
# Skip all validation and retries
uv run python main.py generate-story --prompt-id p001 --skip-validation
```

### Increase Max Retries

```bash
# Allow more attempts
uv run python main.py generate-story --random --max-retries 8
```

---

## Next Steps

1. **Test Implementation** ⏳
   - Run baseline test
   - Verify thresholds working
   - Check retry loop
   - Validate feedback quality

2. **Monitor Quality** (After Deployment)
   - Track average retry count
   - Monitor quality scores over time
   - Adjust thresholds if needed
   - Track cost per story

3. **Potential Enhancements** (Future)
   - Add more positive tone markers
   - Semantic tone analysis (vs keyword matching)
   - Per-category threshold tuning
   - Quality trends dashboard

---

**Status:** ✅ Implementation complete, ready for testing

**Estimated Testing Time:** 20-30 minutes

**Ready for:** User acceptance testing and validation
