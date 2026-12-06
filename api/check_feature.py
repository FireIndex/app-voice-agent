"""Level 2: the check_feature tool. It answers "AC hai?" for one listing.

Run from the repo root:   uv run python -m api.check_feature 777 "chamde ki seat hai?"

Two steps, and each one is done by what it is good at:
1. pick_features: the LLM turns the user's words into names from our feature list
   ("chamde ki seat" -> "Leather Seats"). Understanding language is the LLM's strength.
2. check_feature: the database answers. "yes" only if the name is in the car's feature list,
   otherwise "not in our data", never "no", because the list can be incomplete (plan: FR-15).

In Level 3 the agent's own LLM does step 1 when it calls the check_feature tool.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from openai import OpenAI
from sqlalchemy import Row, text

from api.db import engine

load_dotenv()  # puts OPENAI_API_KEY and OPENAI_MODEL into os.environ

FEATURE_NAMES_FILE = Path(__file__).parent.parent / "data" / "feature_names.txt"
# The 165 names in data/feature_names.txt (its first line is a # comment)
FEATURE_NAMES = [
    line
    for line in FEATURE_NAMES_FILE.read_text(encoding="utf-8").splitlines()
    if line and not line.startswith("#")
]
# A type that allows only these names: the API and the agent's tool schema use it
FeatureName = Literal[*FEATURE_NAMES]
NOT_IN_DATA = "not in our data"

# The names are in the prompt (to help the LLM choose) and in the schema (so it cannot make one up)
PICK_PROMPT = """Car features in our data:
{feature_list}

Which of these features does the user ask about? The user may write in English, Hindi or
Hinglish, with spelling mistakes.
- Pick a name only if it means the same thing. A similar name is not enough.
- Copy each name exactly as it is written in the list.
- If no name fits, return an empty list.

The user asked: "{question}"
"""

# The LLM must answer with JSON like {"features": ["Leather Seats"]}, using only our names.
# (Gemini refused an enum this long; OpenAI's strict mode accepts it.)
PICK_SCHEMA = {
    "type": "object",
    "properties": {
        "features": {"type": "array", "items": {"type": "string", "enum": FEATURE_NAMES}}
    },
    "required": ["features"],
    "additionalProperties": False,
}

client = OpenAI()  # reads OPENAI_API_KEY from the environment


def pick_features(question: str) -> list[str]:
    """Ask the LLM which features a question is about.

    'chamde ki seat hai?' -> ['Leather Seats'], 'mileage kitna hai?' -> []
    """
    prompt = PICK_PROMPT.format(feature_list="\n".join(FEATURE_NAMES), question=question)
    response = client.responses.create(
        model=os.environ["OPENAI_MODEL"],
        input=prompt,
        # Our test on 194 cases (6 Dec 2026): "medium" got 193 right, "low" 179, "none" 177
        reasoning={"effort": "medium"},
        # strict: the reply always matches PICK_SCHEMA
        text={
            "format": {
                "type": "json_schema",
                "name": "features",
                "strict": True,
                "schema": PICK_SCHEMA,
            }
        },
    )
    return json.loads(response.output_text)["features"]


def get_car(listing_id: int) -> Row | None:
    """The car name and feature list of one listing, or None if there is no such listing."""
    query = text(
        "SELECT name, all_features FROM listings JOIN variants USING (variant_id) "
        "WHERE listing_id = :listing_id"
    )
    with engine.connect() as conn:
        # The driver fills in :listing_id safely, so the input can never change the SQL
        return conn.execute(query, {"listing_id": listing_id}).one_or_none()


def check_feature(listing_id: int, features: list[str]) -> dict:
    """Is each feature in the car's feature list? The answers come from the database only."""
    car = get_car(listing_id)
    if car is None:
        return {"listing_id": listing_id, "error": "No listing with this ID."}
    unknown = [name for name in features if name not in FEATURE_NAMES]
    if unknown:  # a made-up name would always look "not listed"
        return {"listing_id": listing_id, "error": f"Not in our feature list: {unknown}"}

    answers = {}
    for feature in features:
        # "yes" only if it is listed. Never "no": the list can be incomplete.
        answers[feature] = "yes" if feature in car.all_features else NOT_IN_DATA

    result = {"listing_id": listing_id, "car": car.name, "answers": answers}
    if not features:
        result["note"] = f"No feature from our list matches the question: {NOT_IN_DATA}."
    elif not car.all_features:
        result["note"] = "Our data has no feature list for this car."
    return result


def main() -> None:
    if len(sys.argv) < 3:
        print('Usage: uv run python -m api.check_feature 777 "chamde ki seat hai?"')
        sys.exit(1)
    listing_id, question = int(sys.argv[1]), " ".join(sys.argv[2:])

    start = time.perf_counter()
    features = pick_features(question)
    print(f"The LLM picked {features} in {time.perf_counter() - start:.1f} s")

    result = check_feature(listing_id, features)
    print(json.dumps(result, indent=2))  # the same result the agent will read in Level 3


if __name__ == "__main__":
    main()
