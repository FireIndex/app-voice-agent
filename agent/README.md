# Agent

- **Week 1 (Level 1):** `chat.py`, a text chatbot in the terminal on OpenAI gpt-6-luna: a system
  prompt plus chat history. Run it with `uv run python -m agent.chat`.
- **Weeks 2-3 (Levels 3-4):** the LangGraph agent that calls the tools.
  - `tools.py`: the seven tools (`search_listings`, `get_listing`, `compare_listings`,
    `check_feature`, in Level 4 `update_ui` and `request_visit`, and `check_challans` for the
    challan check, which shows its challans on the challans page). All but `update_ui` call
    our API over HTTP (`API_URL` in `.env`). `request_visit` takes the session ID from the
    graph's config, never from the LLM. Their schemas come from the API's own types (`SearchFilters`,
    `FeatureName`), so the LLM and the API agree: a new search limit, such as `features`,
    reaches the LLM with no change here.
  - `graph.py`: the agent loop, a graph with two nodes. `llm` calls gpt-6-luna with the tools;
    if it asks for tool calls, `tools` runs them and the LLM reads the results, until it replies.
    The system prompt holds the rules from the plan (never loosen a limit, "not in our data",
    no price or condition judgment, no loans, no ID details, no answer at all off topic, only a
    friendly sentence back to cars and challans, read back a visit before saving it, a feature
    in a search only when the user clearly names it, Hindi replies in Devanagari even when
    speech-to-text wrote the user's Hindi in Bengali or Telugu script, English for an English
    message) and today's date, so "Saturday ko" becomes an exact date. Its challan rules: one vehicle,
    licence or challan number per check, never ask for the licence number, say a licence number
    only by its last 4 characters, a number heard without its state code (UP, DL) is read back
    and asked for, never guessed, and no paying or contesting (the official e-challan website
    does that).
  - `screen.py` (Level 4): what the browser shows (`Screen`: the page, from "home" on; the
    search behind the results, with its limits, `sort_by` and `page_number`; how many it found;
    the results in on-screen order; the open listing, compare, shortlist, and the pages seen
    before, for "go back") and `apply_change`, which changes it. Only a new page is added to
    that history. Before each user message, a note of the screen goes into the chat, so
    "pehli wali" means the first listing on screen, even after a manual re-sort (FR-9). The
    note shows the search's limits in `search_listings`' own words, so "kam chali hui pehle"
    or "aur dikhao" is the same search with `sort_by` or the next `page_number`.
  - The screen changes: `search_listings` shows its results, `compare_listings` opens the
    compare page, and `update_ui` opens a listing, changes the shortlist, goes to a page or
    goes back. The tools send each change to `send_to_screen`, a function the caller puts in
    the graph's config. `run_turn` in `graph.py` collects the changes and applies them after
    the turn. The config also holds the screen, so `update_ui` can refuse "go back" when
    there is no page before (the LLM ignored a prompt rule for that and said it went back).
  - `server.py` (Level 4): `POST /chat` for the web app. It takes the user's words and the
    screen, calls `run_turn`, and returns the reply and the new screen. Each session's chat is
    kept in memory. Run: `uv run uvicorn agent.server:app --port 8001` (see `web/README.md`).
    Level 5: `POST /voice-token` gives the browser a LiveKit pass for one room only, the one
    named after its session ID (a UUID, checked).
  - In the terminal, without the web app: `uv run uvicorn api.main:app`, then
    `uv run python -m agent.graph`. It prints each tool call, the start of each result, the
    screen when it changes and the time of each turn.
- **Week 4 (Level 5):** the same agent inside LiveKit Agents, by voice.
  - `speech.py`: Deepgram speech-to-text (Nova-3, "multi", `KEY_TERMS`) and the voices, with
    the settings our tests picked: Speechify, and Gemini TTS as the backup. `TTS_PROVIDERS` in
    `.env` sets the order, and LiveKit's `FallbackAdapter` lets the next voice speak when one
    fails. Gemini needs API version `v1beta`, which `make_gemini` sets. Gemini's TTS does not
    stream, so LiveKit asks it once per sentence, and our tier allows 100 requests a day (about
    5 demo chats). That is why Speechify speaks first (since 13 Dec).
  - `voice.py`: the LiveKit session. Silero VAD (on this computer) hears when you speak. After
    `min_delay` seconds of silence your turn ends, and your voice stops the agent's speech, once
    Deepgram has heard a word (so a cough or a door does not). In the web app, Krisp voice
    isolation (`make_noise_filter` in `speech.py`) first removes a TV, people nearby and noise
    from your mic: Silero hears speech at any loudness, so without it a far TV kept your turn
    from ending. It uses LiveKit Cloud's minutes (100 free a month); in console mode it is off.
    `CarAgent.llm_node` runs our graph for each turn and passes on only the LLM's words, as they
    come. LiveKit's LangChain plugin is not used: it sends the graph only the words of the chat
    (the tool results are lost), and it would speak the tools' JSON too. `CarAgent` keeps the
    whole chat and the screen, like `server.py`. The room name is the session ID. In the web
    app the screen goes both ways over LiveKit RPC: `connect_page` takes the page's screen when
    the agent joins, `set_screen` takes each click or sort, and `Page.show` sends each change
    the tools make at once, in order (the tools run in a worker thread, so it hands the RPC to
    LiveKit's event loop). Preemptive
    generation is off, so a half sentence never runs a tool; `record=False`, so no audio is
    uploaded.
  - Run (the API must run too): `uv run python -m agent.voice console`, then talk through this
    computer's mic and speakers. With headphones, the agent does not hear itself. For the web
    app, `uv run python -m agent.voice dev` joins LiveKit Cloud and waits for visitors. Each turn is logged: your words, screen changes, the reply,
    and the times (`time:` lines): how soon the agent spoke after you stopped, the graph's
    first words, the voice's first audio. Vehicle, licence, challan and phone numbers are
    hidden in these lines (`mask_text`). Checks with a fake LLM:
    `uv run pytest evals/test_voice.py`.
- **Week 5 (Level 6):** tracing and guardrails, for the typed and the spoken turn alike.
  - `tracing.py`: every turn goes to Langfuse (keys in `.env`; open `LANGFUSE_BASE_URL`):
    one trace per turn, with each LLM call, tool call, time, tokens and cost, and the chat's
    turns together under Sessions (the session ID). Tagged "typed" or "voice". `mask` hides
    vehicle, licence, challan, Aadhaar and phone numbers and emails before anything is sent;
    listing IDs, prices, km and dates stay. Without the keys nothing is traced; tests turn it
    off (`evals/conftest.py`). Langfuse prices gpt-6-luna by itself: a turn costs about
    $0.0003. To read traces by script, use `GET /api/public/v2/observations` (Langfuse Cloud
    removed `/api/public/traces` on 16 Nov 2026).
  - Guardrails: each API call is tried once more when it fails (`call_api` in `tools.py`); a
    second failure goes to the LLM as the tool's error, so it says sorry and the turn does not
    crash (`tool_error` in `graph.py`). After `MAX_TOOL_CALLS` (8) in one turn, the LLM must
    answer with what it has (`answer_now`, tools off). A message over `MAX_MESSAGE_CHARS`
    (1,000) gets a fixed reply without an LLM call, and only a note of it stays in the chat;
    the web page's input stops at 1,000 too. Letters of another Indian script (Bengali to
    Malayalam) are dropped from every reply, as the LLM now and then slips in a Kannada or
    Gujarati word (`without_other_scripts`). Checks with a fake LLM:
    `uv run pytest evals/test_guardrails.py`.
