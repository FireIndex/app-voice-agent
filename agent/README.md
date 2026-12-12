# Agent

- **Week 1 (Level 1):** `chat.py`, a text chatbot in the terminal on OpenAI gpt-6-luna: a system
  prompt plus chat history. Run it with `uv run python -m agent.chat`.
- **Weeks 2-3 (Levels 3-4):** the LangGraph agent that calls the tools.
  - `tools.py`: the six tools (`search_listings`, `get_listing`, `compare_listings`,
    `check_feature` and, in Level 4, `update_ui` and `request_visit`). All but `update_ui` call
    our API over HTTP (`API_URL` in `.env`). `request_visit` takes the session ID from the
    graph's config, never from the LLM. Their schemas come from the API's own types (`SearchFilters`,
    `FeatureName`), so the LLM and the API agree: a new search limit, such as `features`,
    reaches the LLM with no change here.
  - `graph.py`: the agent loop, a graph with two nodes. `llm` calls gpt-6-luna with the tools;
    if it asks for tool calls, `tools` runs them and the LLM reads the results, until it replies.
    The system prompt holds the rules from the plan (never loosen a limit, "not in our data",
    no price or condition judgment, no loans, no ID details, read back a visit before saving it)
    and today's date, so "Saturday ko" becomes an exact date.
  - `screen.py` (Level 4): what the browser shows (`Screen`: page, results in on-screen order,
    sort, open listing, compare, shortlist, and the pages seen before, for "go back") and
    `apply_change`, which changes it. Only a new page is added to that history. Before each
    user message, a note of the screen goes into the chat, so "pehli wali" means the first
    listing on screen, even after a manual re-sort (FR-9).
  - The screen changes: `search_listings` shows its results, `compare_listings` opens the
    compare page, and `update_ui` opens a listing, changes the shortlist, goes to a page or
    goes back. The tools send each change to `send_to_screen`, a function the caller puts in
    the graph's config. `run_turn` in `graph.py` collects the changes and applies them after
    the turn. The config also holds the screen, so `update_ui` can refuse "go back" when
    there is no page before (the LLM ignored a prompt rule for that and said it went back).
  - `server.py` (Level 4): `POST /chat` for the web app. It takes the user's words and the
    screen, calls `run_turn`, and returns the reply and the new screen. Each session's chat is
    kept in memory. Run: `uv run uvicorn agent.server:app --port 8001` (see `web/README.md`).
  - In the terminal, without the web app: `uv run uvicorn api.main:app`, then
    `uv run python -m agent.graph`. It prints each tool call, the start of each result, the
    screen when it changes and the time of each turn.
- **Week 4 (Level 5):** the same agent inside LiveKit, with Deepgram speech-to-text and
  Speechify text-to-speech, with Gemini as the backup (the order is `TTS_PROVIDERS` in `.env`).
