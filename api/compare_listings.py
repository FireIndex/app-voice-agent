"""Level 3: the compare_listings tool. It puts 2 or 3 listings side by side (FR-11).

The agent reads the rows and the feature differences, then says the main differences.
If the cars show the same features, it must say "our data shows the same features", never
"they are the same": different trims often share one feature list in the raw data
(see "Known limits" in data/README.md).
"""

from pydantic import BaseModel, Field

from api.get_listing import get_listing

# The rows of the compare table: price, year, km and owner first, then the key specs
COMPARE_FIELDS = [
    "name",
    "listed_price",
    "make_year",
    "km_driven",
    "owner_count",
    "seller_type",
    "fuel",
    "transmission",
    "body_type",
    "engine_cc",
    "power_bhp",
    "mileage",
    "mileage_unit",
    "seats",
    "boot_space_litres",
]


class CompareRow(BaseModel):
    field: str = Field(description="A column of ListingDetail, for example listed_price")
    values: list[str | int | float | None] = Field(
        description="One value per listing, in the order of listing_ids. None = not in our data"
    )


class Comparison(BaseModel):
    listing_ids: list[int]
    rows: list[CompareRow]
    features_in_all: list[str] = Field(description="Features that every car lists")
    features_not_in_all: dict[int, list[str]] = Field(
        description="For each listing: the features it lists that at least one other car does not"
    )
    notes: list[str] = Field(description="Things the agent must say, in its own words")


def compare_listings(listing_ids: list[int]) -> Comparison:
    """Put the listings side by side. Raises ValueError if an ID does not exist."""
    cars = [get_listing(listing_id) for listing_id in listing_ids]
    missing = [listing_id for listing_id, car in zip(listing_ids, cars) if car is None]
    if missing:
        raise ValueError(f"No listing with ID: {missing}")

    details = [car.model_dump() for car in cars]
    rows = [
        CompareRow(field=field, values=[detail[field] for detail in details])
        for field in COMPARE_FIELDS
    ]

    feature_sets = [set(car.all_features) for car in cars]
    in_all = set.intersection(*feature_sets)  # the names that every car lists
    not_in_all = {
        car.listing_id: sorted(features - in_all) for car, features in zip(cars, feature_sets)
    }

    notes = []
    for car in cars:
        if not car.all_features:  # then every other car seems to have "extra" features
            notes.append(f"Our data has no feature list for listing {car.listing_id}.")
    if not notes and not any(not_in_all.values()):
        notes.append(
            'Our data shows the same features for these cars. Never say "they are the same".'
        )

    return Comparison(
        listing_ids=listing_ids,
        rows=rows,
        features_in_all=sorted(in_all),
        features_not_in_all=not_in_all,
        notes=notes,
    )
