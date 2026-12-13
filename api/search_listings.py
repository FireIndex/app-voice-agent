"""Level 3: the search_listings tool. It finds cars for sale that meet every limit the user gave.

Rules from the plan:
- FR-7: every limit becomes a WHERE condition, so a car outside a limit never comes back.
  Cheapest first unless the user asks for another order, 24 listings a page.
- FR-8: no match is a normal answer (an empty list). The tool never loosens a limit; the agent
  says there is no match and offers options ("5 lakh tak, ya Noida mein?").
Only the demo subset (listings.in_demo) is searched.
"""

from math import ceil
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from api.db import engine
from api.names import CarmakerName, FeatureName, ModelName

PAGE_SIZE = 24  # listings on one results page (FR-7); the screen shows the whole page

# The orders a search can have. Each one sorts every match, not only the cars on screen.
SortBy = Literal["price", "price_high", "km", "year"]
SORT_ORDER = {  # listing_id breaks ties, so the order never changes
    "price": "listed_price, listing_id",  # cheapest first
    "price_high": "listed_price DESC, listing_id",  # most expensive first
    "km": "km_driven, listing_id",  # lowest km first
    "year": "make_year DESC, listing_id",  # newest first
}

# The demo cities. A fixed list, because speech-to-text may write "Dilli" or "Gurugram"
City = Literal["New Delhi", "Noida", "Gurgaon", "Ghaziabad"]
# Every body type and fuel in our data, so a real request never fails
BodyType = Literal[
    "Hatchback",
    "Sedan",
    "SUV",
    "MUV",
    "Minivans",
    "Pickup Trucks",
    "Luxury Vehicles",
    "Coupe",
    "Convertibles",
    "Wagon",
    "Hybrids",
]
Fuel = Literal["Petrol", "Diesel", "CNG", "LPG", "Electric"]


class SearchFilters(BaseModel):
    """The limits the user gave, plus the order and the page. A limit that is left out (None)
    is not used.

    The agent's LLM fills these in from the chat, so the descriptions are written for it too.
    """

    # An unknown limit (a typo, or a filter we do not have yet) is an error, never ignored
    model_config = ConfigDict(extra="forbid")

    # A list, because the user may say "Delhi ya Noida". Never add a city they did not say (FR-8)
    city: list[City] = Field(
        min_length=1,
        description=(
            "One or more cities, only the ones the user asked for. "
            '"Delhi" means New Delhi, and "Gurugram" means Gurgaon.'
        ),
    )
    max_price: int | None = Field(
        default=None, gt=0, description="The budget in rupees. 4 lakh is 400000."
    )
    # A list, because the user may say "hatchback ya sedan" or "CNG ya petrol"
    body_type: list[BodyType] | None = Field(
        default=None,
        min_length=1,
        description='One or more body types. "Hatchback ya sedan" is ["Hatchback", "Sedan"].',
    )
    fuel: list[Fuel] | None = Field(
        default=None,
        min_length=1,
        description='One or more fuels. "CNG ya petrol" is ["CNG", "Petrol"].',
    )
    transmission: Literal["Manual", "Automatic"] | None = Field(
        default=None, description="The gearbox."
    )
    min_year: int | None = Field(
        default=None, description="The oldest make year allowed, for example 2015."
    )
    max_km: int | None = Field(
        default=None, gt=0, description="The most km driven allowed. 70,000 km is 70000."
    )
    max_owners: int | None = Field(
        default=None, ge=1, description="The most owners allowed. 1 means first owner only."
    )
    carmaker: list[CarmakerName] | None = Field(
        default=None,
        min_length=1,
        description='One or more carmakers, only the ones the user named. "Sirf Audi" is ["Audi"].',
    )
    model: list[ModelName] | None = Field(
        default=None,
        min_length=1,
        description=(
            "One or more models, only the ones the user named. A model name starts with its "
            'carmaker: "Swift" is "Maruti Swift". If the words fit several models, send them '
            'all: "Alto" is "Maruti Alto", "Maruti Alto 800", "Maruti Alto K10" and so on.'
        ),
    )
    # A WHERE condition like the others, so every car found has all of these features
    features: list[FeatureName] | None = Field(
        default=None,
        min_length=1,
        description=(
            "Features every car must have, only the ones the user asked for. Pick the names "
            'that mean the same thing as the user\'s words: "ABS" is "Anti Lock Braking System", '
            '"sunroof" is "Sun Roof". Only cars whose feature list in our data has all of '
            "them are found."
        ),
    )
    # Not limits: the order of the cars found, and which 24 of them to show
    sort_by: SortBy = Field(
        default="price",
        description=(
            'The order: "price" (cheapest first), "price_high" (most expensive first), '
            '"km" (lowest km driven first) or "year" (newest first).'
        ),
    )
    page_number: int = Field(
        default=1,
        ge=1,
        description='Which page of 24 cars. For more cars ("aur dikhao"), the next page.',
    )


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
