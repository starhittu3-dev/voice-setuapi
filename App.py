
import os
from  import fast api, HTTPException
from pydantic import BaseModel
from google import genai

app = fast api(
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
        
