# API

Starts in week 2. FastAPI service for the tools the agent calls: `search_listings`,
`get_listing`, `compare_listings`, `check_feature` and `request_visit` (`update_ui` runs inside
the agent). Deployed to Google Cloud Run in week 6.

- `check_feature.py` (Level 2): answers "AC hai?" for one listing. An LLM picks the feature names
  from our list, then the database answers "yes" or "not in our data", never "no". Try it:
  `uv run python -m api.check_feature 777 "chamde ki seat hai?"`. Test the LLM's pick with
  `uv run python -m evals.check_features 10` (cases in `evals/feature_words.txt`). It becomes a
  FastAPI endpoint in Level 3.
