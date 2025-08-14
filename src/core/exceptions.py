"""Custom exceptions for Outfit Buddy."""


class OutfitBuddyError(Exception):
    """Base exception for Outfit Buddy."""
    pass


class ConfigurationError(OutfitBuddyError):
    """Configuration related errors."""
    pass


class GeminiConnectionError(OutfitBuddyError):
    """Gemini API connection errors."""
    pass


class AudioProcessingError(OutfitBuddyError):
    """Audio processing errors."""
    pass


class WebSocketError(OutfitBuddyError):
    """WebSocket related errors."""
    pass


class ValidationError(OutfitBuddyError):
    """Data validation errors."""
    pass
