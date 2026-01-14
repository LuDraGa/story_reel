#!/usr/bin/env python3
"""
Comprehensive test for structured parsing implementation.
Tests multiple paragraphs with different tones and validates responses.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.style_detector import analyze_paragraph_emotion, StyleDetectionResponse


def test_paragraph(paragraph: str, available_styles: list[str], description: str):
    """Test a single paragraph and report results."""
    print(f"\n{'=' * 80}")
    print(f"TEST: {description}")
    print(f"{'=' * 80}")
    print(f"Paragraph: {paragraph[:100]}...")
    print(f"Available styles: {available_styles}")
    print()

    try:
        style, reasoning = analyze_paragraph_emotion(
            paragraph=paragraph,
            paragraph_index=0,
            available_styles=available_styles,
            framework={"trope_name": "revenge story"},
        )

        print(f"✓ SUCCESS")
        print(f"  Style: {style}")
        print(f"  Reasoning: {reasoning}")
        print(f"  Valid: {style in available_styles}")

        # Validate response structure
        assert style in available_styles, f"Style '{style}' not in available styles"
        assert len(reasoning) >= 10, f"Reasoning too short: {len(reasoning)} chars"
        assert len(reasoning) <= 100, f"Reasoning too long: {len(reasoning)} chars"

        return True

    except Exception as e:
        print(f"✗ FAILED")
        print(f"  Error: {e}")
        print(f"  Type: {type(e).__name__}")
        return False


def main():
    print("=" * 80)
    print("STRUCTURED PARSING TEST SUITE")
    print("=" * 80)

    # Test cases
    tests = [
        {
            "description": "Angry confrontation scene",
            "paragraph": "He slammed his fist on the table, eyes blazing with fury. 'You knew about this!' he shouted, his voice echoing through the silent room. The betrayal cut deeper than any knife could.",
            "styles": ["angry", "sad"],
        },
        {
            "description": "Sad nostalgic reflection",
            "paragraph": "The old house stood empty now, its windows dark and lifeless. I remembered Sunday mornings filled with laughter, the smell of fresh coffee, and my grandmother's warm embrace. Those days were gone forever.",
            "styles": ["angry", "sad"],
        },
        {
            "description": "Professional narration",
            "paragraph": "The meeting began at precisely 9 AM. Representatives from both companies gathered in the boardroom, documents spread across the polished mahogany table. The merger negotiations would determine the future of both organizations.",
            "styles": ["narration-professional", "chat", "unfriendly"],
        },
        {
            "description": "Cold calculated planning",
            "paragraph": "I sat quietly, reviewing the evidence I'd collected over months. Every email, every lie, meticulously documented. Tomorrow, they would see the truth. But tonight, I simply waited, calm and prepared.",
            "styles": ["unfriendly", "angry", "chat"],
        },
        {
            "description": "Hopeful resolution",
            "paragraph": "As I walked away from the courthouse, sunlight broke through the clouds. The ordeal was finally over. Justice had prevailed. I felt lighter than I had in years, ready to start a new chapter.",
            "styles": ["hopeful", "cheerful", "narration-professional"],
        },
        {
            "description": "Terrified panic",
            "paragraph": "The footsteps grew louder behind me. My heart pounded in my chest as I fumbled with my keys. The parking garage felt darker, colder. I had to get to my car. Now.",
            "styles": ["terrified", "angry", "sad"],
        },
        {
            "description": "Limited styles (DavisNeural)",
            "paragraph": "The confrontation was inevitable. After everything he'd done, there was no avoiding it. I clenched my fists, feeling the rage build inside me.",
            "styles": ["angry", "sad"],  # Only 2 options like DavisNeural
        },
        {
            "description": "Dialogue-heavy scene",
            "paragraph": "'I can't believe you did this,' she whispered, tears streaming down her face. 'After everything we've been through.' Her voice cracked on the last word, and I felt my resolve waver.",
            "styles": ["sad", "angry", "empathetic"],
        },
    ]

    # Run tests
    results = []
    for i, test in enumerate(tests, 1):
        print(f"\n\n{'#' * 80}")
        print(f"TEST {i}/{len(tests)}")
        print(f"{'#' * 80}")

        success = test_paragraph(
            paragraph=test["paragraph"],
            available_styles=test["styles"],
            description=test["description"],
        )
        results.append((test["description"], success))

    # Summary
    print(f"\n\n{'=' * 80}")
    print("TEST SUMMARY")
    print(f"{'=' * 80}")

    passed = sum(1 for _, success in results if success)
    total = len(results)

    print(f"\nResults: {passed}/{total} passed")
    print()

    for description, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status:8s} | {description}")

    print()

    if passed == total:
        print("✅ ALL TESTS PASSED!")
        return 0
    else:
        print(f"❌ {total - passed} TESTS FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
