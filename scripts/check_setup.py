"""Week 1 setup check: are the keys, the models and the database reachable?

Run from the repo root:
    uv run python scripts/check_setup.py

It never prints your keys. Each line says PASS, FAIL (with a hint), SKIP or TODO.
Exit code is 1 if anything FAILs, so you can reuse it before each deploy.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()  # reads .env from the current folder

WEEK1_KEYS = ["GOOGLE_API_KEY", "GROQ_API_KEY", "DATABASE_URL"]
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
    for key in WEEK1_KEYS:
        if os.getenv(key):
            report(f".env {key}", "PASS")
        else:
            report(f".env {key}", "FAIL", "missing: copy .env.example to .env and fill it in")
    missing = [key for key in LATER_KEYS if not os.getenv(key)]
    report("keys for weeks 4-5", "TODO" if missing else "PASS", ", ".join(missing))


def check_gemini() -> None:
    model = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    if not os.getenv("GOOGLE_API_KEY"):
        return report(f"Gemini ({model})", "SKIP", "no GOOGLE_API_KEY")
    from google import genai

    try:
        client = genai.Client()  # reads GOOGLE_API_KEY from the environment
        reply = client.models.generate_content(model=model, contents="Reply with just: OK")
        report(f"Gemini ({model})", "PASS", f"replied {(reply.text or '').strip()[:20]!r}")
    except Exception as error:  # noqa: BLE001 - any error means this check failed
        report(f"Gemini ({model})", "FAIL", first_line(error))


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


def check_groq() -> None:
    model = os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo")
    if not os.getenv("GROQ_API_KEY"):
        return report(f"Groq STT ({model})", "SKIP", "no GROQ_API_KEY")
    from groq import Groq

    try:
        client = Groq()  # reads GROQ_API_KEY from the environment
        available = {m.id for m in client.models.list().data}
        if model in available:
            report(f"Groq STT ({model})", "PASS", "key works, model available")
        else:
            report(f"Groq STT ({model})", "FAIL", "key works, but this model is not in your list")
    except Exception as error:  # noqa: BLE001 - any error means this check failed
        report(f"Groq STT ({model})", "FAIL", first_line(error))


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
    check_gemini()
    check_gemini_tts()
    check_groq()
    check_database()
    print("\nAll week-1 checks passed." if failures == 0 else f"\n{failures} check(s) failed.")
    sys.exit(1 if failures else 0)
