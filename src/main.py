"""Main FastAPI application for Outfit Buddy."""

import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from src.core import setup_logging, get_logger, settings
from src.api import router


# Setup logging
setup_logging(level="INFO" if not settings.debug else "DEBUG")
logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    
    app = FastAPI(
        title="Outfit Buddy",
        description="AI-powered fashion assistant with real-time video chat",
        version="1.0.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # In production, specify exact origins
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include API router first (this is important for routing precedence)
    app.include_router(router, prefix="/api/v1")
    
    # Add specific root endpoint
    @app.get("/")
    async def root():
        """Serve the main page."""
        from fastapi.responses import FileResponse
        frontend_dir = Path(__file__).parent.parent / "frontend"
        index_path = frontend_dir / "index.html"
        if index_path.exists():
            return FileResponse(str(index_path))
        else:
            return {"message": "Frontend not found"}
    
    # Mount static files for assets (CSS, JS, etc.) but not on root
    frontend_dir = Path(__file__).parent.parent / "frontend"
    if frontend_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(frontend_dir)), name="assets")
        logger.info(f"📁 Serving static files from: {frontend_dir}")
    else:
        logger.warning(f"⚠️  Frontend directory not found: {frontend_dir}")
    
    @app.on_event("startup")
    async def startup_event():
        """Application startup event."""
        logger.info("🚀 Outfit Buddy starting up...")
        logger.info(f"🔧 Configuration: Model={settings.gemini_model}, Voice={settings.voice_name}")
        
        # Validate configuration
        if not settings.google_api_key:
            logger.error("❌ Google API key not configured!")
            raise ValueError("GOOGLE_API_KEY environment variable is required")
        
        logger.info("✅ Outfit Buddy ready!")
    
    @app.on_event("shutdown")
    async def shutdown_event():
        """Application shutdown event."""
        logger.info("👋 Outfit Buddy shutting down...")
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"🌐 Starting server on {settings.host}:{settings.port}")
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info" if not settings.debug else "debug"
    )
    try:
            logger.info(f"🌐 Starting server on {settings.host}:{settings.port}")
            uvicorn.run(
                "src.main:app",
                host=settings.host,
                port=settings.port,
                reload=settings.debug,
                log_level="info" if not settings.debug else "debug"
            )
    except KeyboardInterrupt:
            logger.info("👋 Server stopped by user (Ctrl+C)")
            exit(0)
