
import os
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import Response
from pydantic import BaseModel
from google import genai
from google.genai import types
from google.genai.types import Part

app = FastAPI(
    title="Voice Setu API",
    description="AI Voice Translation API",
    version="3.0.0"
)

MODEL = "gemini-3.8-flash"
TTS_MODEL = "gemini-3.8-flash-tts"


class TranslateRequest(BaseModel):
    text: str
    source_language: str = "auto"
    target_language: str = "en"


class VoiceRequest(BaseModel):
    text: str
    voice_name: str = "Kore"


def get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(503, "Gemini API key missing")
    return genai.Client(api_key=api_key)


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

    try:
        client = get_client()

        prompt = f"""
Translate this text accurately.

Source language: {request.source_language}
Target language: {request.target_language}

Return only translated text.

Text: {request.text}
"""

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
            "source_language": request.source_language,
            "target_language": request.target_language,
            "engine": "Gemini AI"
        }

    except HTTPException:
        raise
    except Exception as e:
        print("Translation Error:", str(e))
        raise HTTPException(502, "Gemini translation failed")


@app.post("/api/audio/translate")
async def translate_audio(
    file: UploadFile = File(...),
    source_language: str = "auto",
    target_language: str = "en"
):

    try:
        client = get_client()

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
3. Keep the original meaning unchanged.

Source language: {source_language}
Target language: {target_language}

Return:

TRANSCRIPT:
Original spoken words

TRANSLATION:
Translated words
"""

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
        raise HTTPException(502, "Audio translation failed")
    finally:
        await file.close()


@app.post("/api/voice/generate")
def generate_voice(request: VoiceRequest):

    if not request.text.strip():
        raise HTTPException(400, "Text cannot be empty")

    if len(request.text) > 5000:
        raise HTTPException(400, "Text too long")

    try:
        client = get_client()

        response = client.models.generate_content(
            model=TTS_MODEL,
            contents=[{
                "role": "user",
                "parts": [{
                    "text": request.text
                }]
            }],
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

        for candidate in response.candidates or []:
            for part in candidate.content.parts or []:
                if part.inline_data and part.inline_data.data:
                    audio_data = part.inline_data.data
                    break
            if audio_data:
                break

        if not audio_data:
            raise HTTPException(502, "Audio generation failed")

        return Response(
            content=audio_data,
            media_type="audio/wav",
            headers={
                "Content-Disposition":
                'attachment; filename="voice_setu.wav"'
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        print("Voice Generation Error:", str(e))
        raise HTTPException(
            502,
            "Voice generation failed. Check model access, API key or quota."
        )
        
