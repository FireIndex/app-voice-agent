"""Level 3: the get_listing tool. It returns one listing with its car's specs and features.

Spec questions ("mileage kitna hai?", "kitni seats hain?") are answered from this result.
A spec that is empty (None) means "not in our data": the agent must never guess it.
Feature questions ("AC hai?") go to check_feature, which never says "no" (FR-15).
"""

from pydantic import BaseModel, Field
from sqlalchemy import text

from api.db import engine


class ListingDetail(BaseModel):
    """One listing and its variant. Every column is explained in data/schema.sql."""

    # This one car for sale
    listing_id: int
    name: str
    carmaker: str
    model: str = Field(description='For example "Maruti Alto 800"')
    variant: str = Field(description='For example "CNG LXI"')
    city: str
    make_year: int
    km_driven: int
    owner_count: int = Field(description="1 = first owner, 2 = second owner, 0 = unregistered")
    seller_type: str = Field(description="dealer or individual")
    listed_price: int = Field(description="In rupees")
    colour: str | None
    # The variant's specs, the same for every car of this variant. None = not in our data.
    body_type: str
    fuel: str
    transmission: str
    engine_cc: int | None
    power_bhp: float | None
    torque_nm: float | None
    seats: int | None
    boot_space_litres: int | None
    ground_clearance_mm: int | None
    top_speed_kmph: int | None
    acceleration_seconds: float | None = Field(description="0 to 100 km/h")
    mileage: float | None
    mileage_unit: str | None = Field(description="kmpl, or km/kg for CNG")
    all_features: list[str] = Field(description="Empty if our data has no feature list")


def get_listing(listing_id: int) -> ListingDetail | None:
    """One listing with its car's specs and features, or None if there is no such listing."""
    query = text(
        "SELECT * FROM listings JOIN variants USING (variant_id) WHERE listing_id = :listing_id"
    )
    with engine.connect() as conn:
        row = conn.execute(query, {"listing_id": listing_id}).mappings().one_or_none()
    if row is None:
        return None
    return ListingDetail(**row)  # Pydantic keeps only the fields listed in ListingDetail
