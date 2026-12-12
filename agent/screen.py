"""Level 4: what the browser shows, and how the agent changes it (FR-9 to FR-13).

The browser sends its screen with every message, so the agent always knows the on-screen order,
even after the user re-sorts the list by hand. A note of the screen goes into the chat just
before each user message. That is how "pehli wali" finds the right car.
During a turn, the tools send screen changes. After the turn, they are applied in order, and the
browser shows the new screen.
"""

from typing import Literal

from pydantic import BaseModel

# The pages of the web app (FR-13)
Page = Literal["results", "listing", "compare", "shortlist"]
# How the results are sorted. A search gives "price"; the user may pick another by hand.
SortedBy = Literal["price", "km", "year"]
SORT_WORDS = {
    "price": "price, cheapest first",
    "km": "km driven, lowest first",
    "year": "make year, newest first",
}

# The changes the LLM may ask for with update_ui. Search results and the compare page need no
# update_ui: search_listings and compare_listings show them by themselves.
UiAction = Literal[
    "open_listing", "add_to_shortlist", "remove_from_shortlist", "go_to_page", "go_back"
]


class Screen(BaseModel):
    """What the browser shows now."""

    page: Page = "results"
    results: list[int] = []  # the listing IDs on the results page, in on-screen order
    sorted_by: SortedBy = "price"
    open_listing: int | None = None  # the listing on the listing page
    compare: list[int] = []  # the listing IDs on the compare page
    shortlist: list[int] = []
    history: list[Page] = []  # the pages seen before, newest last, for go_back


def describe_screen(screen: Screen) -> str:
    """The screen in words, for the LLM. It goes into the chat before each user message."""
    results = ", ".join(f"{place}. listing {i}" for place, i in enumerate(screen.results, 1))
    return (
        "The screen as the user sees it now:\n"
        f"- Page: {screen.page}\n"
        f"- Results, sorted by {SORT_WORDS[screen.sorted_by]}: {results or 'none'}\n"
        f"- Open listing: {screen.open_listing or 'none'}\n"
        f"- Compare: {', '.join(map(str, screen.compare)) or 'none'}\n"
        f"- Shortlist: {', '.join(map(str, screen.shortlist)) or 'none'}\n"
        f"- Back goes to: {screen.history[-1] if screen.history else 'none'}"
    )


def go_to(screen: Screen, page: Page) -> None:
    """Shows a page and remembers the page before, so go_back can return to it."""
    if page != screen.page:  # the same page again is no step to go back from
        screen.history.append(screen.page)
        screen.page = page


def apply_change(screen: Screen, change: dict) -> Screen:
    """Returns the screen after one change, such as {"action": "open_listing", "listing_ids": [777]}.

    Changes come from the tools: show_results (search_listings), compare (compare_listings) and
    the UiAction list (update_ui).
    """
    action = change["action"]
    ids = change.get("listing_ids", [])
    new = screen.model_copy(deep=True)  # a copy, so the old screen never changes
    if action == "show_results":
        new.results = ids
        new.sorted_by = "price"  # search_listings sorts by price
        go_to(new, "results")
    elif action == "compare":
        new.compare = ids
        go_to(new, "compare")
    elif action == "open_listing":
        new.open_listing = ids[0]
        go_to(new, "listing")
    elif action == "add_to_shortlist":
        new.shortlist += [i for i in ids if i not in new.shortlist]  # no listing twice
    elif action == "remove_from_shortlist":
        new.shortlist = [i for i in new.shortlist if i not in ids]
    elif action == "go_to_page":
        go_to(new, change["page"])
    elif action == "go_back":
        if new.history:  # with no page before, the screen stays as it is
            new.page = new.history.pop()
    else:
        raise ValueError(f"Unknown screen change: {action}")
    return new
