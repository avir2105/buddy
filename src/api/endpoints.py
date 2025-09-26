"""API endpoints for Outfit Buddy."""

import os
from typing import Dict, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException

from src.core import get_logger, settings
from src.core.exceptions import WebSocketError, ConfigurationError
from src.services import WebSocketManager


logger = get_logger(__name__)
router = APIRouter()

# Global WebSocket manager instance
ws_manager = WebSocketManager()


@router.get("/health", tags=["Health"])
async def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "outfit-buddy",
        "version": "1.0.0"
    }


@router.get("/status", tags=["Status"])
async def get_status() -> Dict[str, Any]:
    """Get connection status for debugging."""
    return {
        "service_status": "running",
        "connections": ws_manager.connection_status,
        "configuration": {
            "model": settings.gemini_model,
            "voice": settings.voice_name,
            "audio_rate": settings.audio_sample_rate,
        }
    }


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time communication."""
    import asyncio
    try:
        # Get API key from environment
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            logger.error("Google API key not configured")
            await websocket.close(code=1008, reason="API key not configured")
            return

        # Connect WebSocket manager
        await ws_manager.connect(websocket, api_key)

        # Handle messages
        while True:
            try:
                data = await websocket.receive()
                await ws_manager.handle_message(data)
            except (WebSocketDisconnect, asyncio.CancelledError, KeyboardInterrupt):
                # Clean exit on disconnect or shutdown, no error log
                break
            except Exception as e:
                logger.error(f"❌ WebSocket message error: {e}")
                break
    except (WebSocketDisconnect, asyncio.CancelledError, KeyboardInterrupt):
        # Clean exit on disconnect or shutdown
        pass
    except Exception as e:
        logger.error(f"❌ WebSocket endpoint error: {e}")
    finally:
        await ws_manager.disconnect()
        disconnect_logged = False
        try:
            # Get API key from environment
            api_key = os.getenv("GOOGLE_API_KEY")
            if not api_key:
                logger.error("Google API key not configured")
                await websocket.close(code=1008, reason="API key not configured")
                return

            # Connect WebSocket manager
            await ws_manager.connect(websocket, api_key)

            # Handle messages
            while True:
                try:
                    # Receive data from frontend
                    data = await websocket.receive()
                    await ws_manager.handle_message(data)
                except WebSocketDisconnect:
                    if not disconnect_logged:
                        logger.info("👋 WebSocket client disconnected")
                        disconnect_logged = True
                    break
                except Exception as e:
                    if not disconnect_logged:
                        logger.error(f"❌ WebSocket message error: {e}")
                    disconnect_logged = True
                    break
        except WebSocketDisconnect:
            if not disconnect_logged:
                logger.info("👋 WebSocket client disconnected during connection")
        except Exception as e:
            logger.error(f"❌ WebSocket endpoint error: {e}")
        finally:
            await ws_manager.disconnect()
