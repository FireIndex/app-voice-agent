"""Level 5: speech-to-text and text-to-speech for the voice agent (agent/voice.py).

The settings are the ones our tests picked (evals/check_stt.py, evals/check_tts.py):
- Deepgram Nova-3 in "multi" mode with key terms: all 7 test clips right.
- Speechify simba-3.5 (Hindi voice ishita), and Gemini TTS (voice hi-in-csagent-10) as the
  backup. TTS_PROVIDERS in .env sets the order. The text must be Devanagari with English car
  words, which the system prompt in agent/graph.py asks for.
- Krisp voice isolation at level 100 cleans the user's mic before the VAD and Deepgram hear it.
"""

import os

from dotenv import load_dotenv
from livekit.agents import tts
from livekit.plugins import deepgram, google, krisp, speechify

load_dotenv()  # puts the keys and model names from .env into os.environ

# Words our users say. Deepgram then spells them our way ("CNG", not "सीएनजी").
# Do not put the test clips' own sentences here: then evals/check_stt.py would prove nothing.
KEY_TERMS = [
    "CNG", "petrol", "diesel", "electric", "hatchback", "sedan", "SUV", "automatic", "manual",
    "lakh", "hazaar", "km", "owner", "Maruti", "Hyundai", "Tata", "Alto 800", "Wagon R", "Swift",
    "Delhi", "Noida", "Gurugram", "Ghaziabad",
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    "challan", "licence",
]  # fmt: skip


def make_stt() -> deepgram.STT:
    """Deepgram streaming speech-to-text. Reads DEEPGRAM_API_KEY."""
    return deepgram.STT(
        model=os.environ["DEEPGRAM_STT_MODEL"],
        language="multi",  # Hindi and English in the same sentence
        # "multi" alone once wrote Indonesian ("tiga tiga") and Telugu script; lean to our two
        language_hint=["hi", "en"],
        smart_format=True,  # punctuation, and numbers as digits ("4 lakh", not "four lakh")
        keyterm=KEY_TERMS,
    )


def make_noise_filter() -> krisp.KrispVivaFilterFrameProcessor:
    """Krisp voice isolation: keeps the voice near the mic, removes a TV, people nearby and noise.

    Silero hears speech at any loudness: in our test a far TV 21 dB quieter than the user still
    counted as speech, and with it the user's turn never ended. The filter fixed that.
    It runs on this computer but counts minutes in LiveKit Cloud (100 free a month on the free
    plan). Without LiveKit Cloud (console mode) or when it fails, the sound goes through as is.
    """
    # 100, not the default 75: at 75 the far TV was still heard as speech; the user's voice
    # came through the same at both levels
    return krisp.voice_isolation(noise_suppression_level=100)


def make_speechify() -> speechify.TTS:
    """Speechify. Reads SPEECHIFY_API_KEY."""
    return speechify.TTS(
        voice_id=os.environ["SPEECHIFY_VOICE"],
        model=os.environ["SPEECHIFY_MODEL"],
        text_normalization=True,  # reads numbers such as "2.2" as words
    )


def make_gemini() -> google.beta.GeminiTTS:
    """Gemini TTS, paid with Google AI credits. Reads GOOGLE_API_KEY."""
    # The TTS models exist only in API version v1beta, but google-genai now asks v1 and the
    # plugin has no option for it. The SDK reads this variable when the plugin makes its client.
    os.environ["GOOGLE_GENAI_API_VERSION"] = "v1beta"
    return google.beta.GeminiTTS(
        model=os.environ["GEMINI_TTS_MODEL"],
        voice_name=os.environ["GEMINI_TTS_VOICE"],
    )


# The name to use in TTS_PROVIDERS -> the function that makes that voice
PROVIDERS = {"speechify": make_speechify, "gemini": make_gemini}


def make_tts() -> tts.FallbackAdapter:
    """The voices in TTS_PROVIDERS order. If one fails, LiveKit lets the next one speak."""
    names = [name.strip() for name in os.environ["TTS_PROVIDERS"].split(",") if name.strip()]
    unknown = [name for name in names if name not in PROVIDERS]
    if unknown or not names:
        raise ValueError(f"TTS_PROVIDERS has {unknown or 'no names'}. Use: {', '.join(PROVIDERS)}")
    return tts.FallbackAdapter([PROVIDERS[name]() for name in names])
