"""The challan check: traffic challans for one number (demo data, data/challans.sql).

Rules (plan: safety rules):
- One number per lookup: a vehicle number, a driving licence number or a challan number. People
  rarely say which, so all three columns are searched; matched_by says which one fitted.
- The number is only read, never saved. The endpoint takes it in the request body (POST), so the
  server's access log does not show it either.
- The challans in the reply carry no licence number.
- A number must start with its state code (UP, DL) or, in the Bharat series, the year and BH
  (22BH1234AA). Without it, part of the number was missed: a 422 error, so the user is asked.

Try it:   uv run python -m api.check_challans "up 14 x 8705"
"""

import re
import sys
from datetime import date

from pydantic import BaseModel, Field
from sqlalchemy import text

from api.db import engine

DEMO_NOTE = (
    "Demo data: these challans are made up. Real challans are checked and paid on the official "
    "e-challan website of Parivahan, not here."
)

# All three numbers start with a state code (UP, DL); a Bharat-series vehicle with the year and BH
STARTS_RIGHT = re.compile(r"[A-Z]{2}|\d{2}BH")


class ChallanQuery(BaseModel):
    number: str = Field(
        min_length=1,
        max_length=40,
        description="A vehicle number, driving licence number or challan number, in English "
        "letters and digits, for example UP14X8705",
    )


class Challan(BaseModel):
    challan_number: str
    vehicle_number: str
    vehicle_type: str
    offence: str
    fine_rupees: int
    challan_date: date
    place: str
    status: str = Field(description="pending (still to pay) or paid")


class ChallanResult(BaseModel):
    number: str = Field(description="The number as searched: capital letters and digits only")
    matched_by: str | None = Field(
        description="vehicle number, licence number or challan number; null when none was found"
    )
    found: int
    pending_rupees: int = Field(description="The fines still to pay, added up")
    challans: list[Challan] = Field(description="Newest first")
    note: str


def clean_number(number: str) -> str:
    """"up 14 x-8705" -> "UP14X8705": people write the same number with spaces or small letters."""
    return re.sub(r"[^A-Z0-9]", "", number.upper())


def check_challans(query: ChallanQuery) -> ChallanResult:
    """The challans for one number. Raises ValueError when it cannot be a whole number."""
    number = clean_number(query.number)
    if len(number) < 4:  # Hindi letters are removed too: "यूपी" must come as "UP"
        raise ValueError(
            f"'{query.number}' is not a vehicle, licence or challan number. Send it in English "
            "letters and digits, for example UP14X8705."
        )
    if not STARTS_RIGHT.match(number):  # by voice, "UP" was once heard as "अब" and dropped
        raise ValueError(
            f"{number} does not start with a state code such as UP or DL, so part of it is "
            "missing. Check the whole number, for example UP14X8705."
        )

    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT challan_number, vehicle_number, vehicle_type, offence, fine_rupees, "
                "challan_date, place, status, "
                "CASE WHEN vehicle_number = :number THEN 'vehicle number' "
                "WHEN licence_number = :number THEN 'licence number' "
                "ELSE 'challan number' END AS matched_by "
                "FROM challans "
                "WHERE :number IN (vehicle_number, licence_number, challan_number) "
                "ORDER BY challan_date DESC, challan_number"
            ),
            {"number": number},
        ).mappings().all()

    challans = [Challan(**row) for row in rows]  # Challan has no matched_by: it is left out
    return ChallanResult(
        number=number,
        matched_by=rows[0]["matched_by"] if rows else None,
        found=len(challans),
        pending_rupees=sum(c.fine_rupees for c in challans if c.status == "pending"),
        challans=challans,
        note=DEMO_NOTE,
    )


if __name__ == "__main__":
    print(check_challans(ChallanQuery(number=sys.argv[1])).model_dump_json(indent=2))
