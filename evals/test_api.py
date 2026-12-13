"""Checks for the API tools (Levels 3-4), on the demo subset.

Run from the repo root:   uv run pytest evals/test_api.py   (the database must be running)
The expected listings come from evals/core/core_checks.md and data/README.md.
"""

from datetime import date, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text

from api.db import engine
from api.main import app

client = TestClient(app)  # calls the endpoints directly, no server needed

NEXT_WEEK = str(date.today() + timedelta(days=7))

DEMO_SEARCH = {"city": "New Delhi", "fuel": "CNG", "body_type": "Hatchback", "max_price": 400000}


def search(params: dict) -> dict:
    response = client.get("/listings", params=params)
    assert response.status_code == 200, response.json()
    return response.json()


def ids(result: dict) -> list[int]:
    return [car["listing_id"] for car in result["listings"]]


# ---------- search_listings ----------


def test_search_demo_story():
    result = search(DEMO_SEARCH | {"max_km": 70000})  # core check 1
    assert result["total_found"] == 5
    assert (result["page_number"], result["total_pages"]) == (1, 1)
    assert ids(result) == [777, 561, 24, 848, 828]


def test_search_shows_every_match_up_to_24():
    result = search(DEMO_SEARCH)  # the demo story without the km limit
    assert result["total_found"] == 12
    assert len(result["listings"]) == 12
    assert ids(result)[:5] == [131, 259, 777, 167, 885]  # cheapest first


def test_search_pages_of_24():
    # "Delhi mein 4 lakh tak": 73 cars, so 4 pages. No car is on two pages.
    limits = {"city": "New Delhi", "max_price": 400000}
    pages = [search(limits | {"page_number": number}) for number in [1, 2, 3, 4]]
    assert [page["total_found"] for page in pages] == [73, 73, 73, 73]
    assert [page["total_pages"] for page in pages] == [4, 4, 4, 4]
    assert [len(page["listings"]) for page in pages] == [24, 24, 24, 1]
    all_ids = [listing_id for page in pages for listing_id in ids(page)]
    assert len(set(all_ids)) == 73
    prices = [car["listed_price"] for page in pages for car in page["listings"]]
    assert prices == sorted(prices)  # cheapest first across the pages too


def test_search_sort_orders():
    # Core check 2: the demo story by km. Each order sorts every match, not only one page.
    by_km = search(DEMO_SEARCH | {"max_km": 70000, "sort_by": "km"})
    assert ids(by_km) == [24, 777, 561, 848, 828]

    years = [car["make_year"] for car in search(DEMO_SEARCH | {"sort_by": "year"})["listings"]]
    assert years == sorted(years, reverse=True)  # newest first
    result = search({"city": "Noida", "sort_by": "price_high"})
    prices = [car["listed_price"] for car in result["listings"]]
    assert prices == sorted(prices, reverse=True)  # most expensive first


def test_search_max_owners():
    result = search(DEMO_SEARCH | {"max_km": 70000, "max_owners": 1})
    assert ids(result) == [777, 561, 24, 828]  # 848 is a second-owner car


def test_search_two_fuels():
    # "CNG ya petrol" finds every CNG car and every petrol car, and nothing else
    both = search({"city": "New Delhi", "fuel": ["CNG", "Petrol"]})
    cng = search({"city": "New Delhi", "fuel": "CNG"})
    petrol = search({"city": "New Delhi", "fuel": "Petrol"})
    assert both["total_found"] == cng["total_found"] + petrol["total_found"]
    assert all(car["fuel"] in ["CNG", "Petrol"] for car in both["listings"])


def test_search_two_body_types():
    both = search({"city": "Noida", "body_type": ["Hatchback", "Sedan"]})
    hatchback = search({"city": "Noida", "body_type": "Hatchback"})
    sedan = search({"city": "Noida", "body_type": "Sedan"})
    assert both["total_found"] == hatchback["total_found"] + sedan["total_found"]
    assert all(car["body_type"] in ["Hatchback", "Sedan"] for car in both["listings"])


def test_search_one_match():
    result = search({"city": "New Delhi", "fuel": "CNG", "body_type": "Sedan"})
    assert ids(result) == [335]


def test_search_two_cities():
    # The demo story in New Delhi and Noida: the 5 Delhi cars plus Noida's 807 and 107
    result = search(DEMO_SEARCH | {"city": ["New Delhi", "Noida"], "max_km": 70000})
    assert result["total_found"] == 7
    assert ids(result) == [777, 807, 561, 24, 848, 828, 107]  # cheapest first, cities mixed


def test_search_no_match_anywhere():
    # Core check 4: no automatic SUV up to 2 lakh, in New Delhi or the nearby cities
    cities = ["New Delhi", "Noida", "Gurgaon", "Ghaziabad"]
    params = {"city": cities, "transmission": "Automatic", "body_type": "SUV"}
    result = search(params | {"max_price": 200000})
    assert result == {"total_found": 0, "page_number": 1, "total_pages": 0, "listings": []}


def test_search_never_outside_the_limits():
    limits = {"city": "Noida", "max_price": 500000, "min_year": 2015, "max_km": 80000}
    result = search(limits | {"max_owners": 1, "transmission": "Manual"})
    assert result["listings"], "pick limits that find some cars"
    for car in result["listings"]:
        assert car["city"] == "Noida"
        assert car["listed_price"] <= 500000
        assert car["make_year"] >= 2015
        assert car["km_driven"] <= 80000
        assert car["owner_count"] <= 1
        assert car["transmission"] == "Manual"


def test_search_unknown_limit_is_an_error():
    # "budget" is not a filter: ignoring it would show cars over the user's budget
    response = client.get("/listings", params={"city": "New Delhi", "budget": 400000})
    assert response.status_code == 422


def test_search_unknown_city_is_an_error():
    response = client.get("/listings", params={"city": "Lucknow"})
    assert response.status_code == 422


def test_search_bad_values_are_errors():
    bad_values = [
        {"max_km": -5},
        {"max_owners": 0},
        {"fuel": "Kerosene"},
        {"max_km": "70,000"},
        {"sort_by": "colour"},
        {"page_number": 0},
    ]
    for bad in bad_values:
        response = client.get("/listings", params={"city": "New Delhi"} | bad)
        assert response.status_code == 422, bad


def test_search_carmaker():
    result = search({"city": "New Delhi", "carmaker": "Audi"})  # "sirf Audi"
    assert result["total_found"] == 3
    assert ids(result) == [11097, 10624, 10509]


def test_search_models():
    alto = ["Maruti Alto", "Maruti Alto 800", "Maruti Alto K10"]
    result = search({"city": "New Delhi", "model": alto})
    assert result["total_found"] == 5
    assert all(car["name"].startswith("Maruti Alto") for car in result["listings"])


def test_search_features_every_car_has_them():
    # "Delhi mein ABS aur sunroof wali car": a WHERE condition, so no car without them is shown
    wanted = ["Anti Lock Braking System", "Sun Roof"]
    result = search({"city": "New Delhi", "features": wanted})
    assert result["total_found"] == 36
    for listing_id in ids(result):
        features = client.get(f"/listings/{listing_id}").json()["all_features"]
        assert all(name in features for name in wanted), listing_id


def test_search_unknown_names_are_errors():
    for bad in [{"carmaker": "Tesla"}, {"model": "Swift"}, {"features": "Jet Engine"}]:
        response = client.get("/listings", params={"city": "New Delhi"} | bad)
        assert response.status_code == 422, bad


# ---------- get_listing ----------


def test_get_listing():
    car = client.get("/listings/777").json()  # core check 1: "pehli wali"
    assert car["name"] == "Maruti Alto 800 CNG LXI"
    assert (car["model"], car["variant"]) == ("Maruti Alto 800", "CNG LXI")
    assert car["make_year"] == 2014
    assert car["owner_count"] == 1
    assert car["mileage_unit"] == "km/kg"
    assert car["ground_clearance_mm"] is None  # not in our data
    assert "Air Conditioner" in car["all_features"]


def test_get_listing_unknown_id():
    assert client.get("/listings/99999999").status_code == 404


# ---------- compare_listings ----------


def compare(listing_ids: list[int]) -> dict:
    response = client.get("/compare", params={"listing_ids": listing_ids})
    assert response.status_code == 200, response.json()
    return response.json()


def test_compare_rows_follow_the_id_order():
    result = compare([561, 777])
    price = next(row for row in result["rows"] if row["field"] == "listed_price")
    assert price["values"] == [285000, 220000]
    assert "Remote Trunk Opener" in result["features_not_in_all"]["777"]
    assert result["notes"] == []


def test_compare_same_features():
    result = compare([848, 828])  # the same variant
    assert result["features_not_in_all"] == {"848": [], "828": []}
    assert "same features" in result["notes"][0]


def test_compare_no_feature_list():
    result = compare([777, 171])  # 171 has no feature list in our data
    assert result["notes"] == ["Our data has no feature list for listing 171."]


def test_compare_needs_2_or_3_ids():
    assert client.get("/compare", params={"listing_ids": [777]}).status_code == 422
    four = [777, 561, 24, 848]
    assert client.get("/compare", params={"listing_ids": four}).status_code == 422


def test_compare_unknown_id():
    response = client.get("/compare", params={"listing_ids": [777, 99999999]})
    assert response.status_code == 404


# ---------- check_feature ----------


def test_check_feature():
    params = {"feature_names": ["Air Conditioner", "Sun Roof"]}
    result = client.get("/listings/777/features", params=params).json()
    # Core check 7: a feature that is not listed is "not in our data", never "no"
    assert result["answers"] == {"Air Conditioner": "yes", "Sun Roof": "not in our data"}


def test_check_feature_no_name():
    result = client.get("/listings/777/features").json()
    assert result["answers"] == {}
    assert "not in our data" in result["note"]


def test_check_feature_unknown_name_or_id():
    params = {"feature_names": ["Flying Mode"]}
    assert client.get("/listings/777/features", params=params).status_code == 422
    params = {"feature_names": ["Air Conditioner"]}
    assert client.get("/listings/99999999/features", params=params).status_code == 404


# ---------- request_visit ----------


def visit(details: dict):
    return client.post("/visits", json=details)


def test_request_visit_saves_once():
    # Core check 9: the same request twice leaves one row, and both calls get the same ID
    session_id = f"test-{uuid4()}"  # a new session, so earlier test runs never match
    details = {"session_id": session_id, "listing_id": 777, "visit_date": NEXT_WEEK}
    first = visit(details).json()
    second = visit(details).json()
    with engine.begin() as conn:
        rows = conn.execute(
            text("SELECT city, contact FROM visit_requests WHERE session_id = :id"),
            {"id": session_id},
        ).all()
        conn.execute(text("DELETE FROM visit_requests WHERE session_id = :id"), {"id": session_id})

    assert first["request_id"] == second["request_id"]
    assert (first["already_saved"], second["already_saved"]) == (False, True)
    assert len(rows) == 1
    assert rows[0].city == "New Delhi"  # from the listing, not from the chat
    assert "demo" in rows[0].contact  # the app's demo contact, never the visitor's details


def test_request_visit_bad_requests():
    details = {"session_id": "test", "listing_id": 777, "visit_date": NEXT_WEEK}
    assert visit(details | {"listing_id": 99999999}).status_code == 404
    assert visit(details | {"visit_date": "2020-01-01"}).status_code == 422  # in the past
    assert visit(details | {"visit_date": "Saturday"}).status_code == 422  # not an exact date


# ---------- check_challans (demo rows from data/challans.sql) ----------


def challans(number: str) -> dict:
    response = client.post("/challans", json={"number": number})
    assert response.status_code == 200, response.json()
    return response.json()


def test_challans_by_vehicle_licence_or_challan_number():
    by_vehicle = challans("UP14X8705")
    assert (by_vehicle["matched_by"], by_vehicle["found"]) == ("vehicle number", 2)
    assert by_vehicle["pending_rupees"] == 1000  # the helmet challan; the other one is paid
    # Newest first
    assert [c["challan_number"] for c in by_vehicle["challans"]] == [
        "UP1400000000002",
        "UP1400000000001",
    ]
    assert challans("UP1420190000001")["matched_by"] == "licence number"
    by_challan = challans("UP1400000000001")
    assert (by_challan["matched_by"], by_challan["found"]) == ("challan number", 1)


def test_challans_clean_the_number():
    # Spaces, dashes and small letters, as people type and as speech-to-text writes them
    result = challans("up 14 x-8705")
    assert (result["number"], result["found"]) == ("UP14X8705", 2)


def test_challans_never_carry_the_licence_number():
    for challan in challans("UP1420190000001")["challans"]:
        assert "licence_number" not in challan


def test_challans_none_found():
    result = challans("DL01AB0000")
    assert (result["found"], result["matched_by"], result["pending_rupees"]) == (0, None, 0)
    assert "Demo data" in result["note"]


def test_challans_bad_numbers_are_errors():
    for number in ["", "UP", "यूपी"]:  # Hindi letters are not cleaned into English ones
        assert client.post("/challans", json={"number": number}).status_code == 422


def test_challans_need_the_state_code():
    # By voice "UP" was once heard as "अब" and dropped: the API must not answer "no challans"
    response = client.post("/challans", json={"number": "14X8705"})
    assert response.status_code == 422
    assert "state code" in response.json()["detail"]
    assert challans("22 BH 1234 AA")["found"] == 0  # a Bharat-series number is whole
