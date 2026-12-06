"""Speak test sentences with text-to-speech and save them as audio files to listen to.

Run from the repo root:   uv run python evals/check_tts.py

TTS_PROVIDERS in .env is the order to try: if one provider fails, the next one speaks.
One name tests it alone (TTS_PROVIDERS=gemini); any order works (gemini,speechify).
The files go to evals/tts_samples/ (not committed). Listen for car names, amounts and listing IDs.
"""

import io
import os
import time
import wave
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from speechify import Speechify

OUT_DIR = Path(__file__).parent / "tts_samples"

# Devanagari with English car words: in our test, no voice could read Roman Hinglish well
SENTENCES = {
    "feature": "हाँ जी, इस Wagon R में AC है, और आगे के power windows भी हैं।",
    "search": "दिल्ली में 4 लाख तक की 5 CNG hatchback मिली हैं। सबसे सस्ती listing 777 है: "
    "Maruti Alto 800, 2014 model, 2.2 लाख की।",
    # Never "booked" or "confirmed": the app only saves a demo request (core check 9)
    "visit": "ठीक है, Saturday, 16 January को listing 777 देखने की demo request save हो गई है।",
}


def speak_speechify(text: str) -> tuple[bytes, float]:
    """Speechify: returns MP3 audio and the seconds until the first audio arrived."""
    client = Speechify(token=os.environ["SPEECHIFY_API_KEY"])
    start = time.perf_counter()
    first_audio = None
    audio = bytearray()
    for chunk in client.audio.stream(  # streaming: the audio comes in pieces
        input=text,
        voice_id=os.environ["SPEECHIFY_VOICE"],
        model=os.environ["SPEECHIFY_MODEL"],
        options={"text_normalization": True},  # reads numbers such as "2.2" as words
    ):
        first_audio = first_audio or time.perf_counter() - start
        audio.extend(chunk)
    return bytes(audio), first_audio


def speak_gemini(text: str) -> tuple[bytes, float]:
    """Gemini: returns WAV audio and the seconds until the first audio arrived."""
    # The TTS models exist only in API version v1beta. Reads GOOGLE_API_KEY.
    client = genai.Client(http_options=types.HttpOptions(api_version="v1beta"))
    start = time.perf_counter()
    first_audio = None
    pcm = bytearray()
    for chunk in client.models.generate_content_stream(
        model=os.environ["GEMINI_TTS_MODEL"],
        contents=f"## Transcript:\n{text}",  # the model speaks the text after this heading
        config=types.GenerateContentConfig(
            temperature=float(os.environ["GEMINI_TTS_TEMPERATURE"]),  # higher = more varied voice
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=os.environ["GEMINI_TTS_VOICE"]
                    )
                )
            ),
        ),
    ):
        if chunk.parts and chunk.parts[0].inline_data:
            first_audio = first_audio or time.perf_counter() - start
            pcm.extend(chunk.parts[0].inline_data.data)

    # Gemini sends raw 16-bit audio, 24,000 samples a second, one channel: wrap it as WAV
    wav = io.BytesIO()
    with wave.open(wav, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)  # 2 bytes = 16 bits
        file.setframerate(24000)
        file.writeframes(pcm)
    return wav.getvalue() if pcm else b"", first_audio


# The name to use in TTS_PROVIDERS -> the function that speaks, and its file type
PROVIDERS = {
    "speechify": (speak_speechify, ".mp3"),
    "gemini": (speak_gemini, ".wav"),
}


def provider_order() -> list[str]:
    """The names in TTS_PROVIDERS, checked: 'speechify,gemini' -> ['speechify', 'gemini']."""
    names = [name.strip() for name in os.environ["TTS_PROVIDERS"].split(",") if name.strip()]
    unknown = [name for name in names if name not in PROVIDERS]
    if unknown or not names:
        raise ValueError(f"TTS_PROVIDERS has {unknown or 'no names'}. Use: {', '.join(PROVIDERS)}")
    return names


def speak(text: str) -> tuple[str, bytes, float]:
    """Try the providers in order. Returns the one that spoke, its audio and first-audio time."""
    for name in provider_order():
        speak_with, _ = PROVIDERS[name]
        try:
            audio, first_audio = speak_with(text)
            if not audio:
                raise RuntimeError("no audio came back")
            return name, audio, first_audio
        except Exception as error:  # noqa: BLE001 - any error: let the next provider speak
            # SDK errors can be long; the HTTP status and the message are enough
            status = getattr(error, "status_code", None)
            reason = f"HTTP {status} {getattr(error, 'body', '')}" if status else str(error)
            first_line = reason.strip().split("\n")[0]
            print(f"  {name} failed ({first_line[:120]})")
    raise RuntimeError("Every provider in TTS_PROVIDERS failed")


def main() -> None:
    load_dotenv()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Order: {' -> '.join(provider_order())}")

    for key, text in SENTENCES.items():
        name, audio, first_audio = speak(text)
        path = OUT_DIR / f"{name}_{key}{PROVIDERS[name][1]}"
        path.write_bytes(audio)
        print(f"{path.name}: spoken by {name}, first audio after {first_audio:.1f}s")


if __name__ == "__main__":
    main()
