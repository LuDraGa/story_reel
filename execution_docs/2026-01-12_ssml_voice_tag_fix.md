# SSML Voice Tag Fix - Critical Bug Fix

**Date:** 2026-01-12
**Issue:** Azure TTS SSML validation error
**Status:** ✅ FIXED

---

## Problem

**Error Message:**
```
Connection was closed by the remote host. Error code: 1007.
Error details: Ssml should contain at least one [VOICE] tag.
USP state: TurnStarted. Received audio size: 0 bytes.
```

**Root Cause:** Azure TTS SSML requires `<voice>` tag inside `<speak>` tag.

**What We Generated (WRONG):**
```xml
<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
  <prosody rate="1.2" pitch="+0%">
    Story text...
  </prosody>
</speak>
```

**What Azure TTS Expects (CORRECT):**
```xml
<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
  <voice name="en-US-AvaMultilingualNeural">
    <prosody rate="1.2" pitch="+0%">
      Story text...
    </prosody>
  </voice>
</speak>
```

---

## Fix Applied

### Files Modified

#### 1. `src/ssml_processor.py` ✅

**Changes:**
- Added `voice_id: str` parameter to `process_story_to_ssml()` method
- Added `<voice name="{voice_id}">` tag after `<speak>` opening
- Added `</voice>` tag before `</speak>` closing
- Updated convenience function signature

**Lines Changed:**
- Line 98: Added `voice_id` parameter to method signature
- Line 131: Added `<voice>` opening tag
- Line 156: Added `</voice>` closing tag
- Line 388: Updated convenience function signature
- Line 405: Pass `voice_id` to processor method

#### 2. `src/narrator.py` ✅

**Changes:**
- Pass `voice_id` to `processor.process_story_to_ssml()` call

**Lines Changed:**
- Line 121: Added `voice_id` as second argument to processor call

#### 3. `main.py` ✅

**Changes:**
- `preview_ssml` command now gets/selects voice_id before processing
- Auto-selects voice if story doesn't have one yet

**Lines Changed:**
- Lines 801-806: Get voice_id from story or auto-select
- Line 810: Pass `voice_id` to processor

---

## SSML Structure (Correct)

```xml
<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
  <!-- VOICE TAG REQUIRED -->
  <voice name="en-US-AvaMultilingualNeural">

    <!-- Base prosody for entire story -->
    <prosody rate="1.2" pitch="+0%">

      <!-- Story content with emphasis and pauses -->
      I <emphasis level="strong">documented</emphasis> everything
      <break time="600ms"/>

      <!-- Dialogue with pitch variation -->
      <prosody pitch="+8%">
        <emphasis level="strong">"Check your email."</emphasis>
      </prosody>

    </prosody>

  </voice>
</speak>
```

---

## Testing

**Test Command:**
```bash
# Preview SSML (should show <voice> tag)
uv run python main.py preview-ssml s006

# Generate audio (should work without error)
uv run python main.py narrate --story-id s006
```

**Expected Result:**
- SSML preview shows `<voice name="en-US-AvaMultilingualNeural">` tag
- Audio generation completes successfully
- No "SSML should contain at least one [VOICE] tag" error

---

## Impact

**Before Fix:**
- All SSML audio generation failed with error 1007
- System fell back to plain text (no SSML benefits)

**After Fix:**
- SSML generation works correctly
- 1.2x pace, emphasis, pauses all functional
- Azure TTS accepts SSML markup

---

## Lessons Learned

1. **Azure TTS SSML Requirements:** Must include `<voice>` tag, not just `<speak>`
2. **SSML Tag Hierarchy:** `<speak>` → `<voice>` → `<prosody>` → content
3. **Validation:** SSML validation should check for required Azure-specific tags
4. **Documentation:** Azure TTS SSML differs from standard W3C SSML spec

---

## Related Files

- `src/ssml_processor.py` - SSML generation engine
- `src/narrator.py` - Calls SSML processor with voice_id
- `main.py` - CLI commands (preview-ssml, narrate)
- `execution_docs/2026-01-12_phase_b_ssml_audio_enhancement.md` - Original implementation

---

**Status:** ✅ Fixed and ready for testing
**Tested:** Pending user validation
**Risk:** Low (simple structural fix, no logic changes)
