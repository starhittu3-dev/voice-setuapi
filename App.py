
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import html

app = FastAPI(
    title="Voice Setu API",
    description="AI Voice Translation API",
    version="1.1.0"
)

class TranslateRequest(BaseModel):
    text: str
    source_lang: str = "hi"
    target_lang: str = "en"


@app.get("/")
def home():
    return {
        "app": "Voice Setu",
        "status": "running",
        "message": "Welcome to Voice Setu API"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "api": "Voice Setu"
    }


@app.post("/api/translate")
def translate(request: TranslateRequest):

    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    try:
        url = "https://api.mymemory.translated.net/get"

        response = requests.get(
            url,
            params={
                "q": request.text,
                "langpair": (
                    f"{request.source_lang}|{request.target_lang}"
                )
            },
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

        if data.get("responseStatus") != 200:
            raise HTTPException(
                status_code=503,
                detail="Translation service unavailable"
            )

        translated_text = data.get(
            "responseData", {}
        ).get("translatedText", "")

        if not translated_text:
            raise HTTPException(
                status_code=503,
                detail="Translation not received"
            )

        return {
            "status": "success",
            "app": "Voice Setu",
            "original_text": request.text,
            "translated_text": html.unescape(translated_text),
            "source_language": request.source_lang,
            "target_language": request.target_lang
        }

    except HTTPException:
        raise

    except requests.RequestException:
        raise HTTPException(
            status_code=503,
            detail="Translation server is temporarily unavailable"
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Something went wrong"
        )
        
