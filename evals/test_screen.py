"""Checks for the screen changes in agent/screen.py. No LLM, no API, no database.

Run from the repo root:   uv run pytest evals/test_screen.py
"""

from agent.screen import Screen, apply_change, describe_screen
from api.search_listings import SearchFilters

# The demo story's search (core check 1), as search_listings sends it to the screen
DEMO_SEARCH = {
    "city": ["New Delhi"],
    "max_price": 400000,
    "body_type": ["Hatchback"],
    "fuel": ["CNG"],
    "max_km": 70000,
}


def show_results(ids: list[int], total_found: int = 5) -> dict:
    """The change search_listings sends."""
    return {
        "action": "show_results",
        "listing_ids": ids,
        "search": DEMO_SEARCH,
        "total_found": total_found,
    }


def test_a_new_screen_starts_at_home():
    assert Screen().page == "home"
    assert "Search: none" in describe_screen(Screen())


def test_show_results_replaces_the_list():
    screen = Screen(results=[1, 2], page="shortlist")
    screen = apply_change(screen, show_results([777, 561, 24]))
    assert screen.results == [777, 561, 24]
    assert screen.page == "results"
    # The browser needs the search to change the order or the page by hand
    assert screen.search.city == ["New Delhi"]
    assert (screen.search.sort_by, screen.search.page_number) == ("price", 1)
    assert screen.total_found == 5


def test_shortlist_add_and_remove():
    screen = apply_change(Screen(), {"action": "add_to_shortlist", "listing_ids": [777, 561]})
    screen = apply_change(screen, {"action": "add_to_shortlist", "listing_ids": [777]})
    assert screen.shortlist == [777, 561]  # no listing twice
    screen = apply_change(screen, {"action": "remove_from_shortlist", "listing_ids": [777]})
    assert screen.shortlist == [561]


def test_open_listing_and_go_to_page():
    screen = apply_change(Screen(), {"action": "open_listing", "listing_ids": [777]})
    assert (screen.page, screen.open_listing) == ("listing", 777)
    screen = apply_change(screen, {"action": "go_to_page", "page": "results"})
    assert (screen.page, screen.open_listing) == ("results", 777)  # the listing stays open


def test_the_old_screen_never_changes():
    old = Screen()
    apply_change(old, {"action": "add_to_shortlist", "listing_ids": [777]})
    assert old.shortlist == []


def test_the_llm_sees_the_on_screen_order():
    # Core check 2: the demo search, sorted by km by hand. "Pehli wali" is now listing 24
    by_km = SearchFilters(**DEMO_SEARCH, sort_by="km")
    screen = Screen(page="results", search=by_km, total_found=5, results=[24, 777, 561, 848, 828])
    note = describe_screen(screen)
    assert "sorted by km driven, lowest first, page 1 of 1" in note
    assert "Results on screen, in order: 1. listing 24, 2. listing 777" in note


def test_the_llm_sees_the_search():
    # The LLM copies these limits when the user asks for another order or more cars
    search = SearchFilters(city=["New Delhi"], max_price=400000, page_number=2)
    note = describe_screen(Screen(search=search, total_found=73))
    assert 'Search: {"city":["New Delhi"],"max_price":400000}, 73 found' in note
    assert "page 2 of 4" in note


def test_go_back():
    s = Screen(page="results")
    s = apply_change(s, {"action": "open_listing", "listing_ids": [777]})
    s = apply_change(s, {"action": "go_back"})
    assert s.page == "results"
    assert s.history == []


def test_go_back_skips_the_same_page():
    # Listing 777, then 561 on the same page: back goes to the results, not to "listing" again
    s = Screen(page="results", results=[777, 561, 24])
    s = apply_change(s, {"action": "open_listing", "listing_ids": [777]})
    s = apply_change(s, {"action": "open_listing", "listing_ids": [561]})
    assert s.history == ["results"]
    # A new search while on the results page is no page change either
    s = apply_change(s, show_results([24]))
    s = apply_change(s, show_results([848]))
    assert s.history == ["results", "listing"]


def test_go_back_with_no_page_before():
    s = apply_change(Screen(), {"action": "go_back"})
    assert (s.page, s.history) == ("home", [])
    # The LLM reads this, so it can say there is no page to go back to
    assert "Back goes to: none" in describe_screen(s)


def test_show_challans():
    screen = apply_change(Screen(), {"action": "show_challans", "number": "UP14X8704"})
    assert (screen.page, screen.challan_check) == ("challans", "UP14X8704")
    assert "Challans shown for: UP14X8704" in describe_screen(screen)
    screen = apply_change(screen, {"action": "go_back"})
    assert screen.page == "home"
