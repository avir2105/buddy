"""WebSocket manager service."""

import json
import base64
from typing import Optional, Dict, Any
from fastapi import WebSocket, WebSocketDisconnect

from src.core import get_logger, settings
from src.core.exceptions import WebSocketError, GeminiConnectionError
from .gemini_service import GeminiLiveService


logger = get_logger(__name__)


class WebSocketManager:
    """Manages WebSocket connections and Gemini Live integration."""
    
    def __init__(self):
        """Initialize WebSocket manager."""
        self.websocket: Optional[WebSocket] = None
        self.gemini_service: Optional[GeminiLiveService] = None
        self._connected = False
    
    async def connect(self, websocket: WebSocket, api_key: str) -> None:
        """Connect WebSocket and initialize Gemini service."""
        try:
            await websocket.accept()
            self.websocket = websocket
            self._connected = True
            
            logger.info("🌐 WebSocket client connected")
            
            # Initialize Gemini Live service
            self.gemini_service = GeminiLiveService(
                api_key=api_key,
                on_audio_response=self._on_audio_response,
                on_transcription=self._on_transcription
            )
            
            # Connect to Gemini Live API in background
            # Note: We don't await this to avoid blocking the WebSocket
            import asyncio
            asyncio.create_task(self._connect_gemini())
            
        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            raise WebSocketError(f"Failed to establish WebSocket connection: {e}")
    
    async def _connect_gemini(self) -> None:
        """Connect to Gemini service in background."""
        try:
            if self.gemini_service:
                await self.gemini_service.connect()
        except Exception as e:
            logger.error(f"Failed to connect to Gemini: {e}")
            if self.websocket:
                await self._send_error(f"Failed to connect to Gemini: {e}")
    
    async def _on_audio_response(self, audio_base64: str) -> None:
        """Handle audio response from Gemini."""
        if self.websocket and self._connected:
            try:
                await self.websocket.send_json({
                    "type": "audio_response",
                    "data": audio_base64
                })
            except Exception as e:
                logger.error(f"Failed to send audio response: {e}")
    
    async def _on_transcription(self, transcription: str) -> None:
        """Handle transcription from Gemini."""
        if self.websocket and self._connected:
            try:
                await self.websocket.send_json({
                    "type": "ai_transcription",
                    "message": transcription
                })
            except Exception as e:
                logger.error(f"Failed to send transcription: {e}")
    
    async def handle_message(self, data: Dict[str, Any]) -> None:
        """Handle incoming WebSocket message."""
        try:
            if 'bytes' in data:
                await self._handle_audio_data(data['bytes'])
            elif 'text' in data:
                await self._handle_text_data(data['text'])
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            await self._send_error(f"Message processing error: {e}")
    
    async def _handle_audio_data(self, audio_bytes: bytes) -> None:
        """Handle incoming audio data."""
        if not self.gemini_service or not self.gemini_service.is_setup_complete:
            # Only log once per session if Gemini is not ready
            if not hasattr(self, '_has_logged_gemini_not_ready') or not self._has_logged_gemini_not_ready:
                logger.warning("[WebSocket] Gemini not ready, skipping audio data. Waiting for setup to complete.")
                self._has_logged_gemini_not_ready = True
            return
        # Reset the flag when Gemini becomes ready
        if hasattr(self, '_has_logged_gemini_not_ready'):
            self._has_logged_gemini_not_ready = False
        try:
            # Convert to base64 and send to Gemini
            audio_base64 = base64.b64encode(audio_bytes).decode()
            await self.gemini_service.send_media_chunk(
                audio_base64, 
                f"audio/pcm;rate={settings.audio_sample_rate}"
            )
        except Exception as e:
            logger.error(f"[WebSocket] Error processing audio data: {e}")
    
    async def _handle_text_data(self, text_data: str) -> None:
        """Handle incoming text data."""
        try:
            # Try to parse as JSON
            message = json.loads(text_data)
            
            if message.get('type') == 'user_transcription':
                # User transcription from frontend
                await self._send_user_message(message['message'])
            elif message.get('type') == 'media_chunk':
                # Handle media data (images/video) from frontend
                await self._handle_media_chunk(message)
                
        except json.JSONDecodeError:
            # Handle plain text messages
            await self._send_user_message(text_data)
        except Exception as e:
            logger.error(f"Error handling text data: {e}")
    
    async def _handle_media_chunk(self, message: Dict[str, Any]) -> None:
        """Handle media chunk from frontend."""
        if not self.gemini_service or not self.gemini_service.is_setup_complete:
            logger.debug("Gemini not ready, skipping media data")
            return
        
        try:
            media_data = message.get('data')
            mime_type = message.get('mime_type', 'image/jpeg')
            
            if media_data:
                await self.gemini_service.send_media_chunk(media_data, mime_type)
                logger.debug(f"📷 Sent {mime_type} data to Gemini")
        except Exception as e:
            logger.error(f"Error handling media chunk: {e}")
    
    async def _send_user_message(self, message: str) -> None:
        """Send user message to frontend."""
        if self.websocket and self._connected:
            try:
                await self.websocket.send_json({
                    "type": "user_message",
                    "message": message
                })
            except Exception as e:
                logger.error(f"Failed to send user message: {e}")
    
    async def _send_error(self, error_message: str) -> None:
        """Send error message to frontend."""
        if self.websocket and self._connected:
            try:
                await self.websocket.send_json({
                    "type": "error",
                    "message": error_message
                })
            except Exception as e:
                logger.error(f"Failed to send error message: {e}")
    
    async def disconnect(self) -> None:
        """Disconnect WebSocket and cleanup resources."""
        self._connected = False
        
        if self.gemini_service:
            try:
                await self.gemini_service.disconnect()
            except Exception as e:
                logger.warning(f"Error disconnecting Gemini service: {e}")
            finally:
                self.gemini_service = None
        
        self.websocket = None
        logger.info("👋 WebSocket client disconnected")
    
    @property
    def connection_status(self) -> Dict[str, Any]:
        """Get connection status."""
        gemini_status = {}
        if self.gemini_service:
            gemini_status = self.gemini_service.connection_status
        
        return {
            "websocket_connected": self._connected,
            "gemini_connected": gemini_status.get("connected", False),
            "gemini_setup_complete": gemini_status.get("setup_complete", False)
        }
