# Outfit Buddy

An AI-powered fashion assistant that provides real-time outfit advice through video chat using Google's Gemini Live API.

## Features

- 🎥 **Real-time Video Chat**: Interactive fashion consultation with live video
- 🗣️ **Voice Interaction**: Natural conversation with AI using Gemini Live
- 👗 **Fashion Advice**: Get personalized outfit recommendations and styling tips
- 📱 **Web-based**: No app installation required, works in modern browsers
- 🎨 **User-friendly**: Clean, intuitive interface for seamless experience

## Architecture

### Backend (`src/`)
- **FastAPI** web framework with WebSocket support
- **Modular design** with separate services and API layers
- **Gemini Live API** integration for real-time AI interaction
- **Clean configuration** management with environment variables

### Frontend (`frontend/`)
- **Vanilla JavaScript** for maximum compatibility
- **WebRTC** for camera and microphone access
- **WebSocket** communication with backend
- **Real-time audio** processing and playback

## Quick Start

### Prerequisites

- Python 3.8+
- Google AI API key (for Gemini Live)
- Modern web browser with camera/microphone permissions

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd outfit-buddy
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env and add your Google API key
   ```

4. **Run the application**
   ```bash
   python -m src.main
   ```

5. **Open your browser**
   Navigate to `http://localhost:8000`

## Configuration

Environment variables (see `.env.example`):

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GOOGLE_API_KEY` | ✅ | - | Google AI API key for Gemini Live |
| `HOST` | ❌ | `0.0.0.0` | Server host address |
| `PORT` | ❌ | `8000` | Server port |
| `DEBUG` | ❌ | `false` | Enable debug mode |
| `GEMINI_MODEL` | ❌ | `models/gemini-2.0-flash-exp` | Gemini model to use |
| `VOICE_NAME` | ❌ | `Charon` | Voice for AI responses |

## API Endpoints

### REST API
- `GET /api/v1/health` - Health check
- `GET /api/v1/status` - Connection status

### WebSocket
- `WS /api/v1/ws` - Real-time communication

## Development

### Project Structure
```
outfit-buddy/
├── src/                    # Backend source code
│   ├── api/               # API endpoints and routes
│   ├── core/              # Core utilities (config, logging, exceptions)
│   ├── services/          # Business logic services
│   └── main.py            # Application entry point
├── frontend/              # Frontend web application
├── tests/                 # Test suite
├── requirements.txt       # Python dependencies
└── .env.example          # Environment configuration template
```

### Code Quality

The codebase follows modern Python practices:

- **Type hints** for better code clarity
- **Async/await** for optimal performance
- **Proper error handling** with custom exceptions
- **Structured logging** with colored output
- **Configuration management** via environment variables
- **Modular architecture** for maintainability

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/ tests/
flake8 src/ tests/
mypy src/
```

## Deployment

### Docker (Recommended)

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY src/ src/
COPY frontend/ frontend/

ENV HOST=0.0.0.0
ENV PORT=8000

EXPOSE 8000
CMD ["python", "-m", "src.main"]
```

### Traditional Deployment

1. Install dependencies in production environment
2. Set environment variables
3. Run with a production ASGI server like Gunicorn:
   ```bash
   gunicorn src.main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

## Security Considerations

- Store API keys securely (environment variables, not in code)
- Use HTTPS in production
- Configure CORS properly for your domain
- Implement rate limiting for API endpoints
- Validate and sanitize user inputs

## Troubleshooting

### Common Issues

1. **API Key Not Working**
   - Ensure your Google AI API key is valid and has Gemini Live access
   - Check the `.env` file is properly configured

2. **WebSocket Connection Fails**
   - Verify firewall settings allow WebSocket connections
   - Check browser console for error messages

3. **Audio Not Working**
   - Ensure browser has microphone permissions
   - Check if HTTPS is required for your deployment

4. **Camera Not Accessible**
   - Grant camera permissions in browser
   - Verify camera is not being used by another application

### Logs

Check application logs for detailed error information:
```bash
python -m src.main
```

Enable debug mode for more verbose logging:
```bash
DEBUG=true python -m src.main
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure code quality checks pass
6. Submit a pull request

## License

[Add your license here]

## Support

For issues and questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review the API documentation
