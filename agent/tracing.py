"""Level 6: tracing (FR-22). Every typed and spoken turn goes to Langfuse: each LLM call and
tool call, how long it took, the tokens and the cost. See them at LANGFUSE_BASE_URL, under
Tracing (one trace per turn) and Sessions (one session per chat).

Numbers that point to a person or a vehicle never leave this computer: mask() replaces them
before Langfuse sends anything. Without the Langfuse keys in .env, nothing is traced.
"""

import os
import re

from dotenv import load_dotenv
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler

load_dotenv()  # puts the LANGFUSE_* keys into os.environ

# What to hide, and the pattern that finds it. Order matters: the long numbers go first.
PRIVATE = [
    # A licence or challan number: a state code and 13 digits, such as UP1420190000001
    ("[LICENCE OR CHALLAN NO.]", r"\b[A-Z]{2}[\s-]?\d{2}[\s-]?\d{4}[\s-]?\d{7}\b"),
    # A vehicle number, such as UP14X8705 or "dl 01 ab 1234"
    ("[VEHICLE NO.]", r"\b[A-Z]{2}[\s-]?\d{1,2}[\s-]?[A-Z]{0,3}[\s-]?\d{4}\b"),
    # A Bharat-series vehicle number, such as 22BH1234AA
    ("[VEHICLE NO.]", r"\b\d{2}[\s-]?BH[\s-]?\d{4}[\s-]?[A-Z]{1,2}\b"),
    # A vehicle number in Hindi, as speech-to-text writes it: "यूपी 14 एक्स 8705"
    ("[VEHICLE NO.]", r"[\u0900-\u097f]+\s?\d{1,2}\s?[\u0900-\u097f]*\s?(?<!\d)\d{4}(?!\d)"),
    ("[AADHAAR NO.]", r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"),
    ("[PHONE NO.]", r"(?:\+91[\s-]?)?(?<!\d)[6-9]\d{4}[\s-]?\d{5}(?!\d)"),
    ("[EMAIL]", r"[\w.+-]+@[\w-]+\.[\w.-]+"),
]
PATTERNS = [(label, re.compile(pattern, re.IGNORECASE)) for label, pattern in PRIVATE]


def mask_text(text: str) -> str:
    """Hides private numbers: "UP14X8705 ke challan" -> "[VEHICLE NO.] ke challan".
    Listing IDs, prices, km, years and dates stay. It hides a little too much (such as
    "in 5 km 2014") rather than too little."""
    for label, pattern in PATTERNS:
        text = pattern.sub(label, text)
    return text


def mask(*, data, **kwargs):
    """Langfuse calls this for every input, output and metadata before sending it."""
    if isinstance(data, str):
        return mask_text(data)
    if isinstance(data, dict):
        return {key: mask(data=value) for key, value in data.items()}
    if isinstance(data, (list, tuple)):
        return [mask(data=value) for value in data]
    if data is None or isinstance(data, (bool, int, float)):
        return data
    return mask_text(str(data))  # anything else is sent as masked text, never as it is


def tracing_is_on() -> bool:
    """On when .env has the keys. Tests set LANGFUSE_TRACING_ENABLED=false (evals/conftest.py)."""
    has_keys = os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY")
    return bool(has_keys) and os.environ.get("LANGFUSE_TRACING_ENABLED", "true") != "false"


if tracing_is_on():
    Langfuse(mask=mask)  # the one client; each CallbackHandler below uses it


def trace_config(session_id: str, source: str) -> dict:
    """The part of the graph's config that sends one turn to Langfuse. source: "typed" or
    "voice". The turns of one chat share its session ID, so Langfuse shows them together."""
    if not tracing_is_on():
        return {}
    return {
        "callbacks": [CallbackHandler()],
        "metadata": {
            "langfuse_session_id": session_id,
            "langfuse_trace_name": f"{source} turn",
            "langfuse_tags": [source],
        },
    }
