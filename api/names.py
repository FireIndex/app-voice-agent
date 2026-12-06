"""The fixed name lists in data/, as types. data/build_tables.py writes the lists.

A type like CarmakerName allows only the names in our data. The API checks every value with it,
and the agent's tool schemas use it, so the LLM cannot make up a name.
"""

from pathlib import Path
from typing import Literal

DATA_DIR = Path(__file__).parent.parent / "data"


def read_names(file_name: str) -> list[str]:
    """One name per line. The first line is a # comment."""
    lines = (DATA_DIR / file_name).read_text(encoding="utf-8").splitlines()
    return [line for line in lines if line and not line.startswith("#")]


FEATURE_NAMES = read_names("feature_names.txt")  # 165 names, such as "Sun Roof"
CARMAKER_NAMES = read_names("carmaker_names.txt")  # 42 names, such as "Audi"
MODEL_NAMES = read_names("model_names.txt")  # 374 names, such as "Maruti Swift"

FeatureName = Literal[*FEATURE_NAMES]
CarmakerName = Literal[*CARMAKER_NAMES]
ModelName = Literal[*MODEL_NAMES]
