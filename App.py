
import os
from  Python

import os
from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
from google import genai
from google.genai.types import Part

app = FastAPI(
    title="Voice Setu API",
    description="AI Voice Translation API",
    version="2.1.0"
)

MODEL = "gemini-3.8-flash"


class TranslateRequest(BaseModel):
    text: str
    source_language: str = "auto"
    target_language: str = "en"


@app.get("/")
def home():
    return {
        "app": "Voice Setu",
        "status": "running",
        "engine": "Gemini AI"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/translate")
def translate(request: TranslateRequest):

    if not request.text.strip():
        raise HTTPException(400, "Text cannot be empty")

    if len(request.text) > 5000:
        raise HTTPException(400, "Text too long")

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise HTTPException(503, "Gemini API key missing")

    prompt = f"""
Translate this text.

Source language: {request.source_language}
Target language: {request.target_language}

Return only translated text.

Text: {request.text}
"""

    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        result = (response.text or "").strip()

        if not result:
            raise HTTPException(502, "Empty translation")

        return {
            "success": True,
            "app": "Voice Setu",
            "original_text": request.text,
            "translated_text": result,
            "engine": "Gemini AI"
        }

    except HTTPException:
        raise
    except Exception as e:
        print("Translation Error:", str(e))
        raise HTTPException(
            502,
            "Gemini translation failed"
        )


@app.post("/api/audio/translate")
async def translate_audio(
    file: UploadFile = File(...),
    source_language: str = "auto",
    target_language: str = "en"
):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise HTTPException(503, "Gemini API key missing")

    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(400, "Please upload an audio file")

    audio_data = await file.read()

    if not audio_data:
        raise HTTPException(400, "Audio file is empty")

    if len(audio_data) > 15 * 1024 * 1024:
        raise HTTPException(413, "Audio file must be under 15 MB")

    prompt = f"""
Listen to the uploaded audio carefully.

1. Transcribe the spoken words accurately.
2. Translate the transcript into {target_language}.
3. Keep the meaning unchanged.
4. Do not invent missing words.

Source language: {source_language}
Target language: {target_language}

Return in this format:

TRANSCRIPT:
Original spoken words

TRANSLATION:
Translated words
"""

    try:
        client = genai.Client(api_key=api_key)

        audio_part = Part.from_bytes(
            data=audio_data,
            mime_type=file.content_type
        )

        response = client.models.generate_content(
            model=MODEL,
            contents=[prompt, audio_part]
        )

        result = (response.text or "").strip()

        if not result:
            raise HTTPException(502, "Audio processing failed")

        return {
            "success": True,
            "app": "Voice Setu",
            "filename": file.filename,
            "source_language": source_language,
            "target_language": target_language,
            "audio_translation": result,
            "engine": "Gemini AI"
        }

    except HTTPException:
        raise
    except Exception as e:
        print("Audio Error:", str(e))
        raise HTTPException(
            502,
            "Audio translation failed. Check API key, quota or audio format."
        )
    finally:
        await file.close() fastapi, HTTPException
from pydantic import BaseModel
from google import genai

app = fastapi(
    title="Voice Setu API",
    description="fastapiAI Voice Translation API",
    version="2.0.0"
)

class TranslateRequest(BaseModel):
    text: str
    source_language: str = "auto"
    target_language: str = "en"


@app.get("/")
def home():
    return {
        "app": "Voice Setu",
        "status": "running",
        "engine": "Gemini AI"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/translate")
def translate(request: TranslateRequest):
    if not request.text.strip():
        raise HTTPException(400, "Text cannot be empty")

    if len(request.text) > 5000:
        raise HTTPException(400, "Text too long")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(503, "Gemini API key missing")

    prompt = f"""
Translate this text.
Source language: {request.source_language}
Target language: {request.target_language}
Return only translated text.

Text: {request.text}
"""

    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt
        )

        result = (response.text or "").strip()

        if not result:
            raise HTTPException(502, "Empty translation")

        return {
            "success": True,
            "app": "Voice Setu",
            "original_text": request.text,
            "translated_text": result,
            "source_language": request.source_language,
            "target_language": request.target_language,
            "engine": "Gemini AI"
        }

    except HTTPException:
        raise

    except Exception as e:
        print("Gemini Error:", str(e))
        raise HTTPException(
            502,
            "Gemini translation failed. Check API key or quota."
        )
        
