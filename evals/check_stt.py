"""Week 1: send the voice test clips to Groq speech-to-text and print what it heard.

Run from the repo root:   uv run python evals/check_stt.py

Put the clips in one folder per speaker, for example evals/voice_clips/male-adult/clip01.m4a
(see evals/voice_clips/README.md). Each clip is sent twice: once as it is, and once with
WORD_HINT, a list of words that tells Whisper how to spell car words, cities and days.
"""

import os
import time
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

CLIPS_DIR = Path(__file__).parent / "voice_clips"
AUDIO_TYPES = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}

# "en" gave made-up English and even Gujarati script on our clips, so we use "hi"
LANGUAGE = "hi"

# Words our users say. Whisper copies their spelling ("CNG", not "सीएनजी").
# Do not put the clips' own sentences here: then the test would prove nothing.
WORD_HINT = (
    "Used car search. CNG, petrol, diesel, electric, hatchback, sedan, SUV, automatic, manual, "
    "lakh, hazaar, km, owner, Maruti, Hyundai, Tata, Alto 800, Wagon R, Swift, "
    "Delhi, Noida, Gurugram, Ghaziabad, "
    "Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday."
)

# What each clip should say: the recording script in evals/voice_clips/README.md
EXPECTED = {
    "clip01": "Delhi mein 4 lakh tak ki CNG hatchback chahiye, 70 hazaar km se kam chali ho.",
    "clip02": "4 lakh tak ki CNG hatchback chahiye... चार नहीं, पाँच लाख.",
    "clip03": "Pehli wali kitne saal purani hai, aur kitne owner rahe?",
    "clip04": "Alto 800 aur Wagon R compare karo, Noida aur Gurugram mein bhi dikhao.",
    "clip05": "Theek hai, Saturday ko dekhne jaana hai.",
}


def transcribe(client: Groq, clip: Path, hint: str) -> tuple[str, float]:
    """Return Groq's text for one clip and how many seconds the call took."""
    start = time.perf_counter()
    result = client.audio.transcriptions.create(
        file=clip,
        model=os.environ["GROQ_STT_MODEL"],
        language=LANGUAGE,
        prompt=hint,
        temperature=0,  # same audio, same text: so two runs can be compared
    )
    return result.text.strip(), time.perf_counter() - start


def main() -> None:
    load_dotenv()
    client = Groq()  # reads GROQ_API_KEY from the environment

    # Sort by clip name, so all speakers of clip01 come first, then clip02, ...
    clips = [path for path in CLIPS_DIR.rglob("*") if path.suffix.lower() in AUDIO_TYPES]
    clips.sort(key=lambda path: (path.stem, path.parent.name))
    if not clips:
        print(f"No clips found in {CLIPS_DIR}")
        return

    for clip in clips:
        print(f"\n{clip.parent.name}/{clip.name}")
        print(f"  said:      {EXPECTED.get(clip.stem, '(not in the script)')}")
        for label, hint in [("no hint", ""), ("with hint", WORD_HINT)]:
            heard, seconds = transcribe(client, clip, hint)
            print(f"  {label:9} ({seconds:.1f}s): {heard}")


if __name__ == "__main__":
    main()
