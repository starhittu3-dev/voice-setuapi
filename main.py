import os
import httpx

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(
    title="Voice Setu API",
    description="AI Translation API",
    version="2.0.0"
)

LIBRE_URL = os.getenv(
    "LIBRETRANSLATE_URL",
    "https://libretranslate.com/translate"
)

LIBRE_API_KEY = os.getenv("LIBRETRANSLATE_API_KEY", "")


class TranslateRequest(BaseModel):
    text: str
    source_lang: str = "auto"
    target_lang: str = "en"


@app.get("/")
def home():
    return {
        "app": "Voice Setu",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/translate")
async def translate(request: TranslateRequest):

    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    payload = {
        "q": request.text,
        "source": request.source_lang,
        "target": request.target_lang,
        "format": "text"
    }

    if LIBRE_API_KEY:
        payload["api_key"] = LIBRE_API_KEY

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                LIBRE_URL,
                json=payload
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"Translation provider error: {response.text[:500]}"
            )

        data = response.json()
        translated_text = data.get("translatedText")

        if not translated_text:
            raise HTTPException(
                status_code=502,
                detail="Translation result is empty"
            )

        return {
            "status": "success",
            "original_text": request.text,
            "translated_text": translated_text,
            "source_lang": request.source_lang,
            "target_lang": request.target_lang,
            "provider": "LibreTranslate"
        }

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Translation server timed out"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Cannot connect to translation server"
        )
        
