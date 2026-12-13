"""Levels 3-4: the agent's tools. Most of them call our API (api/main.py) over HTTP.
check_challans is the first tool of the challan check, the second service of the app.

The LLM sees each tool's name, docstring and argument schema, and decides when to call it.
An error from the API (for example 422: a wrong limit) goes back to the LLM as the tool
result, so it can fix its call or tell the user. A call that fails (no answer, or a server
error) is tried once more (call_api).

Level 4: some tools also change the screen (agent/screen.py). They send the change through
send_to_screen, a function that whoever runs the graph puts in the config. request_visit takes
the session ID from the config too, and update_ui the screen. The LLM never sees the config:
LangChain fills in every argument typed RunnableConfig by itself.
"""

import os
import time
from datetime import date

import httpx
from dotenv import load_dotenv
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from agent.screen import Page, UiAction
from api.names import FeatureName
from api.search_filters import SearchFilters

load_dotenv()  # puts API_URL into os.environ, if .env has it

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
http = httpx.Client(base_url=API_URL, timeout=10)  # one client: it reuses the connection
RETRY_WAIT = 0.5  # seconds before the second try


def call_api(method: str, path: str, **kwargs) -> httpx.Response:
    """One call to our API, tried once more if it fails: no connection, a timeout or a server
    error (5xx). Every call is safe to repeat: they only read, and request_visit saves the same
    visit only once. A second failure goes to the LLM as the tool's error (graph.py)."""
    try:
        response = http.request(method, path, **kwargs)
        if response.status_code < 500:
            return response
    except httpx.TransportError:
        pass  # tried once more below
    time.sleep(RETRY_WAIT)
    return http.request(method, path, **kwargs)


def result_text(response: httpx.Response) -> str:
    """The API's answer for the LLM: its JSON as text, or the error and its status code."""
    if response.status_code != 200:
        return f"Error {response.status_code}: {response.text}"
    return response.text


def api_is_up() -> bool:
    try:
        http.get("/docs")
        return True
    except httpx.ConnectError:
        return False


def send_to_screen(config: RunnableConfig, change: dict) -> None:
    """Sends one screen change to whoever runs the graph: the web server or the terminal chat."""
    config["configurable"]["send_to_screen"](change)


# The schema is SearchFilters, the same model the API checks the limits with
@tool(args_schema=SearchFilters)
def search_listings(config: RunnableConfig, **limits) -> str:
    """Find cars for sale that meet every limit the user gave: 24 a page, cheapest first unless
    sort_by says otherwise, plus total_found and total_pages. Send only the limits the user
    said, and leave the others out. The results appear on the screen by themselves."""
    given = {name: value for name, value in limits.items() if value is not None}
    response = call_api("GET", "/listings", params=given)
    if response.status_code == 200:  # the screen shows what the user hears, even no results
        found = response.json()
        change = {
            "action": "show_results",
            "listing_ids": [card["listing_id"] for card in found["listings"]],
            "search": given,  # so the browser can change the order or the page by hand
            "total_found": found["total_found"],
        }
        send_to_screen(config, change)
    return result_text(response)


@tool
def get_listing(listing_id: int) -> str:
    """One listing with its car's specs (year, km, mileage, seats, power, ...) and feature list.
    Use it for spec questions. An empty (null) spec means "not in our data"."""
    return result_text(call_api("GET", f"/listings/{listing_id}"))


@tool
def compare_listings(listing_ids: list[int], config: RunnableConfig) -> str:
    """Put 2 or 3 listings side by side. Then say the main differences, and follow its notes.
    The compare page opens by itself."""
    response = call_api("GET", "/compare", params={"listing_ids": listing_ids})
    if response.status_code == 200:
        send_to_screen(config, {"action": "compare", "listing_ids": listing_ids})
    return result_text(response)


# FeatureName allows only the 165 names in our data, so the LLM cannot make one up
@tool
def check_feature(listing_id: int, feature_names: list[FeatureName]) -> str:
    """Does a listing have a feature ("AC hai?", "sunroof hai?")? Pick the names that mean the
    same thing as the user's words, even in Hindi or with spelling mistakes: "chamde ki seat"
    is "Leather Seats". A similar name is not enough. If no name fits, send an empty list.
    The answer is "yes" or "not in our data", never "no"."""
    params = {"feature_names": feature_names}
    return result_text(call_api("GET", f"/listings/{listing_id}/features", params=params))


@tool
def update_ui(
    action: UiAction,
    config: RunnableConfig,
    listing_ids: list[int] | None = None,
    page: Page | None = None,
) -> str:
    """Change the screen: open one listing's page, add listings to the shortlist or remove
    them, go to a page (home, results, listing, compare, shortlist or challans), or go back to
    the page before.
    Search results, the compare page and challans appear by themselves, so they need no
    update_ui.
    Returns "OK" or an error."""
    ids = listing_ids or []
    if action == "open_listing" and len(ids) != 1:
        return "Error: open_listing needs exactly one listing ID."
    if action in ("add_to_shortlist", "remove_from_shortlist") and not ids:
        return f"Error: {action} needs at least one listing ID."
    if action == "go_to_page" and page is None:
        return "Error: go_to_page needs a page."
    # The tool must say so, or the LLM tells the user it went back when nothing changed
    if action == "go_back" and not config["configurable"]["screen"].history:
        return "Error: there is no page to go back to."
    for listing_id in ids:  # never show a listing that does not exist
        if call_api("GET", f"/listings/{listing_id}").status_code == 404:
            return f"Error: there is no listing {listing_id}."
    send_to_screen(config, {"action": action, "listing_ids": ids, "page": page})
    return "OK"


@tool
def request_visit(listing_id: int, visit_date: date, config: RunnableConfig) -> str:
    """Save a demo visit request. Call it only after you read back the listing ID, its city
    and the exact date, and the user said yes. Returns the request ID. The same listing and
    date again return the same request ID, never a second request."""
    details = {
        "session_id": config["configurable"]["session_id"],  # from the caller, not the LLM
        "listing_id": listing_id,
        "visit_date": visit_date.isoformat(),
    }
    return result_text(call_api("POST", "/visits", json=details))


@tool
def check_challans(number: str, config: RunnableConfig) -> str:
    """Traffic challans (demo data) for one number: a vehicle number, a driving licence number
    or a challan number. Send it in capital English letters and digits, for example UP14X8705.
    Returns which kind of number it was, the challans (newest first) and the fines still to
    pay. The challans appear on the screen by themselves."""
    response = call_api("POST", "/challans", json={"number": number})  # POST: in no log
    if response.status_code == 200:
        send_to_screen(config, {"action": "show_challans", "number": response.json()["number"]})
    return result_text(response)


TOOLS = [
    search_listings,
    get_listing,
    compare_listings,
    check_feature,
    update_ui,
    request_visit,
    check_challans,
]
