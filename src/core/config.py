"""Configuration management for Outfit Buddy."""

import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class AppSettings:
    """Application settings configuration."""
    
    # API Configuration
    google_api_key: str
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Gemini Configuration
    gemini_model: str = "models/gemini-2.0-flash-exp"
    voice_name: str = "Charon"
    audio_sample_rate: int = 16000
    response_sample_rate: int = 24000
    
    # WebSocket Configuration
    max_message_size: int = 1024 * 1024  # 1MB
    timeout: int = 60
    
    # Audio Configuration
    audio_silence_threshold: float = 1.0
    min_audio_duration: float = 0.5
    
    # System Prompt
    system_prompt: str = (
        "You are a friendly, stylish, and supportive outfit buddy. "
        "Your role is to help users choose outfits through a fun and casual video chat experience. "
        "Be warm, non-judgmental, and offer honest but positive feedback. "
        "Suggest outfit improvements, matching accessories, or alternative styles based on the user's "
        "personality, occasion, and preferences. Always boost the user's confidence and make the "
        "experience feel like chatting with a fashion-savvy best friend."
    )
    
    @classmethod
    def from_env(cls) -> 'AppSettings':
        """Create settings from environment variables."""
        google_api_key = os.getenv("GOOGLE_API_KEY")
        if not google_api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is required")
        
        return cls(
            google_api_key=google_api_key,
            host=os.getenv("HOST", "0.0.0.0"),
            port=int(os.getenv("PORT", "8000")),
            debug=os.getenv("DEBUG", "false").lower() == "true",
            gemini_model=os.getenv("GEMINI_MODEL", "models/gemini-2.0-flash-exp"),
            voice_name=os.getenv("VOICE_NAME", "Charon"),
            audio_sample_rate=int(os.getenv("AUDIO_SAMPLE_RATE", "16000")),
            response_sample_rate=int(os.getenv("RESPONSE_SAMPLE_RATE", "24000")),
            max_message_size=int(os.getenv("MAX_MESSAGE_SIZE", str(1024 * 1024))),
            timeout=int(os.getenv("TIMEOUT", "60")),
            audio_silence_threshold=float(os.getenv("AUDIO_SILENCE_THRESHOLD", "1.0")),
            min_audio_duration=float(os.getenv("MIN_AUDIO_DURATION", "0.5")),
        )


# Global settings instance
settings = AppSettings.from_env()
