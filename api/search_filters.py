"""The limits of a search (SearchFilters) and their types. The API checks a search with them,
and the agent gives them to its LLM as the search tool's schema. This file has no database code,
so the agent can import it on a machine without DATABASE_URL.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from api.names import CarmakerName, FeatureName, ModelName

PAGE_SIZE = 24  # listings on one results page (FR-7); the screen shows the whole page

# The orders a search can have. Each one sorts every match, not only the cars on screen.
SortBy = Literal["price", "price_high", "km", "year"]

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
