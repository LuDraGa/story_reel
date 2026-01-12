"""
SSML processor for adding expressiveness to story narration.

Converts plain text stories into SSML markup with:
- Pace control (1.2x base rate)
- Emphasis on emotional/action phrases
- Dramatic pauses
- Dialogue pitch variation
"""

import re
from typing import Dict, List, Tuple, Optional
import structlog

logger = structlog.get_logger()


# ============================================================================
# BREAK DURATIONS AND VOLUME EMPHASIS
# ============================================================================

# Break durations (capped at 1800ms per user requirement)
BREAK_DURATIONS = {
    "sentence": "400ms",      # Between sentences
    "paragraph": "800ms",     # Between paragraphs
    "dramatic": "1200ms",     # Em dash, "But", ellipsis
    "scene": "1500ms",        # Scene transitions
    "maximum": "1800ms",      # Hard cap (never exceed)
}

# Volume emphasis patterns (replaces non-working <emphasis> tags)
# These use <prosody volume="loud"> which works on all voices
VOLUME_EMPHASIS_PATTERNS = [
    # Revenge payoff phrases
    r"\b(exposed|revealed|documented|confronted|presented|handed|showed)\b",
    r"\b(caught|busted|trapped|cornered|demolished|destroyed)\b",

    # Action verbs (protagonist taking control)
    r"\b(calculated|planned|methodically|systematically|precisely)\b",

    # Emotional peaks
    r"\b(gasped|froze|realized|discovered|understood)\b",

    # Intensity words
    r"\b(every single|all of it|everything|nothing|never|always)\b",
]

# Dramatic pause indicators (em dash, ellipsis, before reveals)
PAUSE_INDICATORS = [
    r"—",          # Em dash
    r"\.\.\.",     # Ellipsis
    r"\. And ",    # Sentence break with "And" (buildup)
    r"\. But ",    # Sentence break with "But" (twist)
    r"\. Then ",   # Sentence break with "Then" (progression)
]


# ============================================================================
# SSML PROCESSOR CLASS
# ============================================================================

class SSMLProcessor:
    """
    Process story text into SSML markup for expressive narration.

    Features:
    - 1.2x base rate (medium pace)
    - Strong emphasis on emotional/action words
    - Dramatic pauses before reveals
    - Pitch variation for dialogue
    """

    def __init__(self, prosody_config: Optional[Dict] = None):
        """
        Initialize SSML processor.

        Args:
            prosody_config: Optional prosody configuration dict
        """
        # Default prosody settings (1.2x pace, volume emphasis, break durations)
        self.config = prosody_config or {
            "base_rate": "1.2",          # 1.2x normal speed
            "base_pitch": "+0%",         # Normal pitch
            "dialogue_pitch": "+8%",     # Higher for dialogue
            "volume_emphasis": "loud",   # Volume level for emphasis (replaces <emphasis>)
            "sentence_break": BREAK_DURATIONS["sentence"],
            "paragraph_break": BREAK_DURATIONS["paragraph"],
            "dramatic_break": BREAK_DURATIONS["dramatic"],
            "scene_break": BREAK_DURATIONS["scene"],
            "maximum_break": BREAK_DURATIONS["maximum"],
        }

        logger.info(
            "ssml_processor_initialized",
            base_rate=self.config["base_rate"],
            paragraph_break=self.config["paragraph_break"],
            dramatic_break=self.config["dramatic_break"],
        )

    def process_story_to_ssml(
        self,
        story_text: str,
        voice_id: str,
        framework: Optional[Dict] = None,
        style_map: Optional[Dict] = None,
    ) -> str:
        """
        Convert plain story text to SSML markup with optional express-as styling.

        Args:
            story_text: Plain text story
            voice_id: Azure TTS voice ID (required for <voice> tag)
            framework: Optional framework dict (for future trope-specific tuning)
            style_map: Optional style map from style_detector (express-as per paragraph)

        Returns:
            SSML-formatted story text with express-as tags if style_map provided
        """
        logger.info(
            "processing_story_to_ssml",
            text_length=len(story_text),
            voice_id=voice_id,
            has_framework=framework is not None,
            has_style_map=style_map is not None,
        )

        # Clean text
        text = story_text.strip()

        # Build SSML
        ssml_parts = []

        # Opening tag with mstts namespace for express-as support
        if style_map:
            ssml_parts.append(
                '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
                'xmlns:mstts="http://www.w3.org/2001/mstts" xml:lang="en-US">'
            )
        else:
            ssml_parts.append(
                '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
            )

        # Voice tag (REQUIRED by Azure TTS)
        ssml_parts.append(f'<voice name="{voice_id}">')

        # Wrap entire story in base prosody
        ssml_parts.append(
            f'<prosody rate="{self.config["base_rate"]}" pitch="{self.config["base_pitch"]}">'
        )

        # Process paragraphs
        paragraphs = text.split("\n\n")

        for i, paragraph in enumerate(paragraphs):
            if not paragraph.strip():
                continue

            # Get style for this paragraph (if style_map provided)
            paragraph_style = None
            if style_map:
                from src.style_detector import get_style_for_paragraph
                paragraph_style = get_style_for_paragraph(style_map, i)

            # Add express-as wrapper if style available
            if paragraph_style:
                ssml_parts.append(f'<mstts:express-as style="{paragraph_style}">')

            # Process paragraph with volume emphasis and pauses
            processed_para = self._process_paragraph(paragraph.strip())
            ssml_parts.append(processed_para)

            # Close express-as wrapper
            if paragraph_style:
                ssml_parts.append('</mstts:express-as>')

            # Add paragraph break (except after last paragraph)
            if i < len(paragraphs) - 1:
                ssml_parts.append(f'<break time="{self.config["paragraph_break"]}"/>')

        # Close prosody, voice, and speak tags
        ssml_parts.append("</prosody>")
        ssml_parts.append("</voice>")
        ssml_parts.append("</speak>")

        ssml = "\n".join(ssml_parts)

        logger.info(
            "ssml_processing_complete",
            ssml_length=len(ssml),
            paragraphs_processed=len([p for p in paragraphs if p.strip()]),
            styles_applied=style_map is not None,
        )

        return ssml

    def _process_paragraph(self, paragraph: str) -> str:
        """
        Process a single paragraph with emphasis and pauses.

        Args:
            paragraph: Plain text paragraph

        Returns:
            SSML-formatted paragraph
        """
        # Split into sentences for processing
        sentences = self._split_into_sentences(paragraph)

        processed_sentences = []

        for sentence in sentences:
            # Check for dialogue (quoted text)
            if self._is_dialogue(sentence):
                processed = self._process_dialogue(sentence)
            else:
                # Process narration with volume emphasis and pauses
                processed = self._add_volume_emphasis(sentence)
                processed = self._add_dramatic_pauses(processed)

            processed_sentences.append(processed)

        return " ".join(processed_sentences)

    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split paragraph into sentences.

        Args:
            text: Paragraph text

        Returns:
            List of sentences
        """
        # Simple sentence splitting (can be enhanced)
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]

    def _is_dialogue(self, sentence: str) -> bool:
        """
        Check if sentence contains dialogue (quoted text).

        Args:
            sentence: Sentence text

        Returns:
            True if contains quotes
        """
        return '"' in sentence or "'" in sentence

    def _process_dialogue(self, sentence: str) -> str:
        """
        Process dialogue with pitch variation and emphasis.

        Args:
            sentence: Sentence with dialogue

        Returns:
            SSML-formatted sentence
        """
        # Find quoted portions
        # Pattern: "text" or 'text'
        dialogue_pattern = r'(["\'])([^"\']+)\1'

        def replace_dialogue(match):
            quote = match.group(1)
            text = match.group(2)

            # Wrap dialogue in higher pitch and loud volume
            return (
                f'{quote}<prosody pitch="{self.config["dialogue_pitch"]}" volume="{self.config["volume_emphasis"]}">{text}</prosody>{quote}'
            )

        result = re.sub(dialogue_pattern, replace_dialogue, sentence)

        return result

    def _add_volume_emphasis(self, sentence: str) -> str:
        """
        Add volume emphasis to important phrases using <prosody volume>.
        Replaces non-working <emphasis> tags.

        Args:
            sentence: Sentence text

        Returns:
            Sentence with volume prosody tags
        """
        result = sentence

        # Add volume emphasis for key phrases
        for pattern in VOLUME_EMPHASIS_PATTERNS:
            def add_volume(match):
                word = match.group(0)
                # Avoid double-wrapping
                if '<prosody' in result[max(0, match.start()-50):match.start()]:
                    return word
                return f'<prosody volume="{self.config["volume_emphasis"]}">{word}</prosody>'

            result = re.sub(pattern, add_volume, result, flags=re.IGNORECASE)

        return result

    def _add_dramatic_pauses(self, sentence: str) -> str:
        """
        Add dramatic pauses at key moments.
        Uses updated break durations (400/800/1200/1500ms, capped at 1800ms).

        Args:
            sentence: Sentence text

        Returns:
            Sentence with pause tags
        """
        result = sentence

        # Add pauses at em dashes (dramatic)
        result = re.sub(
            r'—',
            f'<break time="{self.config["dramatic_break"]}"/>',
            result
        )

        # Add pauses at ellipsis (dramatic)
        result = re.sub(
            r'\.\.\.',
            f'...<break time="{self.config["dramatic_break"]}"/>',
            result
        )

        # Add pause before "And" reveals (paragraph)
        result = re.sub(
            r'\.\s+(And)\s+',
            f'. <break time="{self.config["paragraph_break"]}"/>\\1 ',
            result
        )

        # Add pause before "But" twists (dramatic)
        result = re.sub(
            r'\.\s+(But)\s+',
            f'. <break time="{self.config["dramatic_break"]}"/>\\1 ',
            result
        )

        # Add pause before "Then" progressions (paragraph)
        result = re.sub(
            r'\.\s+(Then)\s+',
            f'. <break time="{self.config["paragraph_break"]}"/>\\1 ',
            result
        )

        return result

    def validate_ssml(self, ssml: str) -> Tuple[bool, Optional[str]]:
        """
        Validate SSML syntax (basic check).

        Args:
            ssml: SSML text

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check for required tags
        if not ssml.startswith('<speak'):
            return False, "Missing <speak> opening tag"

        if not ssml.endswith('</speak>'):
            return False, "Missing </speak> closing tag"

        # Check for balanced tags (basic)
        open_tags = ssml.count('<prosody')
        close_tags = ssml.count('</prosody>')
        if open_tags != close_tags:
            return False, f"Unbalanced <prosody> tags (open: {open_tags}, close: {close_tags})"

        # Check for voice tag (required by Azure TTS)
        if '<voice name=' not in ssml:
            return False, "Missing <voice name=\"...\"> tag (required by Azure TTS)"

        logger.info("ssml_validation_passed")
        return True, None


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def create_ssml_processor(prosody_config: Optional[Dict] = None) -> SSMLProcessor:
    """
    Create SSML processor with optional config.

    Args:
        prosody_config: Optional prosody configuration

    Returns:
        SSMLProcessor instance
    """
    return SSMLProcessor(prosody_config)


def process_story_to_ssml(
    story_text: str,
    voice_id: str,
    framework: Optional[Dict] = None,
    prosody_config: Optional[Dict] = None,
    style_map: Optional[Dict] = None,
) -> str:
    """
    Convenience function to process story to SSML with optional styling.

    Args:
        story_text: Plain story text
        voice_id: Azure TTS voice ID
        framework: Optional framework dict
        prosody_config: Optional prosody configuration
        style_map: Optional style map from style_detector

    Returns:
        SSML-formatted story with express-as tags if style_map provided
    """
    processor = SSMLProcessor(prosody_config)
    return processor.process_story_to_ssml(story_text, voice_id, framework, style_map)
