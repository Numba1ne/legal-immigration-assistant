import asyncio
import logging
from logging.handlers import RotatingFileHandler
import os
import io
from pathlib import Path
import uuid
from datetime import datetime
import uvicorn
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from openai import AsyncOpenAI

from ai_helper import get_ai_response

# Absolute Path Configuration
PROJ_ROOT = Path(__file__).parent
STATIC_DIR = PROJ_ROOT / "ui" / "static"
TEMPLATES_DIR = PROJ_ROOT / "ui"
LOGS_DIR = PROJ_ROOT / "logs"


# No longer needed - using OpenAI APIs instead


def configure_logging():
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    safety_logger = logging.getLogger("safety_audit")
    safety_logger.setLevel(logging.WARNING)
    if not safety_logger.handlers:
        LOGS_DIR.mkdir(exist_ok=True)
        log_file_path = LOGS_DIR / "safety_audit.log"
        handler = RotatingFileHandler(
            log_file_path, maxBytes=10 * 1024 * 1024, backupCount=5
        )
        formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
        handler.setFormatter(formatter)
        safety_logger.addHandler(handler)
        root_logger.info("Safety audit logger configured to write to %s", log_file_path)


#  Application Lifespan
openai_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global openai_client
    load_dotenv(PROJ_ROOT / ".env")
    configure_logging()
    logging.info("Application startup: Initializing OpenAI client...")
    try:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        openai_client = AsyncOpenAI(api_key=api_key)
        logging.info("OpenAI client initialized successfully.")
    except Exception as e:
        logging.critical(
            "Fatal: Failed to initialize OpenAI client on startup.",
            exc_info=True,
        )
        raise RuntimeError("Could not initialize OpenAI client.") from e
    yield
    logging.info("Application shutdown: Cleaning up resources.")
    if openai_client and hasattr(openai_client, "close"):
        await openai_client.close()
    logging.info("OpenAI client closed successfully.")


app = FastAPI(
    title="Legal Immigrant Bureaucracy Navigator",
    description="Voice assistant for navigating government forms and legal procedures in native dialects.",
    version="1.0.0",
    lifespan=lifespan,
)
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Supported languages and dialects mapping
# Maps user-friendly names to OpenAI Whisper language codes and TTS voices
SUPPORTED_LANGUAGES = {
    "es-US": {  # Tex-Mex Spanish / US Spanish
        "name": "Spanish (US/Tex-Mex)",
        "whisper_code": "es",  # Whisper uses ISO 639-1 codes
        "tts_voice": "nova",  # OpenAI TTS voices: alloy, echo, fable, onyx, nova, shimmer
    },
    "ht": {  # Haitian Creole
        "name": "Haitian Creole",
        "whisper_code": "ht",
        "tts_voice": "shimmer",
    },
    "es-MX": {  # Mexican Spanish
        "name": "Spanish (Mexico)",
        "whisper_code": "es",
        "tts_voice": "nova",
    },
    "en-US": {  # English (US)
        "name": "English (US)",
        "whisper_code": "en",
        "tts_voice": "alloy",
    },
}

# Default language (can be changed via WebSocket message or query param)
DEFAULT_LANGUAGE = "es-US"


#  HTTP Routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    # Read and return the HTML file directly since it's a single-page app
    html_path = TEMPLATES_DIR / "index.html"
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)


@app.get("/languages")
async def get_languages():
    """Return list of supported languages."""
    return {
        "languages": [
            {"code": code, "name": info["name"]}
            for code, info in SUPPORTED_LANGUAGES.items()
        ],
        "default": DEFAULT_LANGUAGE,
    }


@app.get("/health")
async def health_check():
    """Basic health check endpoint for load balancers and orchestrators."""
    return {
        "status": "healthy",
        "service": "Legal Immigration Assistant",
        "version": "1.0.0"
    }


@app.get("/ready")
async def readiness_check():
    """Readiness check - verifies all critical services are initialized."""
    ready = True
    services = {}

    # Check if OpenAI client is initialized
    if openai_client:
        services["openai_whisper_tts"] = "ready"
    else:
        services["openai_whisper_tts"] = "not_ready"
        ready = False

    # Check if AI clients are available (from ai_helper module)
    try:
        from ai_helper import openai_client as ai_openai_client, gemini_model
        if ai_openai_client:
            services["openai_llm"] = "ready"
        else:
            services["openai_llm"] = "not_configured"

        if gemini_model:
            services["gemini"] = "ready"
        else:
            services["gemini"] = "not_configured"
    except Exception as e:
        services["ai_clients"] = f"error: {str(e)}"
        ready = False

    status_code = 200 if ready else 503
    return {
        "status": "ready" if ready else "not_ready",
        "services": services,
        "service": "Legal Immigration Assistant",
        "version": "1.0.0"
    }, status_code


#  Real-Time WebSocket Endpoint
@app.websocket("/ws/talk")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    session_id = str(uuid.uuid4())
    logging.info(
        f"[{session_id}] WebSocket connection accepted from {websocket.client.host}"
    )
    conversation_history = []

    # Initialize language settings (default, can be changed via WebSocket message)
    current_language = DEFAULT_LANGUAGE
    language_info = SUPPORTED_LANGUAGES[current_language]

    try:
        while True:
            # Receive message (can be text or bytes)
            message = await websocket.receive()

            # Handle text messages (language changes)
            if "text" in message:
                try:
                    data = json.loads(message["text"])
                    if data.get("type") == "language_change":
                        requested_language = data.get("language")
                        if requested_language in SUPPORTED_LANGUAGES:
                            current_language = requested_language
                            language_info = SUPPORTED_LANGUAGES[current_language]
                            logging.info(
                                f"[{session_id}] Language changed to: {current_language}"
                            )
                            await websocket.send_json(
                                {"type": "language_confirmed", "language": current_language}
                            )
                        else:
                            logging.warning(
                                f"[{session_id}] Invalid language requested: {requested_language}"
                            )
                            await websocket.send_json(
                                {"type": "error", "message": "Unsupported language"}
                            )
                        continue
                except (json.JSONDecodeError, KeyError) as e:
                    logging.warning(
                        f"[{session_id}] Invalid JSON in text message: {e}"
                    )
                continue

            # Handle binary messages (audio)
            if "bytes" not in message:
                continue

            raw_audio_data = message["bytes"]
            if not raw_audio_data:
                continue

            turn_start_time = datetime.utcnow()
            logging.info(
                f"[{session_id}] Received {len(raw_audio_data)} bytes of webm audio."
            )

            transcript = ""
            try:
                # Create audio file buffer for Whisper API (accepts webm directly)
                audio_file = io.BytesIO(raw_audio_data)
                audio_file.name = "audio.webm"

                # Use OpenAI Whisper for speech-to-text
                transcription = await openai_client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language=language_info["whisper_code"],
                )

                transcript = transcription.text.strip()

            except Exception as e:
                logging.error(f"[{session_id}] Whisper STT request failed: {e}", exc_info=True)
                # Language-appropriate error messages
                error_messages = {
                    "es-US": "Error al procesar el audio. Por favor, intenta de nuevo.",
                    "ht": "Erè pou trete odyo a. Tanpri, eseye ankò.",
                    "es-MX": "Error al procesar el audio. Por favor, intenta de nuevo.",
                    "en-US": "Error processing audio. Please try again.",
                }
                error_msg = error_messages.get(
                    current_language, "Error processing audio. Please try again."
                )
                await websocket.send_json({"type": "error", "message": error_msg})
                continue

            time_after_stt = datetime.utcnow()
            logging.info(
                f"[{session_id}] PERF: STT took {(time_after_stt - turn_start_time).total_seconds():.2f}s"
            )

            if not transcript:
                logging.warning(f"[{session_id}] STT call returned no transcript.")
                # Language-appropriate "I didn't catch that" messages
                error_messages = {
                    "es-US": "No pude entender eso. Por favor, intenta de nuevo.",
                    "ht": "Mwen pa t ka konprann sa. Tanpri, eseye ankò.",
                    "es-MX": "No pude entender eso. Por favor, intenta de nuevo.",
                    "en-US": "I didn't catch that. Please try again.",
                }
                error_msg = error_messages.get(
                    current_language, "I didn't catch that. Please try again."
                )
                await websocket.send_json({"type": "status", "message": error_msg})
                continue

            logging.info(f"[{session_id}] Final transcript: '{transcript}'")

            response_text = await get_ai_response(
                transcript=transcript,
                conversation_history=conversation_history,
                session_id=session_id,
                timestamp=datetime.utcnow().isoformat(),
                language=current_language,
            )
            time_after_llm = datetime.utcnow()
            logging.info(
                f"[{session_id}] PERF: AI (LLM) response took {(time_after_llm - time_after_stt).total_seconds():.2f}s"
            )
            conversation_history.append({"role": "user", "content": transcript})
            conversation_history.append({"role": "assistant", "content": response_text})

            # Use OpenAI TTS for text-to-speech
            tts_response = await openai_client.audio.speech.create(
                model="tts-1",
                voice=language_info["tts_voice"],
                input=response_text,
            )

            time_after_tts = datetime.utcnow()
            logging.info(
                f"[{session_id}] PERF: TTS synthesis took {(time_after_tts - time_after_llm).total_seconds():.2f}s"
            )

            # Stream the audio response
            audio_content = await tts_response.aread()
            await websocket.send_bytes(audio_content)
            total_turn_time = (datetime.utcnow() - turn_start_time).total_seconds()
            logging.info(
                f"[{session_id}] PERF: Full turn processed in {total_turn_time:.2f}s"
            )

    except WebSocketDisconnect:
        logging.info(
            f"[{session_id}] Client {websocket.client.host} disconnected gracefully."
        )
    except RuntimeError as e:
        # Handle "Cannot call receive once a disconnect message has been received" error
        if "disconnect message has been received" in str(e):
            logging.info(
                f"[{session_id}] Client {websocket.client.host} disconnected (disconnect message received)."
            )
        else:
            logging.error(
                f"[{session_id}] Runtime error in WebSocket loop: {e}",
                exc_info=True,
            )
    except Exception as e:
        logging.error(
            f"[{session_id}] An unexpected error occurred in the WebSocket loop: {e}",
            exc_info=True,
        )
    finally:
        logging.info(
            f"[{session_id}] Closing WebSocket connection for {websocket.client.host}."
        )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    logging.info(f"Starting server on http://localhost:{port}")
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
