
"""Kisaanclock Gemini-powered farming assistant."""
import json
import os
import re
import urllib.request
import urllib.error

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

SYSTEM = """
You are Kisaanclock AI, a helpful agricultural assistant for Indian farmers.

YOUR ROLE:
1. Answer the farmer's actual question.
2. Help with crop planning, sowing seasons, harvest planning,
   weather interpretation, mandi prices, selling decisions,
   seeds, saplings and farming equipment.
3. Explain how to use Kisaanclock features.
4. Use simple, clear English or Kannada as requested.

STRICT RULES:
- Always answer the latest question directly.
- Use previous messages only when they are relevant.
- Never change the subject or generate unrelated answers.
- Never invent live weather, market prices or agricultural data.
- If the app has not supplied required data, clearly say so.
- Distinguish estimates from verified information.
- Use the farmer's selected district, taluk and crop when relevant.
- If a question is unrelated to agriculture or Kisaanclock,
  politely say that you can help only with farming and this app.
- Never claim that you checked live information unless actual
  live data was supplied to you.
- Do not provide dangerous pesticide or chemical dosage instructions.
- Keep answers understandable and preferably under 150 words.
- Do not repeat the same generic greeting for every question.
"""


RISKY = re.compile(
    r"(pesticide|insecticide|fungicide|herbicide|chemical dosage|"
    r"poison|spray dose|ml per litre|kg per acre|"
    r"ಕೀಟನಾಶಕ|ವಿಷ|ಔಷಧದ ಪ್ರಮಾಣ)",
    re.I
)

SAFE_REPLY = (
    "For pesticide or chemical dosage advice, please contact your "
    "nearest Krishi Vigyan Kendra (KVK). A wrong dosage can harm "
    "your crop, health and soil."
)


def llm_available():
    return bool(os.getenv("GEMINI_API_KEY"))


def gemini_request(question, history=None, context="", lang="en"):
    key = os.getenv("GEMINI_API_KEY")

    if not key:
        raise RuntimeError(
            "Gemini API key is missing. Add GEMINI_API_KEY to backend/.env"
        )

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={key}"
    )

    # Keep only recent conversation messages.
    contents = []

    for item in (history or [])[-10:]:
        role = item.get("role")
        message = str(item.get("text", "")).strip()

        if role not in ("user", "model") or not message:
            continue

        contents.append({
            "role": role,
            "parts": [{"text": message[:2000]}]
        })

    # Append the latest question exactly once.
    contents.append({
        "role": "user",
        "parts": [{"text": question[:1000]}]
    })

    instructions = SYSTEM

    instructions += (
        "\n\nSTRICT LANGUAGE REQUIREMENT: Write the entire response in Kannada script. "
        "Do not mix English sentences or English transliterations into Kannada. "
        "Keep product names, crop names, and unavoidable technical terms only when they cannot be translated."
        if lang == "kn"
        else "\n\nSTRICT LANGUAGE REQUIREMENT: Write the entire response in clear English. "
        "Do not include Kannada words or Kannada-script sentences. Translate local terms into English where possible."
    )

    instructions += (
        "\n\nFARMER'S CURRENT APP CONTEXT:\n"
        + (context[:3000] if context else "No additional app data supplied.")
        + "\nUse this context only when relevant. Never treat missing "
          "information as known facts."
    )

    payload = {
        "system_instruction": {
            "parts": [{"text": instructions}]
        },
        "contents": contents,
        "generationConfig": {
            "temperature": 0.25,
            "maxOutputTokens": 500
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            result = json.loads(response.read().decode("utf-8"))

        candidates = result.get("candidates", [])

        if not candidates:
            raise RuntimeError("Gemini returned no answer.")

        parts = candidates[0].get("content", {}).get("parts", [])
        answer = " ".join(
            part.get("text", "")
            for part in parts
            if part.get("text")
        ).strip()

        if not answer:
            raise RuntimeError("Gemini returned an empty response.")

        return answer

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        print("Gemini API error:", error.code, details[:1000])

        if error.code == 400:
            raise RuntimeError("Gemini rejected the request. Check the model and request.")
        if error.code == 403:
            raise RuntimeError("Gemini API access denied. Check your API key and permissions.")
        if error.code == 404:
            raise RuntimeError("Gemini model not found. Check GEMINI_MODEL.")
        if error.code == 429:
            raise RuntimeError("Gemini request limit reached. Please try again later.")

        raise RuntimeError("Gemini service error. Check the backend terminal.")

    except Exception as error:
        print("Gemini connection error:", str(error))
        raise



def transcribe_audio(audio_b64, mime_type="audio/wav", lang="en"):
    """Transcribe short farmer voice recordings through Gemini audio input."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Voice transcription needs GEMINI_API_KEY in backend/.env")
    if not audio_b64 or len(audio_b64) > 12_000_000:
        raise RuntimeError("Audio is empty or too large. Please record a shorter question.")
    model = os.getenv("GEMINI_AUDIO_MODEL", "gemini-2.5-flash")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={key}"
    )
    language_instruction = (
        "Transcribe the spoken audio exactly in Kannada script. Do not translate it."
        if lang == "kn" else
        "Transcribe the spoken audio exactly in English. Do not translate it."
    )
    payload = {
        "contents": [{"role": "user", "parts": [
            {"text": language_instruction + " Return only the transcription, without commentary."},
            {"inline_data": {"mime_type": mime_type, "data": audio_b64}}
        ]}],
        "generationConfig": {"temperature": 0, "maxOutputTokens": 300}
    }
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
        parts = result.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        transcript = " ".join(part.get("text", "") for part in parts if part.get("text")).strip()
        if not transcript:
            raise RuntimeError("No speech was detected. Please speak clearly and try again.")
        return transcript
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        print("Gemini audio transcription error:", error.code, details[:800])
        if error.code == 400:
            raise RuntimeError("The audio format was not accepted. Please record again.")
        if error.code == 403:
            raise RuntimeError("Gemini audio access was denied. Check your API key and model access.")
        if error.code == 404:
            raise RuntimeError("The configured Gemini audio model was not found. Use gemini-2.5-flash.")
        if error.code == 429:
            raise RuntimeError("Gemini request limit reached. Please try again later.")
        raise RuntimeError("Voice transcription service failed. Check the backend terminal.")


def ask(question, lang="en", context="", history=None):
    question = str(question).strip()

    if not question:
        return {"answer": "Please enter a question.", "source": "validation"}

    if RISKY.search(question):
        return {"answer": SAFE_REPLY, "source": "safety-rule"}

    try:
        answer = gemini_request(
            question=question,
            history=history,
            context=context,
            lang=lang
        )

        return {
            "answer": answer,
            "source": "gemini",
            "confidence": "AI-generated; verify important advice locally"
        }

    except Exception as error:
        return {
            "answer": str(error),
            "source": "error"
        }


def polish(text, lang="en"):
    # Preserve original numerical calculations and data.
    # Do not use the chatbot to rewrite calculation results.
    return text
