# API

FastAPI service for the tools the agent calls. Each tool is a plain Python function in its own
file, and `main.py` turns them into web endpoints. Deployed to Google Cloud Run in week 6.

| Tool | File | Endpoint |
| --- | --- | --- |
| `search_listings` | `search_listings.py` | `GET /listings?city=New Delhi&fuel=CNG&max_price=400000` |
| `get_listing` | `get_listing.py` | `GET /listings/777` |
| `compare_listings` | `compare_listings.py` | `GET /compare?listing_ids=777&listing_ids=561` |
| `check_feature` | `check_feature.py` | `GET /listings/777/features?feature_names=Sun Roof` |
| `request_visit` | `request_visit.py` | `POST /visits` with `{"session_id", "listing_id", "visit_date"}` |
| `check_challans` | `check_challans.py` | `POST /challans` with `{"number": "UP14X8704"}` |

`update_ui` runs inside the agent. The API also serves the
web app (`web/`) at http://127.0.0.1:8000.

- **Run:** `uv run uvicorn api.main:app --reload`, then open http://127.0.0.1:8000/docs to try
  every endpoint in the browser.
- **Test:** `uv run pytest evals/test_api.py` (the database must be running).

## The tools

- `search_listings` (Level 3): every limit the user gave becomes a SQL condition, so no car
  outside a limit comes back. Limits: city, `max_price`, `body_type`, `fuel`, `transmission`,
  `min_year`, `max_km`, `max_owners`, `carmaker`, `model` and `features`. 24 listings a page
  (`page_number`, from 1), plus `total_found` and `total_pages`. Cheapest first, unless
  `sort_by` asks for `price_high`, `km` (lowest first) or `year` (newest first); each order
  sorts every match, not only one page. Only the demo subset is searched. The city must be one of New
  Delhi, Noida, Gurgaon and Ghaziabad. `city`, `fuel`, `body_type`, `carmaker` and `model` take
  one value or more ("CNG ya petrol": `?fuel=CNG&fuel=Petrol`). `transmission` takes one,
  because "manual ya automatic" means no limit. An unknown limit gets a 422 error instead of
  being ignored, so a search never quietly drops one.
- The limits live in `search_filters.py` (`SearchFilters`), which has no database code: the
  agent gives them to its LLM as the search tool's schema, so its machine needs no
  `DATABASE_URL`, only the name lists in `data/`.
- `carmaker`, `model` and `features` take only names from our data (`names.py` reads the lists
  in `data/`): "sirf Audi" is `?carmaker=Audi`, "Swift" is `?model=Maruti Swift`. `features`
  is a SQL condition too, so every car found has all of them, not only some of the 5 shown:
  `?features=Anti Lock Braking System&features=Sun Roof` finds 36 in New Delhi.
- `get_listing` (Level 3): one listing with its car's model, variant, specs and features. The
  web app's cards and pictures use it too. Spec questions
  (mileage, seats) are answered from it. An empty spec (`null`) means "not in our data".
- `compare_listings` (Level 3): 2 or 3 listings as side-by-side rows, plus the features that
  only some of them list. `notes` tells the agent what it must say, for example "our data shows
  the same features" (never "they are the same").
- `check_feature` (Level 2): answers "AC hai?" for one listing. An LLM picks the feature names
  from our list, then the database answers "yes" or "not in our data", never "no". The endpoint
  takes only names from our list (`FeatureName`); the agent's LLM picks them. Try it:
  `uv run python -m api.check_feature 777 "chamde ki seat hai?"`. Test the LLM's pick with
  `uv run python -m evals.check_features 10` (cases in `evals/feature_words.txt`).
- `request_visit` (Level 4): saves a demo visit request in `visit_requests`. The agent calls it
  only after it read back the listing, city and exact date and the user said yes. The city comes
  from the listing, and the contact is the app's demo contact, never the visitor's details. The
  same session, listing and date always get the same `request_id` (`already_saved` is true the
  second time), so a retry never saves twice (core check 9). An unknown listing is a 404, a
  date in the past a 422.
- `check_challans` (the challan check, demo data in `data/challans.sql`): the challans for one
  number, newest first, with `pending_rupees`, the fines still to pay. The number may be a
  vehicle, driving licence or challan number: all three are searched, and `matched_by` says
  which one fitted. It is cleaned first ("up 14 x-8704" is UP14X8704); with fewer than 4
  letters and digits left, or without a state code at the start (UP, DL; or the year and BH
  for a Bharat-series number), it is a 422: by voice the state code was once lost. It is POST, so the number never appears in an address
  or the access log, and it is never saved. The challans carry no licence number. Try it:
  `uv run python -m api.check_challans "up 14 x 8704"`.
