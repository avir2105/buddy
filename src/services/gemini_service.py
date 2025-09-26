"""Gemini Live API client service."""

import asyncio
import json
import base64
import wave
import io
from typing import Optional, Callable, Dict, Any, Union, Awaitable
import websockets
import google.generativeai as genai
from google.generativeai import types

from src.core import get_logger, settings
from src.core.exceptions import GeminiConnectionError, AudioProcessingError


logger = get_logger(__name__)


class GeminiLiveService:
    """Service for managing Gemini Live API connections."""
    
    def __init__(
        self,
        api_key: str,
        on_audio_response: Optional[Callable[[str], Awaitable[None]]] = None,
        on_transcription: Optional[Callable[[str], Awaitable[None]]] = None,
        system_prompt: Optional[str] = None,
        voice_name: Optional[str] = None,
    ):
        """Initialize Gemini Live service."""
        self.api_key = api_key
        self.host = "generativelanguage.googleapis.com"
        self.model = settings.gemini_model
        self.ws_url = (
            f"wss://{self.host}/ws/google.ai.generativelanguage.v1alpha."
            f"GenerativeService.BidiGenerateContent?key={api_key}"
        )
        
        self.websocket = None
        self.is_connected = False
        self.is_setup_complete = False
        
        # Callbacks
        self.on_audio_response = on_audio_response
        self.on_transcription = on_transcription
        
        # Configuration
        self.system_prompt = system_prompt or settings.system_prompt
        self.voice_name = voice_name or settings.voice_name
        
        # Audio processing
        self.accumulated_pcm_data = []
        self.audio_chunk_count = 0
        self.response_count = 0
        
        # Configure genai for transcription (must be after api_key is set)
        genai.configure(api_key=self.api_key)
        self.transcription_model = genai.GenerativeModel("gemini-1.5-pro")
        # Log initialization info
        logger.info(f"[Gemini] GeminiLiveService initialized with model: {self.model}, voice: {self.voice_name}")
    
    async def connect(self) -> None:
        """Connect to Gemini Live API."""
        try:
            logger.info("[Gemini] Connecting to Gemini Live API...")
            self.websocket = await websockets.connect(
                self.ws_url,
                max_size=settings.max_message_size
            )
            self.is_connected = True
            logger.info("[Gemini] Connected to Gemini Live WebSocket.")
            await self._send_initial_setup()
            logger.info("[Gemini] Setup message sent. Waiting for setup completion...")
            await self._listen_for_messages()
        except websockets.exceptions.WebSocketException as e:
            logger.error(f"[Gemini] WebSocket connection failed: {e}")
            raise GeminiConnectionError(f"Failed to connect to Gemini Live: {e}")
        except Exception as e:
            logger.error(f"[Gemini] Unexpected connection error: {e}")
            raise GeminiConnectionError(f"Unexpected error: {e}")
    
    async def _send_initial_setup(self) -> None:
        """Send initial setup message to configure the session."""
        setup_message = {
            "setup": {
                "model": self.model,
                "generation_config": {
                    "response_modalities": ["AUDIO"],
                    "speech_config": {
                        "voice_config": {
                            "prebuilt_voice_config": {
                                "voice_name": self.voice_name
                            }
                        }
                    }
                },
                "system_instruction": {
                    "parts": [{"text": self.system_prompt}],
                    "role": "user"
                }
            }
        }
        
        if not self.websocket:
            raise GeminiConnectionError("WebSocket not connected")
        
        await self.websocket.send(json.dumps(setup_message))
        logger.debug("[Gemini] Setup configuration sent to Gemini.")
    
    async def _listen_for_messages(self) -> None:
        """Listen for messages from Gemini Live API."""
        if not self.websocket:
            raise GeminiConnectionError("WebSocket not connected")
        
        try:
            async for message in self.websocket:
                # Handle both binary and text messages
                if isinstance(message, bytes):
                    message_text = message.decode('utf-8')
                else:
                    message_text = message
                await self._handle_message(message_text)
        except websockets.exceptions.ConnectionClosed as e:
            logger.warning(f"[Gemini] WebSocket connection closed: {e}")
            self.is_connected = False
            self.is_setup_complete = False
        except Exception as e:
            logger.error(f"[Gemini] Error listening for messages: {e}")
            self.is_connected = False
            self.is_setup_complete = False
            raise GeminiConnectionError(f"Message listening error: {e}")
    
    async def _handle_message(self, message: str) -> None:
        """Handle incoming messages from Gemini."""
        try:
            message_data = json.loads(message)
            # Check for setup completion
            if "setupComplete" in message_data:
                if not self.is_setup_complete:
                    self.is_setup_complete = True
                    logger.info("[Gemini] Setup complete. Ready for voice chat.")
                return
            # Handle server content (responses)
            if "serverContent" in message_data:
                await self._handle_server_content(message_data["serverContent"])
        except json.JSONDecodeError as e:
            logger.error(f"[Gemini] JSON decode error: {e}")
        except Exception as e:
            logger.error(f"[Gemini] Message handling error: {e}")
    
    async def _handle_server_content(self, server_content: Dict[str, Any]) -> None:
        """Handle server content from Gemini response."""
        if "modelTurn" in server_content:
            model_turn = server_content["modelTurn"]
            parts = model_turn.get("parts", [])
            
            audio_parts = 0
            
            for part in parts:
                if "inlineData" in part:
                    inline_data = part["inlineData"]
                    mime_type = inline_data.get("mimeType", "unknown")
                    
                    if mime_type == f"audio/pcm;rate={settings.response_sample_rate}":
                        audio_data = inline_data["data"]
                        self.accumulated_pcm_data.append(audio_data)
                        audio_parts += 1
                        
                        # Send audio response to frontend
                        if self.on_audio_response:
                            await self.on_audio_response(audio_data)
            
            # Only log if we received audio
            if audio_parts > 0:
                logger.debug("🔊 Receiving AI audio response...")

        # Handle turn completion
        if server_content.get("turnComplete") == True:
            logger.info("✅ AI finished responding")
            
            if self.accumulated_pcm_data:
                logger.debug(f"🎵 Processing AI audio response ({len(self.accumulated_pcm_data)} parts)")
                
                # Convert PCM to WAV and transcribe
                try:
                    full_pcm_data = "".join(self.accumulated_pcm_data)
                    wav_data = await self._pcm_to_wav(full_pcm_data, settings.response_sample_rate)
                    transcription = await self._transcribe_audio(wav_data)
                    logger.info(f"🗣️  AI: '{transcription}'")
                    
                    if self.on_transcription:
                        await self.on_transcription(transcription)
                        
                except Exception as e:
                    logger.error(f"Transcription error: {e}")
                
                # Clear accumulated data
                self.accumulated_pcm_data = []
    
    async def send_media_chunk(self, b64_data: str, mime_type: Optional[str] = None) -> None:
        """Send audio/media data to Gemini Live API."""
        if not self.is_connected or not self.websocket:
            logger.warning("Cannot send media - not connected to Gemini")
            return
            
        if not self.is_setup_complete:
            logger.warning("Cannot send media - Gemini setup not complete")
            return

        if mime_type is None:
            mime_type = f"audio/pcm;rate={settings.audio_sample_rate}"

        message = {
            "realtime_input": {
                "media_chunks": [{
                    "mime_type": mime_type,
                    "data": b64_data
                }]
            }
        }

        try:
            await self.websocket.send(json.dumps(message))
            self.audio_chunk_count += 1
            
            # Only log on first chunk and every 100 chunks to reduce spam
            if self.audio_chunk_count == 1:
                logger.info("🎤 Started sending audio to Gemini")
            elif self.audio_chunk_count % 100 == 0:
                logger.debug(f"🎤 Audio streaming... ({self.audio_chunk_count} chunks sent)")
        except Exception as e:
            logger.error(f"Error sending media: {e}")
            raise GeminiConnectionError(f"Failed to send media: {e}")
    
    async def _pcm_to_wav(self, pcm_base64: str, sample_rate: int) -> str:
        """Convert PCM data to WAV format."""
        try:
            # Decode base64 PCM data
            pcm_data = base64.b64decode(pcm_base64)
            
            # Create WAV file in memory
            wav_buffer = io.BytesIO()
            with wave.open(wav_buffer, 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(pcm_data)
            
            wav_buffer.seek(0)
            wav_data = base64.b64encode(wav_buffer.read()).decode()
            return wav_data
            
        except Exception as e:
            logger.error(f"PCM to WAV conversion error: {e}")
            raise AudioProcessingError(f"PCM conversion failed: {e}")
    
    async def _transcribe_audio(self, wav_base64: str) -> str:
        """Transcribe audio using Gemini API."""
        try:
            # Transcribe the audio
            wav_data = base64.b64decode(wav_base64)
            result = await self.transcription_model.generate_content_async([
                {"mime_type": "audio/wav", "data": wav_data},
                "Please transcribe the spoken language in this audio accurately. "
                "Ignore any background noise or non-speech sounds."
            ])
            
            return result.text if result.text else "Transcription unavailable"
            
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            raise AudioProcessingError(f"Transcription failed: {e}")
    
    async def disconnect(self) -> None:
        """Disconnect from Gemini Live API."""
        self.is_setup_complete = False
        if self.websocket:
            try:
                await self.websocket.close()
            except Exception as e:
                logger.warning(f"Error closing websocket: {e}")
            finally:
                self.websocket = None
        
        self.is_connected = False
        self.accumulated_pcm_data = []
        self.audio_chunk_count = 0
        logger.info("👋 Disconnected from Gemini Live")
    
    @property
    def connection_status(self) -> Dict[str, bool]:
        """Get connection status."""
        return {
            "connected": self.is_connected,
            "setup_complete": self.is_setup_complete,
        }
