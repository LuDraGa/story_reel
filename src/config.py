"""Configuration management for Story Narration Reels."""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
import structlog

logger = structlog.get_logger()


class Settings(BaseSettings):
    """
    Application settings loaded from .env file.

    Priority:
    1. Environment variables
    2. .env file
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # OpenAI API (for story generation)
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    openai_model: str = Field(default="gpt-4o", description="OpenAI model to use")
    story_prompt_mode: str = Field(default="minimal", description="Prompt mode: 'minimal' (natural flow) or 'structured' (compliance)")

    # Voice Live API (for audio generation - Phase 3)
    voice_live_endpoint: Optional[str] = Field(default=None, description="Voice Live WebSocket endpoint")
    voice_live_api_key: Optional[str] = Field(default=None, description="Voice Live API key")

    # Directories
    story_output_dir: str = Field(default="output", description="Output directory for audio files")
    story_data_dir: str = Field(default="data", description="Data directory for JSON files")

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")

    # Story generation retry settings (LangGraph self-correction)
    max_story_retries: int = Field(default=5, description="Max regeneration attempts for validation failures")
    enable_auto_validation: bool = Field(default=True, description="Enable automatic validation and retry loop")
    validation_retry_delay_sec: int = Field(default=0, description="Delay between retry attempts (seconds)")

    # Quality thresholds for anti-degradation (rollback detection)
    tone_degradation_threshold: float = Field(default=0.1, description="Max allowed tone score drop before rollback")
    punch_degradation_threshold: float = Field(default=0.1, description="Max allowed punch score drop before rollback")
    overall_degradation_threshold: float = Field(default=0.05, description="Max allowed overall quality drop before rollback")

    # Quality thresholds (minimum acceptable scores)
    min_overall_quality: float = Field(default=0.90, description="Minimum overall quality score (0.0-1.0)")
    min_compliance_score: float = Field(default=0.75, description="Minimum compliance score (0.0-1.0)")
    min_tone_preservation: float = Field(default=0.70, description="Minimum tone preservation score (0.0-1.0)")
    min_narrative_punch: float = Field(default=0.85, description="Minimum narrative punch score (0.0-1.0)")

    def validate_openai_key(self) -> None:
        """Validate that OpenAI API key is set."""
        if not self.openai_api_key:
            raise ValueError(
                "OpenAI API key not found. Please set OPENAI_API_KEY in .env file"
            )

    def validate_voice_live_config(self) -> None:
        """Validate that Voice Live config is set."""
        if not self.voice_live_endpoint or not self.voice_live_api_key:
            raise ValueError(
                "Voice Live configuration not found. Please set VOICE_LIVE_ENDPOINT "
                "and VOICE_LIVE_API_KEY in .env file"
            )


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings
