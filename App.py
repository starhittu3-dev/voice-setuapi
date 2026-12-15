
import os
import base64
import mimetypes
import io
import wave
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import Response
from pydantic import BaseModel, Field
from google import genai
from google.genai import types


# ==================================
# VOICE SETU API V4.0
# ==================================

app = FastAPI(
    title="Voice Setu API",
    description="Multilingual AI Voice Translation API",
    version="4.0.0"
)

MODEL = "gemini-3.8-flash"
TTS_MODEL = "gemini-3.8-flash-tts"


# ==================================
# SUPPORTED LANGUAGES
# ==================================

LANGUAGES = {
    "hi": "Hindi",
    "en": "English",
    "ko": "Korean",
    "ja": "Japanese",
    "gu": "Gujarati",
    "mr": "Marathi",
    "ta": "Tamil",
    "te": "Telugu",
    "bn": "Bengali",
    "pa": "Punjabi",
    "ne": "Nepali"
}


# ==================================
# REQUEST MODELS
# ==================================

class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    source_language: str = "auto"
    target_language: str = "en"


class VoiceRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    voice_name: str = "Kore"
    target_language: str = "en"


# ==================================
# LANGUAGE VALIDATION
# ==================================

def validate_language(language, allow_auto=False):

    language = language.lower().strip()

    if allow_auto and language == "auto":
        return language

    if language not in LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Unsupported language",
                "supported_languages": LANGUAGES
            }
        )

    return language


# ==================================
# GEMINI CLIENT
# ==================================

def get_client():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Gemini API key missing"
        )

    return genai.Client(
        api_key=api_key,
        http_options={"api_version": "v1beta"}
    )


# ==================================
# HOME
# ==================================

@app.get("/")
def home():

    return {
        "app": "Voice Setu",
        "status": "running",
        "version": "4.0.0",
        "engine": "Gemini AI",
        "languages": len(LANGUAGES)
    }


# ==================================
# HEALTH
# ==================================

@app.get("/health")
def health():

    return {
        "app": "Voice Setu",
        "status": "healthy"
    }


# ==================================
# LANGUAGE LIST
# ==================================

@app.get("/api/languages")
def get_languages():

    return {
        "success": True,
        "total_languages": len(LANGUAGES),
        "languages": [
            {
                "code": code,
                "name": name
            }
            for code, name in LANGUAGES.items()
        ]
    }


# ==================================
# TEXT TRANSLATION
# ==================================

@app.post("/api/translate")
def translate(request: TranslateRequest):

    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    source = validate_language(
        request.source_language,
        allow_auto=True
    )

    target = validate_language(
        request.target_language
    )

    try:

        client = get_client()

        source_name = (
            "Automatically detect"
            if source == "auto"
            else LANGUAGES[source]
        )

        target_name = LANGUAGES[target]

        prompt = f"""
Translate the following text accurately.

Source language: {source_name}
Target language: {target_name}

Rules:
1. Preserve the original meaning.
2. Use natural language.
3. Do not add explanations.
4. Return only translated text.

Text:
{request.text}
"""

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        if not response.text:
            raise HTTPException(
                status_code=502,
                detail="Empty translation response"
            )

        return {
            "success": True,
            "app": "Voice Setu",
            "original_text": request.text,
            "translated_text": response.text.strip(),
            "source_language": source,
            "target_language": target,
            "engine": "Gemini AI"
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Translation failed: {str(e)}"
        )


# ==================================
# AUDIO TRANSLATION
# ==================================

@app.post("/api/audio/translate")
async def translate_audio(
    file: UploadFile = File(...),
    source_language: str = "auto",
    target_language: str = "en"
):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Audio file required"
        )

    source = validate_language(
        source_language,
        allow_auto=True
    )

    target = validate_language(target_language)

    audio_data = await file.read()

    if not audio_data:
        raise HTTPException(
            status_code=400,
            detail="Audio file is empty"
        )

    if len(audio_data) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Audio must be under 15 MB"
        )

    try:

        client = get_client()

        mime_type = (
            file.content_type
            or mimetypes.guess_type(file.filename)[0]
            or "audio/mpeg"
        )

        audio_part = types.Part.from_bytes(
            data=audio_data,
            mime_type=mime_type
        )

        source_name = (
            "Automatically detect"
            if source == "auto"
            else LANGUAGES[source]
        )

        target_name = LANGUAGES[target]

        prompt = f"""
Listen to the supplied audio carefully.

First identify the spoken words.
Then translate the speech.

Source language: {source_name}
Target language: {target_name}

Return in this format:

TRANSCRIPT:
Original spoken words

TRANSLATION:
Translated words

Do not invent missing speech.
"""

        response = client.models.generate_content(
            model=MODEL,
            contents=[
                prompt,
                audio_part
            ]
        )

        if not response.text:
            raise HTTPException(
                status_code=502,
                detail="Audio translation returned empty response"
            )

        return {
            "success": True,
            "app": "Voice Setu",
            "filename": file.filename,
            "source_language": source,
            "target_language": target,
            "transcription": response.text.strip(),
            "engine": "Gemini AI"
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Audio translation failed: {str(e)}"
        )


# ==================================
# VOICE GENERATION ENGINE
# ==================================


def create_voice_audio(request: VoiceRequest):

    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    target = validate_language(request.target_language)

    try:
        client = get_client()

        prompt = f"""
Speak the following text in {LANGUAGES[target]}.
Speak naturally and clearly.

Text:
{request.text}
"""

        response = client.models.generate_content(
            model=TTS_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=request.voice_name
                        )
                    )
                )
            )
        )

        for candidate in response.candidates or []:
            if not candidate.content:
                continue

            for part in candidate.content.parts or []:
                if part.inline_data and part.inline_data.data:

                    audio_data = part.inline_data.data

                    if isinstance(audio_data, str):
                        audio_data = base64.b64decode(audio_data)

                    audio_data = bytes(audio_data)

                    if audio_data[:4] == b"RIFF":
                        return audio_data, "audio/wav"

                    output = io.BytesIO()

                    with wave.open(output, "wb") as wav:
                        wav.setnchannels(1)
                        wav.setsampwidth(2)
                        wav.setframerate(24000)
                        wav.writeframes(audio_data)

                    return output.getvalue(), "audio/wav"

        raise HTTPException(
            status_code=502,
            detail="No audio generated"
        )
           
     
    except Exception as e:
        raise HTTPException(
             status_code=502,
             detail=f"Voice generation 
 failed: {str(e)}"
         )

# ==================================
# VOICE GENERATION API
# ==================================

@app.post("/api/voice/generate")
def generate_voice(request: VoiceRequest):

    audio_data, mime_type = create_voice_audio(request)

    return {
        "success": True,
        "app": "Voice Setu",
        "audio_base64": base64.b64encode(
            audio_data
        ).decode("utf-8"),
        "audio_mime_type": mime_type,
        "voice_name": request.voice_name,
        "target_language": request.target_language,
        "engine": "Gemini AI"
    }


# ==================================
# PLAY AUDIO
# ==================================

@app.post("/api/voice/play")
def play_voice(request: VoiceRequest):

    audio_data, mime_type = create_voice_audio(request)

    return Response(
        content=audio_data,
        media_type=mime_type,
        headers={
            "Content-Disposition": "inline; filename=voice_setu_audio",
            "Cache-Control": "no-store"
        }
    )


# ==================================
# DOWNLOAD AUDIO
# ==================================

@app.post("/api/voice/download")
def download_voice(request: VoiceRequest):

    audio_data, mime_type = create_voice_audio(request)

    return Response(
        content=audio_data,
        media_type=mime_type,
        headers={
            "Content-Disposition": "attachment; filename=voice_setu_audio",
            "Cache-Control": "no-store"
        }
    )
    
