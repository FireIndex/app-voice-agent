"""Level 3: the search_listings tool. It finds cars for sale that meet every limit the user gave.

Rules from the plan:
- FR-7: every limit becomes a WHERE condition, so a car outside a limit never comes back.
  Cheapest first unless the user asks for another order, 24 listings a page.
- FR-8: no match is a normal answer (an empty list). The tool never loosens a limit; the agent
  says there is no match and offers options ("5 lakh tak, ya Noida mein?").
Only the demo subset (listings.in_demo) is searched.
"""

from math import ceil

from pydantic import BaseModel, Field
from sqlalchemy import text

from api.db import engine
from api.search_filters import PAGE_SIZE, SearchFilters

# The SQL order for each sort_by. listing_id breaks ties, so the order never changes.
SORT_ORDER = {
    "price": "listed_price, listing_id",  # cheapest first
    "price_high": "listed_price DESC, listing_id",  # most expensive first
    "km": "km_driven, listing_id",  # lowest km first
    "year": "make_year DESC, listing_id",  # newest first
}


# The SQL condition for each limit. The driver fills in each :value safely,
# so the user's words can never change the SQL.
CONDITIONS = {
    "city": "city = ANY(:city)",
    "max_price": "listed_price <= :max_price",
    # "= ANY(list)" means "is one of the list". One condition, so it needs no OR and no brackets
    "body_type": "body_type = ANY(:body_type)",
    "fuel": "fuel = ANY(:fuel)",
    "transmission": "transmission = :transmission",
    "min_year": "make_year >= :min_year",
    "max_km": "km_driven <= :max_km",
    "max_owners": "owner_count <= :max_owners",  # an unregistered car (0) also passes
    "carmaker": "carmaker = ANY(:carmaker)",
    "model": "model = ANY(:model)",
    "features": "all_features ?& :features",  # ?& means "has every one of these names"
}


class ListingCard(BaseModel):
    """One car in the results: what a result card on the screen shows."""

    listing_id: int
    name: str
    city: str
    make_year: int
    km_driven: int
    owner_count: int = Field(description="1 = first owner, 2 = second owner, 0 = unregistered")
    fuel: str
    transmission: str
    body_type: str
    listed_price: int = Field(description="In rupees")


class SearchResult(BaseModel):
    total_found: int = Field(description="How many listings match, on all pages together")
    page_number: int
    total_pages: int = Field(description="Pages of 24 listings. 0 if nothing matches.")
    listings: list[ListingCard] = Field(description="This page, in the order asked. Can be empty.")


def search_listings(filters: SearchFilters) -> SearchResult:
    """One page of the listings that meet every limit, in the order asked.

    New Delhi, CNG, Hatchback, up to 400000 and 70000 km -> 777, 561, 24, 848, 828.
    """
    # Only the limits the user gave. The order and the page are not WHERE conditions.
    limits = filters.model_dump(exclude_none=True, exclude={"sort_by", "page_number"})
    conditions = ["in_demo"] + [CONDITIONS[name] for name in limits]
    # Safe to join: the conditions and the order are our own fixed text, never the user's words
    where = " AND ".join(conditions)
    query = text(
        "SELECT listing_id, name, city, make_year, km_driven, owner_count, fuel, "
        "transmission, body_type, listed_price "
        "FROM listings JOIN variants USING (variant_id) "
        f"WHERE {where} "
        f"ORDER BY {SORT_ORDER[filters.sort_by]}"
    )
    with engine.connect() as conn:
        rows = conn.execute(query, limits).mappings().all()

    # The demo subset has only 500 listings, so we fetch every match and keep one page
    start = (filters.page_number - 1) * PAGE_SIZE
    cards = [ListingCard(**row) for row in rows[start : start + PAGE_SIZE]]
    return SearchResult(
        total_found=len(rows),
        page_number=filters.page_number,
        total_pages=ceil(len(rows) / PAGE_SIZE),
        listings=cards,
    )
