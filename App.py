import os
import base64
import mimetypes

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import Response
from pydantic import BaseModel
from google import genai
from google.genai import types


# ==================================
# VOICE SETU API
# ==================================

app = FastAPI(
    title="Voice Setu API",
    description="AI Voice Translation API",
    version="3.1.0"
)

MODEL = "gemini-3.8-flash"
TTS_MODEL = "gemini-3.8-flash-tts"


# ==================================
# REQUEST MODELS
# ==================================

class TranslateRequest(BaseModel):
    text: str
    source_language: str = "auto"
    target_language: str = "en"


class VoiceRequest(BaseModel):
    text: str
    voice_name: str = "Kore"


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
        "engine": "Gemini AI",
        "version": "3.1.0"
    }


# ==================================
# HEALTH
# ==================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "app": "Voice Setu"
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

    if len(request.text) > 5000:
        raise HTTPException(
            status_code=400,
            detail="Text too long"
        )

    try:

        client = get_client()

        prompt = f"""
Translate this text accurately.

Source language: {request.source_language}
Target language: {request.target_language}

Return only translated text.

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
            "source_language": request.source_language,
            "target_language": request.target_language,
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

        prompt = f"""
Listen to the audio carefully.

Transcribe the spoken words first.
Then translate them.

Source language: {source_language}
Target language: {target_language}

Return:

TRANSCRIPT:
Original spoken words

TRANSLATION:
Translated words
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
            "source_language": source_language,
            "target_language": target_language,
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
# VOICE GENERATION
# ==================================

@app.post("/api/voice/generate")
def generate_voice(request: VoiceRequest):

    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    if len(request.text) > 5000:
        raise HTTPException(
            status_code=400,
            detail="Text too long"
        )

    try:

        client = get_client()

        response = client.models.generate_content(
            model=TTS_MODEL,
            contents=request.text,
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

        audio_data = None
        audio_mime_type = None

        for candidate in response.candidates or []:

            if not candidate.content:
                continue

            for part in candidate.content.parts or []:

                if part.inline_data and part.inline_data.data:

                    audio_data = part.inline_data.data
                    audio_mime_type = part.inline_data.mime_type
                    break

            if audio_data:
                break

        if not audio_data:
            raise HTTPException(
                status_code=502,
                detail="Gemini did not return audio"
            )

        if isinstance(audio_data, str):
            encoded_audio = audio_data
        else:
            encoded_audio = base64.b64encode(
                audio_data
            ).decode("utf-8")

        return {
            "success": True,
            "app": "Voice Setu",
            "audio_base64": encoded_audio,
            "audio_format": "wav",
            "audio_mime_type": audio_mime_type or "audio/wav",
            "voice_name": request.voice_name,
            "engine": "Gemini AI"
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=502,
            detail=f"Voice generation failed: {str(e)}"
        )
        
# ==================================
# AUDIO PLAY AND DOWNLOAD
# ==================================

def create_voice_audio(request: VoiceRequest):

    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    try:
        client = get_client()

        response = client.models.generate_content(
            model=TTS_MODEL,
            contents=request.text,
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

                    mime_type = (
                        part.inline_data.mime_type or "audio/wav"
                    )

                    return audio_data, mime_type

        raise HTTPException(
            status_code=502,
            detail="No audio generated"
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Audio generation failed: {str(e)}"
        )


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
            "Content-Disposition": "inline; filename=voice_setu.wav",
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
            "Content-Disposition": "attachment; filename=voice_setu.wav",
            "Cache-Control": "no-store"
        }
    )
    
