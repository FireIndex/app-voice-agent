"""Send the voice test clips to Deepgram speech-to-text and print what it heard.

Run from the repo root:   uv run python evals/check_stt.py

Put the clips in one folder per speaker, for example evals/voice_clips/male-adult/clip01.m4a
(see evals/voice_clips/README.md). Costs about $0.006 per minute of audio (Deepgram credit).
"""

import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

CLIPS_DIR = Path(__file__).parent / "voice_clips"
AUDIO_TYPES = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}

# Words our users say. Deepgram then spells them our way ("CNG", not "सीएनजी").
# Do not put the clips' own sentences here: then the test would prove nothing.
KEY_TERMS = [
    "CNG", "petrol", "diesel", "electric", "hatchback", "sedan", "SUV", "automatic", "manual",
    "lakh", "hazaar", "km", "owner", "Maruti", "Hyundai", "Tata", "Alto 800", "Wagon R", "Swift",
    "Delhi", "Noida", "Gurugram", "Ghaziabad",
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
]  # fmt: skip

# What each clip should say: the recording script in evals/voice_clips/README.md
EXPECTED = {
    "clip01": "Delhi mein 4 lakh tak ki CNG hatchback chahiye, 70 hazaar km se kam chali ho.",
    "clip02": "4 lakh tak ki CNG hatchback chahiye... चार नहीं, पाँच लाख.",
    "clip03": "Pehli wali kitne saal purani hai, aur kitne owner rahe?",
    "clip04": "Alto 800 aur Wagon R compare karo, Noida aur Gurugram mein bhi dikhao.",
    "clip05": "Theek hai, Saturday ko dekhne jaana hai.",
}


def transcribe(clip: Path) -> tuple[str, float]:
    """Return Deepgram's text for one clip and how many seconds the call took."""
    start = time.perf_counter()
    response = httpx.post(
        "https://api.deepgram.com/v1/listen",
        params={
            "model": os.environ["DEEPGRAM_STT_MODEL"],
            "language": "multi",  # Hindi and English in the same sentence
            "smart_format": "true",  # punctuation, and numbers as digits
            "keyterm": KEY_TERMS,
        },
        headers={
            "Authorization": f"Token {os.environ['DEEPGRAM_API_KEY']}",
            "Content-Type": "audio/*",  # Deepgram finds the audio format itself
        },
        content=clip.read_bytes(),
        timeout=60,
    )
    response.raise_for_status()
    text = response.json()["results"]["channels"][0]["alternatives"][0]["transcript"]
    return text, time.perf_counter() - start


def main() -> None:
    load_dotenv()

    # Sort by clip name, so all speakers of clip01 come first, then clip02, ...
    clips = [path for path in CLIPS_DIR.rglob("*") if path.suffix.lower() in AUDIO_TYPES]
    clips.sort(key=lambda path: (path.stem, path.parent.name))
    if not clips:
        print(f"No clips found in {CLIPS_DIR}")
        return

    for clip in clips:
        heard, seconds = transcribe(clip)
        print(f"\n{clip.parent.name}/{clip.name}")
        print(f"  said:  {EXPECTED.get(clip.stem, '(not in the script)')}")
        print(f"  heard: {heard}  ({seconds:.1f}s)")


if __name__ == "__main__":
    main()
