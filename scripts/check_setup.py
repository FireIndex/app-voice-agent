"""Setup check: are the keys, the models and the database reachable?

Run from the repo root:
    uv run python scripts/check_setup.py

It never prints your keys. Each line says PASS, FAIL (with a hint), SKIP or TODO.
Exit code is 1 if anything FAILs, so you can reuse it before each deploy.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()  # reads .env from the current folder

NEEDED_KEYS = [
    "OPENAI_API_KEY",
    "DEEPGRAM_API_KEY",
    "SPEECHIFY_API_KEY",
    "GOOGLE_API_KEY",
    "DATABASE_URL",
]
LATER_KEYS = [
    "LIVEKIT_URL",
    "LIVEKIT_API_KEY",
    "LIVEKIT_API_SECRET",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
    "LANGFUSE_BASE_URL",
]

failures = 0


def report(name: str, status: str, detail: str = "") -> None:
    global failures
    if status == "FAIL":
        failures += 1
    print(f"[{status:4}] {name}" + (f"  ->  {detail}" if detail else ""))


def first_line(error: Exception) -> str:
    """SDK errors can be long; the first line is usually enough."""
    return str(error).strip().splitlines()[0][:160]


def check_python() -> None:
    version = sys.version.split()[0]
    report("Python 3.12+", "PASS" if sys.version_info >= (3, 12) else "FAIL", version)


def check_keys() -> None:
    for key in NEEDED_KEYS:
        if os.getenv(key):
            report(f".env {key}", "PASS")
        else:
            report(f".env {key}", "FAIL", "missing: copy .env.example to .env and fill it in")
    missing = [key for key in LATER_KEYS if not os.getenv(key)]
    report("keys for weeks 4-5", "TODO" if missing else "PASS", ", ".join(missing))


def check_openai() -> None:
    model = os.getenv("OPENAI_MODEL", "gpt-6-luna")
    if not os.getenv("OPENAI_API_KEY"):
        return report(f"OpenAI ({model})", "SKIP", "no OPENAI_API_KEY")
    from openai import OpenAI

    try:
        OpenAI().models.retrieve(model)  # looking the model up costs nothing
        report(f"OpenAI ({model})", "PASS", "key works, model available")
    except Exception as error:  # noqa: BLE001 - any error means this check failed
        report(f"OpenAI ({model})", "FAIL", first_line(error))


def check_deepgram() -> None:
    model = os.getenv("DEEPGRAM_STT_MODEL", "nova-3")
    key = os.getenv("DEEPGRAM_API_KEY")
    if not key:
        return report(f"Deepgram STT ({model})", "SKIP", "no DEEPGRAM_API_KEY")
    import httpx

    try:
        # Listing your projects costs nothing, and it fails if the key is wrong
        response = httpx.get(
            "https://api.deepgram.com/v1/projects",
            headers={"Authorization": f"Token {key}"},
            timeout=10,
        )
        response.raise_for_status()
        report(f"Deepgram STT ({model})", "PASS", "key works")
    except Exception as error:  # noqa: BLE001 - any error means this check failed
        report(f"Deepgram STT ({model})", "FAIL", first_line(error))


def check_speechify() -> None:
    model = os.getenv("SPEECHIFY_MODEL", "simba-3.5")
    voice = os.getenv("SPEECHIFY_VOICE", "ishita")
    key = os.getenv("SPEECHIFY_API_KEY")
    name = f"Speechify TTS ({model}, {voice})"
    if not key:
        return report(name, "SKIP", "no SPEECHIFY_API_KEY")
    from speechify import Speechify

    try:
        # Listing the voices costs nothing, and it fails if the key is wrong
        voices = {v.id: v for v in Speechify(token=key).voices.list()}
        if voice not in voices:
            return report(name, "FAIL", "key works, but this voice is not in your list")
        if model not in [m.name for m in voices[voice].models or []]:
            return report(name, "FAIL", "key works, but this voice does not have this model")
        report(name, "PASS", f"key works, voice available ({voices[voice].locale})")
    except Exception as error:  # noqa: BLE001 - any error means this check failed
        report(name, "FAIL", first_line(error))


def check_gemini_tts() -> None:
    model = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts")
    if not os.getenv("GOOGLE_API_KEY"):
        return report(f"Gemini TTS ({model})", "SKIP", "no GOOGLE_API_KEY")
    from google import genai

    try:
        # The TTS models exist only in API version v1beta. Looking the model up costs no quota.
        client = genai.Client(http_options={"api_version": "v1beta"})
        client.models.get(model=model)
        report(f"Gemini TTS ({model})", "PASS", "key works, model available")
    except Exception as error:  # noqa: BLE001 - any error means this check failed
        report(f"Gemini TTS ({model})", "FAIL", first_line(error))


def check_database() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        return report("Postgres + pgvector", "SKIP", "no DATABASE_URL")
    from sqlalchemy import create_engine, text

    try:
        engine = create_engine(url, connect_args={"connect_timeout": 5})
        with engine.begin() as conn:
            version = conn.execute(text("select version()")).scalar_one()
            conn.execute(text("create extension if not exists vector"))
            pgvector = conn.execute(
                text("select extversion from pg_extension where extname = 'vector'")
            ).scalar_one()
        report("Postgres + pgvector", "PASS", f"{version.split(' on ')[0]}, pgvector {pgvector}")
    except Exception as error:  # noqa: BLE001 - any error means this check failed
        hint = " (is it running? docker compose up -d)" if "localhost" in url else ""
        report("Postgres + pgvector", "FAIL", first_line(error) + hint)


if __name__ == "__main__":
    check_python()
    check_keys()
    check_openai()
    check_deepgram()
    check_speechify()
    check_gemini_tts()
    check_database()
    print("\nAll checks passed." if failures == 0 else f"\n{failures} check(s) failed.")
    sys.exit(1 if failures else 0)
