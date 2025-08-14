"""Test core configuration."""

import pytest
import os
from unittest.mock import patch

from src.core.config import AppSettings
from src.core.exceptions import ConfigurationError


class TestAppSettings:
    """Test application settings."""
    
    def test_from_env_with_api_key(self):
        """Test creating settings with API key."""
        with patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'}):
            settings = AppSettings.from_env()
            assert settings.google_api_key == 'test_key'
            assert settings.host == '0.0.0.0'
            assert settings.port == 8000
    
    def test_from_env_without_api_key(self):
        """Test error when API key is missing."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="GOOGLE_API_KEY"):
                AppSettings.from_env()
    
    def test_custom_configuration(self):
        """Test custom configuration values."""
        with patch.dict(os.environ, {
            'GOOGLE_API_KEY': 'test_key',
            'HOST': 'localhost',
            'PORT': '3000',
            'DEBUG': 'true',
            'VOICE_NAME': 'TestVoice'
        }):
            settings = AppSettings.from_env()
            assert settings.host == 'localhost'
            assert settings.port == 3000
            assert settings.debug is True
            assert settings.voice_name == 'TestVoice'
