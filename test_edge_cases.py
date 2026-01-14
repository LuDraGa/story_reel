#!/usr/bin/env python3
"""
Edge case testing for structured parsing.
Tests error scenarios, validation, and boundary conditions.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.style_detector import analyze_paragraph_emotion, get_available_styles


def test_edge_case(test_name: str, test_fn):
    """Run a single edge case test."""
    print(f"\n{'=' * 80}")
    print(f"TEST: {test_name}")
    print(f"{'=' * 80}")

    try:
        result = test_fn()
        if result:
            print(f"✓ PASS")
            return True
        else:
            print(f"✗ FAIL")
            return False
    except Exception as e:
        print(f"✗ EXCEPTION: {type(e).__name__}: {e}")
        return False


def test_very_short_paragraph():
    """Test with minimal text."""
    print("Testing very short paragraph (3 words)...")
    style, reasoning = analyze_paragraph_emotion(
        paragraph="I hate this.",
        paragraph_index=0,
        available_styles=["angry", "sad"],
    )

    assert style in ["angry", "sad"]
    assert len(reasoning) >= 10
    print(f"  Style: {style}")
    print(f"  Reasoning: {reasoning}")
    return True


def test_very_long_paragraph():
    """Test with very long text."""
    print("Testing very long paragraph (500+ words)...")

    # Generate a long paragraph
    long_text = " ".join([
        "The situation had escalated beyond what anyone could have predicted."
        "Every day brought new challenges and complications that tested our resolve."
        "We had to remain focused on the ultimate goal despite the obstacles."
    ] * 50)  # ~500 words

    style, reasoning = analyze_paragraph_emotion(
        paragraph=long_text,
        paragraph_index=0,
        available_styles=["narration-professional", "chat"],
    )

    assert style in ["narration-professional", "chat"]
    assert len(reasoning) >= 10
    print(f"  Style: {style}")
    print(f"  Reasoning length: {len(reasoning)} chars")
    return True


def test_special_characters():
    """Test with special characters and unicode."""
    print("Testing special characters and unicode...")
    style, reasoning = analyze_paragraph_emotion(
        paragraph="She said, 'I'm done—completely finished!' with tears in her eyes. The café's ambiance felt heavy, oppressive. 🥺",
        paragraph_index=0,
        available_styles=["sad", "angry", "empathetic"],
    )

    assert style in ["sad", "angry", "empathetic"]
    print(f"  Style: {style}")
    print(f"  Reasoning: {reasoning}")
    return True


def test_no_available_styles():
    """Test with voice that has no styles."""
    print("Testing voice with no available styles...")
    style, reasoning = analyze_paragraph_emotion(
        paragraph="This is a test paragraph.",
        paragraph_index=0,
        available_styles=[],
    )

    assert style is None
    assert "does not support" in reasoning
    print(f"  Style: {style}")
    print(f"  Reasoning: {reasoning}")
    return True


def test_single_style_option():
    """Test with only one style available."""
    print("Testing with single style option...")
    style, reasoning = analyze_paragraph_emotion(
        paragraph="The room was silent. Nobody knew what to say after what had just happened.",
        paragraph_index=0,
        available_styles=["narration-professional"],
    )

    assert style == "narration-professional"
    print(f"  Style: {style}")
    print(f"  Reasoning: {reasoning}")
    return True


def test_all_voice_profiles():
    """Test that all voice profiles have correct styles."""
    print("Testing all voice profiles...")

    voices = [
        "en-US-AriaNeural",
        "en-US-DavisNeural",
        "en-GB-SoniaNeural",
        "en-US-AvaMultilingualNeural",
        "en-US-AndrewMultilingualNeural",
    ]

    for voice in voices:
        styles = get_available_styles(voice)
        print(f"  {voice}: {len(styles)} styles")

        if voice == "en-US-AriaNeural":
            assert len(styles) == 16
            assert "narration-professional" in styles
        elif voice == "en-US-DavisNeural":
            assert len(styles) == 2
            assert "angry" in styles and "sad" in styles
        else:
            assert len(styles) == 0

    return True


def test_framework_context():
    """Test with and without framework context."""
    print("Testing framework context handling...")

    # Without framework
    style1, _ = analyze_paragraph_emotion(
        paragraph="He stood there, fists clenched, ready for confrontation.",
        paragraph_index=0,
        available_styles=["angry", "chat"],
        framework=None,
    )

    # With framework
    style2, _ = analyze_paragraph_emotion(
        paragraph="He stood there, fists clenched, ready for confrontation.",
        paragraph_index=0,
        available_styles=["angry", "chat"],
        framework={"trope_name": "revenge story"},
    )

    print(f"  Without framework: {style1}")
    print(f"  With framework: {style2}")

    # Both should be valid
    assert style1 in ["angry", "chat"]
    assert style2 in ["angry", "chat"]
    return True


def test_reasoning_length_validation():
    """Test that reasoning meets length requirements."""
    print("Testing reasoning length validation...")

    # Run multiple paragraphs to check consistency
    paragraphs = [
        "Short text.",
        "This is a medium-length paragraph with some description of events.",
        "This is a very long paragraph that describes in great detail the emotional state of the protagonist and how they are feeling about the situation they find themselves in after years of preparation and planning.",
    ]

    for i, para in enumerate(paragraphs):
        style, reasoning = analyze_paragraph_emotion(
            paragraph=para,
            paragraph_index=i,
            available_styles=["angry", "sad", "chat"],
        )

        length = len(reasoning)
        print(f"  Para {i+1}: {length} chars - {reasoning[:50]}...")

        # Should be between 10-100 chars (Pydantic validation)
        assert 10 <= length <= 100, f"Reasoning length {length} out of range"

    return True


def main():
    print("=" * 80)
    print("EDGE CASE TEST SUITE")
    print("=" * 80)

    tests = [
        ("Very short paragraph", test_very_short_paragraph),
        ("Very long paragraph", test_very_long_paragraph),
        ("Special characters and unicode", test_special_characters),
        ("No available styles", test_no_available_styles),
        ("Single style option", test_single_style_option),
        ("All voice profiles", test_all_voice_profiles),
        ("Framework context", test_framework_context),
        ("Reasoning length validation", test_reasoning_length_validation),
    ]

    results = []
    for test_name, test_fn in tests:
        success = test_edge_case(test_name, test_fn)
        results.append((test_name, success))

    # Summary
    print(f"\n\n{'=' * 80}")
    print("TEST SUMMARY")
    print(f"{'=' * 80}")

    passed = sum(1 for _, success in results if success)
    total = len(results)

    print(f"\nResults: {passed}/{total} passed")
    print()

    for test_name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status:8s} | {test_name}")

    print()

    if passed == total:
        print("✅ ALL EDGE CASES PASSED!")
        return 0
    else:
        print(f"❌ {total - passed} EDGE CASES FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
