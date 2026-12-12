"""Level 4: the request_visit tool. It saves a demo visit request (FR-18, FR-19).

Rules from the plan:
- The agent reads back the listing, city and exact date, and calls this only after the user
  says yes. The reply is "Demo request saved", never "booked" or "confirmed".
- The visitor gives no name, phone number or ID. The app adds its own demo contact.
- Save once, even if the tool runs twice: the same session, listing and date always get the
  same request ID (the UNIQUE rule on visit_requests in data/schema.sql).
"""

from datetime import date

from pydantic import BaseModel, Field
from sqlalchemy import text

from api.db import engine
from api.get_listing import get_listing

DEMO_CONTACT = "Kaunsi Gaadi? demo desk (no real contact details)"


class VisitRequest(BaseModel):
    session_id: str = Field(min_length=1, description="The chat the request comes from")
    listing_id: int
    visit_date: date = Field(description="The exact date, for example 2026-12-12")


class SavedVisit(BaseModel):
    request_id: int
    listing_id: int
    name: str
    city: str = Field(description="The listing's city")
    visit_date: date
    contact: str
    already_saved: bool = Field(description="True if this request was saved before (a retry)")


def request_visit(request: VisitRequest) -> SavedVisit:
    """Saves the request once. Raises LookupError for an unknown listing, ValueError for a
    date in the past."""
    listing = get_listing(request.listing_id)
    if listing is None:
        raise LookupError(f"No listing with ID {request.listing_id}.")
    if request.visit_date < date.today():
        raise ValueError(f"{request.visit_date} is in the past.")

    values = {
        "session_id": request.session_id,
        "listing_id": request.listing_id,
        "visit_date": request.visit_date,
        "city": listing.city,  # from the listing, so it is always the car's real city
        "contact": DEMO_CONTACT,
    }
    with engine.begin() as conn:  # one transaction: saved only if every step works
        # DO NOTHING: if the same request is already saved, no new row and no request_id back
        request_id = conn.execute(
            text(
                "INSERT INTO visit_requests (session_id, listing_id, visit_date, city, contact) "
                "VALUES (:session_id, :listing_id, :visit_date, :city, :contact) "
                "ON CONFLICT (session_id, listing_id, visit_date) DO NOTHING "
                "RETURNING request_id"
            ),
            values,
        ).scalar_one_or_none()
        already_saved = request_id is None
        if already_saved:  # a retry: find the first one
            request_id = conn.execute(
                text(
                    "SELECT request_id FROM visit_requests WHERE session_id = :session_id "
                    "AND listing_id = :listing_id AND visit_date = :visit_date"
                ),
                values,
            ).scalar_one()

    return SavedVisit(
        request_id=request_id,
        listing_id=listing.listing_id,
        name=listing.name,
        city=listing.city,
        visit_date=request.visit_date,
        contact=DEMO_CONTACT,
        already_saved=already_saved,
    )
