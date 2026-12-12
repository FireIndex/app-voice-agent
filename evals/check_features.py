"""Level 2: does the LLM pick the right feature name? Runs every line of feature_words.txt.

Run from the repo root:   uv run python -m evals.check_features 10   (only the first 10 cases)
                          uv run python -m evals.check_features      (all cases)

Each line is "what the user says = Feature Name". Nothing after "=" is a trap: the LLM must
pick no name. A case passes only if the LLM picks exactly the wanted names. Read each MISS
yourself: some are fine, for example ESC and VSC are the same feature in our data.
Every case is one LLM call. All 194 cases on gpt-6-luna took about 5 minutes and $0.04.
"""

import sys
from pathlib import Path

from api.check_feature import FEATURE_NAMES, pick_features

WORDS_FILE = Path(__file__).parent / "feature_words.txt"


def read_cases() -> list[tuple[str, str]]:
    """Each test line as (what the user says, the wanted Feature Name, "" for a trap)."""
    lines = [line.strip() for line in WORDS_FILE.read_text(encoding="utf-8").splitlines()]
    cases = [line.partition("=") for line in lines if line and not line.startswith("#")]
    return [(words.strip(), name.strip()) for words, _, name in cases]


def main() -> None:
    cases = read_cases()
    if len(sys.argv) > 1:  # each case costs one LLM call, so you can run just the first few
        cases = cases[: int(sys.argv[1])]
    misses = 0
    for words, name in cases:
        wanted = [name] if name else []  # nothing after "=": pick nothing
        # A typo on the right side would fail every run, so say so
        if name and name not in FEATURE_NAMES:
            misses += 1
            print(f"BAD LINE  {words!r}: {name!r} is not in data/feature_names.txt")
            continue
        picked = pick_features(words)
        if picked == wanted:
            print(f"ok    {words!r} -> {picked}")
        else:
            misses += 1
            print(f"MISS  {words!r} -> {picked}, wanted {wanted}")
    print(f"\n{len(cases) - misses} of {len(cases)} right, {misses} misses.")


if __name__ == "__main__":
    main()
