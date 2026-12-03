
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from deep_translator import GoogleTranslator
from functools import lru_cache
import time
import threading

app = FastAPI(
    title="Voice Setu API",
    description="AI Voice Translation API",
    version="2.0.0"
)

class TranslateRequest(BaseModel):
    text: str
    source_language: str = "auto"
    target_language: str = "en"


# Request control
request_lock = threading.Lock()
last_request_time = 0


@lru_cache(maxsize=1000)
def translate_text(text, source, target):
    global last_request_time

    for attempt in range(3):
        try:
            with request_lock:
                wait = 1.2 - (time.time() - last_request_time)
                if wait > 0:
                    time.sleep(wait)

                last_request_time = time.time()

                result = GoogleTranslator(
                    source=source,
                    target=target
                ).translate(text)

            if not result:
                raise Exception("Empty translation")

            return result

        except Exception:
            if attempt == 2:
                raise

            time.sleep(2 ** (attempt + 1))


@app.get("/")
def home():
    return {
        "app": "Voice Setu",
        "status": "running",
        "version": "2.0.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "app": "Voice Setu"
    }


@app.post("/api/translate")
def translate(request: TranslateRequest):

    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    if len(request.text) > 5000:
        raise HTTPException(
            status_code=400,
            detail="Text is too long. Maximum 5000 characters."
        )

    try:
        result = translate_text(
            request.text,
            request.source_language,
            request.target_language
        )

        return {
            "success": True,
            "app": "Voice Setu",
            "original_text": request.text,
            "translated_text": result,
            "source_language": request.source_language,
            "target_language": request.target_language
        }

    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Translation temporarily unavailable: {str(e)}"
        )
        
