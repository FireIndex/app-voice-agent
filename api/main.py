"""The FastAPI app: the tools the agent calls, as web endpoints. It also serves the web app.

Run from the repo root:   uv run uvicorn api.main:app --reload
Then open http://127.0.0.1:8000/docs to try every endpoint in the browser,
or http://127.0.0.1:8000 for the web app (it also needs the agent server, see agent/server.py).
"""

from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.check_challans import ChallanQuery, ChallanResult, check_challans
from api.check_feature import check_feature
from api.compare_listings import Comparison, compare_listings
from api.get_listing import ListingDetail, get_listing
from api.names import FeatureName
from api.request_visit import SavedVisit, VisitRequest, request_visit
from api.search_filters import SearchFilters
from api.search_listings import SearchResult, search_listings

app = FastAPI(
    title="Kaunsi Gaadi? API",
    description="Demo project. Listings are 2023 samples and are not for sale.",
)

# The web app may also be opened from another local server, such as VS Code Live Server
# (port 5500), or from a phone on the same Wi-Fi, by this computer's home network address
# (192.168..., 10... or 172.16-31...). Let such a page read the data, from any port.
# POST with JSON too: the challan page sends its number that way (POST /challans).
# The same rule is in agent/server.py. Week 6 hosting sets the real address.
LOCAL_PAGES = (
    r"http://(127\.0\.0\.1|localhost"
    r"|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+):\d+"
)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=LOCAL_PAGES,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/listings")
def search(filters: Annotated[SearchFilters, Query()]) -> SearchResult:
    """search_listings: one page (24) of the listings that meet every limit, in the order asked."""
    return search_listings(filters)


@app.get("/listings/{listing_id}")
def listing(listing_id: int) -> ListingDetail:
    """get_listing: one listing with its car's specs and features."""
    result = get_listing(listing_id)
    if result is None:
        raise HTTPException(status_code=404, detail="No listing with this ID.")
    return result


@app.get("/compare")
def compare(listing_ids: Annotated[list[int], Query(min_length=2, max_length=3)]) -> Comparison:
    """compare_listings: 2 or 3 listings side by side, e.g. ?listing_ids=777&listing_ids=561"""
    try:
        return compare_listings(listing_ids)
    except ValueError as error:  # an ID that does not exist
        raise HTTPException(status_code=404, detail=str(error))


@app.get("/listings/{listing_id}/features")
def features(
    listing_id: int, feature_names: Annotated[list[FeatureName] | None, Query()] = None
) -> dict:
    """check_feature: "yes" or "not in our data" for each feature name, never "no"."""
    result = check_feature(listing_id, feature_names or [])  # no names: "not in our data"
    if "error" in result:  # FastAPI already checked the names, so only a wrong ID is left
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@app.post("/visits")
def visits(request: VisitRequest) -> SavedVisit:
    """request_visit: saves a demo visit request once. A retry gets the same request_id."""
    try:
        return request_visit(request)
    except LookupError as error:  # no such listing
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:  # a date in the past
        raise HTTPException(status_code=422, detail=str(error))


# POST, not GET: a number in the address would be written in the server's access log
@app.post("/challans")
def challans(query: ChallanQuery) -> ChallanResult:
    """check_challans: the challans for one vehicle, licence or challan number (demo data)."""
    try:
        return check_challans(query)
    except ValueError as error:  # too short, or no state code at the start
        raise HTTPException(status_code=422, detail=str(error))


# The web app (web/index.html, app.js, style.css) at http://127.0.0.1:8000/
# Added last, so every endpoint above is matched before it.
WEB_DIR = Path(__file__).parent.parent / "web"
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
