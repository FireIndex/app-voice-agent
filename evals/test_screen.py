"""Checks for the screen changes in agent/screen.py. No LLM, no API, no database.

Run from the repo root:   uv run pytest evals/test_screen.py
"""

from agent.screen import Screen, apply_change, describe_screen


def test_show_results_replaces_the_list():
    screen = Screen(results=[1, 2], page="shortlist")
    screen = apply_change(screen, {"action": "show_results", "listing_ids": [777, 561, 24]})
    assert screen.results == [777, 561, 24]
    assert screen.page == "results"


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
    # Core check 2: the demo search, re-sorted by km by hand. "Pehli wali" is now listing 24
    screen = Screen(results=[24, 777, 561, 848, 828])
    assert "1. listing 24, 2. listing 777" in describe_screen(screen)


def test_go_back():
    s = Screen()
    s = apply_change(s, {"action": "open_listing", "listing_ids": [777]})
    s = apply_change(s, {"action": "go_back"})
    assert s.page == "results"
    assert s.history == []


def test_go_back_skips_the_same_page():
    # Listing 777, then 561 on the same page: back goes to the results, not to "listing" again
    s = Screen(results=[777, 561, 24])
    s = apply_change(s, {"action": "open_listing", "listing_ids": [777]})
    s = apply_change(s, {"action": "open_listing", "listing_ids": [561]})
    assert s.history == ["results"]
    # A new search while on the results page is no page change either
    s = apply_change(s, {"action": "show_results", "listing_ids": [24]})
    s = apply_change(s, {"action": "show_results", "listing_ids": [848]})
    assert s.history == ["results", "listing"]


def test_go_back_with_no_page_before():
    s = apply_change(Screen(), {"action": "go_back"})
    assert (s.page, s.history) == ("results", [])
    # The LLM reads this, so it can say there is no page to go back to
    assert "Back goes to: none" in describe_screen(s)
