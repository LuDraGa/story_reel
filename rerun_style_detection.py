#!/usr/bin/env python3
"""
Re-run style detection for story s024 with debug output.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.style_detector import detect_story_styles


def main():
    # Load stories
    stories_path = Path("data/stories.json")

    with open(stories_path, "r") as f:
        data = json.load(f)

    # Find s024
    story = None
    story_index = None
    for idx, s in enumerate(data["stories"]):
        if s["id"] == "s024":
            story = s
            story_index = idx
            break

    if not story:
        print("❌ Story s024 not found!")
        return

    print(f"✓ Found story s024: {story['title']}")
    print(f"  Voice ID: {story.get('voice_id', 'MISSING')}")
    print(f"  Word count: {story['word_count']}")
    print(f"  Paragraphs: {len([p for p in story['text'].split('\\n\\n') if p.strip()])}")
    print()

    # Get voice_id from existing style_map
    voice_id = story.get("style_map", {}).get("voice_id", "en-US-DavisNeural")

    print(f"🔄 Re-running style detection with voice: {voice_id}")
    print("=" * 80)
    print()

    # Re-run style detection
    new_style_map = detect_story_styles(
        story_text=story["text"],
        voice_id=voice_id,
        framework=story.get("framework"),
    )

    if not new_style_map:
        print("❌ Style detection returned None!")
        return

    print()
    print("=" * 80)
    print("✓ Style detection complete!")
    print()
    print(f"Global style: {new_style_map['global_style']}")
    print(f"Sections analyzed: {len(new_style_map['sections'])}")
    print()

    # Show comparison
    print("📊 Style assignments:")
    print()
    old_sections = story.get("style_map", {}).get("sections", [])

    for section in new_style_map["sections"]:
        idx = section["paragraph_index"]
        new_style = section["style"]
        new_reasoning = section["reasoning"]

        # Find old style
        old_section = next((s for s in old_sections if s["paragraph_index"] == idx), None)
        old_style = old_section["style"] if old_section else "N/A"
        old_reasoning = old_section["reasoning"] if old_section else "N/A"

        # Check if this was an error paragraph
        is_error = "JSON parse error" in old_reasoning

        marker = "🔧" if is_error else "  "

        print(f"{marker} Paragraph {idx}:")
        print(f"     Old: {old_style:30s} | {old_reasoning}")
        print(f"     New: {new_style:30s} | {new_reasoning}")
        print()

    # Ask to update
    print()
    response = input("💾 Update stories.json with new style_map? (y/n): ")

    if response.lower() == "y":
        # Update story
        data["stories"][story_index]["style_map"] = new_style_map

        # Write back
        with open(stories_path, "w") as f:
            json.dump(data, f, indent=2)

        print("✅ stories.json updated successfully!")
    else:
        print("❌ Aborted - no changes made")

    print()
    print("New style_map JSON:")
    print(json.dumps(new_style_map, indent=2))


if __name__ == "__main__":
    main()
