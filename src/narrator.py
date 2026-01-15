"""Story narration using Azure TTS."""

import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import azure.cognitiveservices.speech as speechsdk
import structlog

from src.config import settings

logger = structlog.get_logger()


class StoryNarrator:
    """
    Generate audio narration from story text using Azure TTS.

    Uses Azure Cognitive Services Speech SDK for reliable TTS.
    """

    def __init__(self):
        """Initialize narrator with Azure credentials."""
        self.endpoint = settings.voice_live_endpoint
        self.api_key = settings.voice_live_api_key

        if not self.endpoint or not self.api_key:
            raise ValueError(
                "Voice Live configuration not found. "
                "Please set VOICE_LIVE_ENDPOINT and VOICE_LIVE_API_KEY in .env file"
            )

        # Extract region from endpoint
        # Format: https://<region>.api.cognitive.microsoft.com/
        # or https://cameofoundryresource1.services.ai.azure.com/
        self.region = self._extract_region(self.endpoint)

    def _extract_region(self, endpoint: str) -> str:
        """
        Extract Azure region from endpoint URL.

        Args:
            endpoint: Azure endpoint URL

        Returns:
            Region string (defaults to 'eastus' if can't parse)
        """
        # Try to extract region from URL
        # Common formats:
        # - https://eastus.api.cognitive.microsoft.com/
        # - https://<resource>.cognitiveservices.azure.com/
        # - https://<resource>.services.ai.azure.com/

        if "eastus" in endpoint:
            return "eastus"
        elif "westus" in endpoint:
            return "westus"
        elif "centralus" in endpoint:
            return "centralus"
        else:
            # Default to eastus if can't determine
            logger.warning(
                "could_not_extract_region_from_endpoint",
                endpoint=endpoint,
                defaulting_to="eastus"
            )
            return "eastus"

    def narrate_story(
        self,
        story_id: str,
        story_text: str,
        voice_id: str,
        output_dir: Path,
        use_ssml: bool = True,
        framework: Optional[Dict] = None,
        style_map: Optional[Dict] = None,
    ) -> Dict:
        """
        Generate audio narration for story.

        Args:
            story_id: Story ID
            story_text: Full story text
            voice_id: Azure TTS voice ID (e.g., 'en-US-AriaNeural')
            output_dir: Directory to save audio file
            use_ssml: Whether to use SSML markup for expressiveness (default True)
            framework: Optional framework dict for SSML processor
            style_map: Optional style map from style_detector (express-as per paragraph)

        Returns:
            Dict with audio_file path, duration_sec, and used_ssml flag

        Raises:
            Exception: If TTS generation fails
        """
        logger.info(
            "narration_started",
            story_id=story_id,
            voice_id=voice_id,
            text_length=len(story_text),
            use_ssml=use_ssml,
        )

        # Ensure output directory exists
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate output filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"{story_id}_{timestamp}.wav"
        output_path = output_dir / output_filename

        # Process text to SSML if requested
        synthesis_text = story_text
        if use_ssml:
            try:
                from src.ssml_processor import SSMLProcessor

                logger.info("processing_story_to_ssml")
                processor = SSMLProcessor()
                synthesis_text = processor.process_story_to_ssml(
                    story_text,
                    voice_id,
                    framework=framework,
                    style_map=style_map,
                )

                # Validate SSML
                is_valid, error_msg = processor.validate_ssml(synthesis_text)
                if not is_valid:
                    logger.warning(
                        "ssml_validation_failed",
                        error=error_msg,
                        falling_back_to_plain_text=True,
                    )
                    synthesis_text = story_text
                    use_ssml = False  # Fallback to plain text

            except Exception as e:
                logger.error(
                    "ssml_processing_failed",
                    error=str(e),
                    falling_back_to_plain_text=True,
                )
                synthesis_text = story_text
                use_ssml = False  # Fallback to plain text

        try:
            # Configure Azure Speech
            speech_config = speechsdk.SpeechConfig(
                subscription=self.api_key,
                region=self.region
            )

            # Set voice
            speech_config.speech_synthesis_voice_name = voice_id

            # Set output format to high-quality WAV
            speech_config.set_speech_synthesis_output_format(
                speechsdk.SpeechSynthesisOutputFormat.Riff24Khz16BitMonoPcm
            )

            # Configure audio output to file
            audio_config = speechsdk.audio.AudioOutputConfig(
                filename=str(output_path)
            )

            # Create synthesizer
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=speech_config,
                audio_config=audio_config
            )

            logger.debug(
                "synthesizing_speech",
                voice_id=voice_id,
                using_ssml=use_ssml,
            )

            # Synthesize speech (SSML or plain text)
            if use_ssml:
                result = synthesizer.speak_ssml_async(synthesis_text).get()
            else:
                result = synthesizer.speak_text_async(synthesis_text).get()

            # Check result
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                # Get duration (approximate from audio data)
                audio_duration = self._estimate_duration(story_text)

                logger.info(
                    "narration_completed",
                    story_id=story_id,
                    output_file=str(output_path),
                    duration_sec=audio_duration,
                    used_ssml=use_ssml,
                )

                return {
                    "audio_file": str(output_path),
                    "duration_sec": audio_duration,
                    "used_ssml": use_ssml,
                }

            elif result.reason == speechsdk.ResultReason.Canceled:
                cancellation = result.cancellation_details
                logger.error(
                    "narration_canceled",
                    reason=cancellation.reason,
                    error_details=cancellation.error_details,
                )
                raise Exception(
                    f"Speech synthesis canceled: {cancellation.error_details}"
                )
            else:
                raise Exception(f"Speech synthesis failed: {result.reason}")

        except Exception as e:
            logger.error(
                "narration_failed",
                story_id=story_id,
                error=str(e),
            )
            # Clean up partial file if exists
            if output_path.exists():
                output_path.unlink()
            raise

    def _estimate_duration(self, text: str) -> int:
        """
        Estimate audio duration based on word count.

        Average speaking rate: ~150-200 words per minute.
        Using 180 wpm for estimate.

        Args:
            text: Story text

        Returns:
            Estimated duration in seconds
        """
        word_count = len(text.split())
        words_per_minute = 180
        duration_minutes = word_count / words_per_minute
        duration_seconds = int(duration_minutes * 60)

        return duration_seconds

    def _estimate_duration_from_ssml(self, ssml: str) -> int:
        """Estimate duration from SSML by stripping markup."""
        text_only = re.sub(r"<[^>]+>", " ", ssml)
        text_only = re.sub(r"\\s+", " ", text_only).strip()
        return self._estimate_duration(text_only)

    def narrate_text(
        self,
        story_id: str,
        text: str,
        voice_id: str,
        output_dir: Path,
        input_is_ssml: bool = False,
    ) -> Dict:
        """
        Generate audio narration from plain text or raw SSML input.

        Args:
            story_id: Story ID for output filename
            text: Plain text or SSML input
            voice_id: Azure TTS voice ID (used for speech config)
            output_dir: Directory to save audio file
            input_is_ssml: If True, treat text as SSML

        Returns:
            Dict with audio_file path, duration_sec, and used_ssml flag
        """
        logger.info(
            "narration_started",
            story_id=story_id,
            voice_id=voice_id,
            text_length=len(text),
            input_is_ssml=input_is_ssml,
        )

        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"{story_id}_{timestamp}.wav"
        output_path = output_dir / output_filename

        try:
            speech_config = speechsdk.SpeechConfig(
                subscription=self.api_key,
                region=self.region
            )

            speech_config.speech_synthesis_voice_name = voice_id
            speech_config.set_speech_synthesis_output_format(
                speechsdk.SpeechSynthesisOutputFormat.Riff24Khz16BitMonoPcm
            )

            audio_config = speechsdk.audio.AudioOutputConfig(
                filename=str(output_path)
            )

            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=speech_config,
                audio_config=audio_config
            )

            if input_is_ssml:
                result = synthesizer.speak_ssml_async(text).get()
            else:
                result = synthesizer.speak_text_async(text).get()

            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                if input_is_ssml:
                    audio_duration = self._estimate_duration_from_ssml(text)
                else:
                    audio_duration = self._estimate_duration(text)

                logger.info(
                    "narration_completed",
                    story_id=story_id,
                    output_file=str(output_path),
                    duration_sec=audio_duration,
                    used_ssml=input_is_ssml,
                )

                return {
                    "audio_file": str(output_path),
                    "duration_sec": audio_duration,
                    "used_ssml": input_is_ssml,
                }

            if result.reason == speechsdk.ResultReason.Canceled:
                cancellation = result.cancellation_details
                logger.error(
                    "narration_canceled",
                    reason=cancellation.reason,
                    error_details=cancellation.error_details,
                )
                raise Exception(
                    f"Speech synthesis canceled: {cancellation.error_details}"
                )

            raise Exception(f"Speech synthesis failed: {result.reason}")

        except Exception as e:
            logger.error(
                "narration_failed",
                story_id=story_id,
                error=str(e),
            )
            if output_path.exists():
                output_path.unlink()
            raise


def generate_audio(
    story_id: str,
    story_text: str,
    voice_id: str,
    output_dir: Optional[Path] = None,
    use_ssml: bool = True,
    framework: Optional[Dict] = None,
    style_map: Optional[Dict] = None,
) -> Dict:
    """
    Generate audio narration for a story with optional express-as styling.

    Convenience function that creates a narrator and generates audio.

    Args:
        story_id: Story ID
        story_text: Full story text
        voice_id: Azure TTS voice ID
        output_dir: Output directory (defaults to output/audio)
        use_ssml: Whether to use SSML markup (default True)
        framework: Optional framework dict for SSML processing
        style_map: Optional style map from style_detector

    Returns:
        Dict with audio_file, duration_sec, and used_ssml
    """
    if output_dir is None:
        output_dir = Path(settings.story_output_dir) / "audio"

    narrator = StoryNarrator()
    return narrator.narrate_story(
        story_id,
        story_text,
        voice_id,
        output_dir,
        use_ssml=use_ssml,
        framework=framework,
        style_map=style_map,
    )


def generate_audio_from_text(
    story_id: str,
    text: str,
    voice_id: str,
    output_dir: Optional[Path] = None,
    input_is_ssml: bool = False,
) -> Dict:
    """
    Generate audio narration from plain text or raw SSML input.

    Args:
        story_id: Story ID
        text: Plain text or SSML input
        voice_id: Azure TTS voice ID
        output_dir: Output directory (defaults to output/audio)
        input_is_ssml: If True, treat text as SSML

    Returns:
        Dict with audio_file, duration_sec, and used_ssml
    """
    if output_dir is None:
        output_dir = Path(settings.story_output_dir) / "audio"

    narrator = StoryNarrator()
    return narrator.narrate_text(
        story_id,
        text,
        voice_id,
        output_dir,
        input_is_ssml=input_is_ssml,
    )
