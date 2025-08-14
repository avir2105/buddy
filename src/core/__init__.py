"""Core module initialization."""

from .config import settings
from .logger import setup_logging, get_logger
from .exceptions import *

__all__ = [
    "settings",
    "setup_logging",
    "get_logger",
    "OutfitBuddyError",
    "ConfigurationError", 
    "GeminiConnectionError",
    "AudioProcessingError",
    "WebSocketError",
    "ValidationError",
]
