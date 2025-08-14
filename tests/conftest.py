"""Test configuration and setup."""

import pytest
from unittest.mock import patch, MagicMock
import os


@pytest.fixture
def mock_env():
    """Mock environment variables for testing."""
    with patch.dict(os.environ, {
        'GOOGLE_API_KEY': 'test_api_key',
        'HOST': '127.0.0.1',
        'PORT': '8001',
        'DEBUG': 'true'
    }):
        yield


@pytest.fixture
def mock_gemini():
    """Mock Gemini API."""
    with patch('google.generativeai.configure') as mock_configure, \
         patch('google.generativeai.GenerativeModel') as mock_model:
        mock_instance = MagicMock()
        mock_model.return_value = mock_instance
        yield mock_instance
