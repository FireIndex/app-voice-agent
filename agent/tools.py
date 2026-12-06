"""Level 3: the agent's tools. Each one calls our API (api/main.py) over HTTP.

The LLM sees each tool's name, docstring and argument schema, and decides when to call it.
An error from the API (for example 422: a wrong limit) goes back to the LLM as the tool
result, so it can fix its call or tell the user.
"""

import os

import httpx
from dotenv import load_dotenv
from langchain_core.tools import tool

from api.check_feature import FeatureName
from api.search_listings import SearchFilters

load_dotenv()  # puts API_URL into os.environ, if .env has it

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
http = httpx.Client(base_url=API_URL, timeout=10)  # one client: it reuses the connection


def call_api(path: str, params: dict | None = None) -> str:
    """GET one of our endpoints. Returns its JSON as text, or the error and its status code."""
    response = http.get(path, params=params)
    if response.status_code != 200:
        return f"Error {response.status_code}: {response.text}"
    return response.text


def api_is_up() -> bool:
    try:
        http.get("/docs")
        return True
    except httpx.ConnectError:
        return False


# The schema is SearchFilters, the same model the API checks the limits with
@tool(args_schema=SearchFilters)
def search_listings(**limits) -> str:
    """Find cars for sale that meet every limit the user gave: cheapest first, at most 5, plus
    total_found. Send only the limits the user said, and leave the others out."""
    given = {name: value for name, value in limits.items() if value is not None}
    return call_api("/listings", given)


@tool
def get_listing(listing_id: int) -> str:
    """One listing with its car's specs (year, km, mileage, seats, power, ...) and feature list.
    Use it for spec questions. An empty (null) spec means "not in our data"."""
    return call_api(f"/listings/{listing_id}")


@tool
def compare_listings(listing_ids: list[int]) -> str:
    """Put 2 or 3 listings side by side. Then say the main differences, and follow its notes."""
    return call_api("/compare", {"listing_ids": listing_ids})


# FeatureName allows only the 165 names in our data, so the LLM cannot make one up
@tool
def check_feature(listing_id: int, feature_names: list[FeatureName]) -> str:
    """Does a listing have a feature ("AC hai?", "sunroof hai?")? Pick the names that mean the
    same thing as the user's words, even in Hindi or with spelling mistakes: "chamde ki seat"
    is "Leather Seats". A similar name is not enough. If no name fits, send an empty list.
    The answer is "yes" or "not in our data", never "no"."""
    return call_api(f"/listings/{listing_id}/features", {"feature_names": feature_names})


TOOLS = [search_listings, get_listing, compare_listings, check_feature]
