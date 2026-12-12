# Status

Updated 12 Dec 2026. Update this file at the end of every work session.

**Where we are:** all week-1 work and Level 2 are done before week 1 starts (the build runs
7 Dec 2026 to 17 Jan 2027). The stack is chosen: OpenAI `gpt-6-luna` (LLM), Deepgram
(speech-to-text), Speechify with Gemini as the backup (text-to-speech). Level 3 is done: the
API (with the user's own km and owner filters) and the typed LangGraph agent that calls it.
Search also takes a carmaker, model and features (committed). Level 4's three parts are built
and committed: (1) the screen state and `update_ui`, (2) the web app, (3) `request_visit`.
"Go back" is done (the user wrote it on 12 Dec; Claude made the review fixes at the user's
request). The 17-turn test chat in the web app passed (12 Dec). The Level 4 answers in
`LEARNING.md` are written (Claude, at the user's request, 12 Dec). Left for Level 4: "What I
broke on purpose", the user's own.

## Done

- Project scaffold and `scripts/check_setup.py`
- Level 1: the terminal chatbot (`agent/chat.py`) and its LEARNING.md answers
- Data: `data/load_raw.py` and `data/build_tables.py`, the Delhi NCR demo subset, and the test
  data in `evals/core/core_checks.md`
- Plan doc: Delhi instead of Lucknow, and "up to 5 listings"
- Data exercises (the user): the demo-story SQL query, the CNG rule and the listing 24
  feature check
- Voice clips: 7 clips from 3 speakers, tested with `evals/check_stt.py`
- LiveKit Cloud keys are in `.env`
- Decided: LiveKit Cloud for now (a local server maybe later).
- Decided: `check_feature` answers feature questions only; spec questions (mileage, seats) are
  answered from `get_listing`.
- Two names for one feature: `ALSO_HAS` in `data/build_tables.py` (tables rebuilt, demo checks
  unchanged). "ESC hai?" now gives "yes" for the 58 demo listings that list only "Vehicle
  Stability Control System", for example 1681.
- Level 2: first with synonyms (the user wrote about 190, English and Hindi; "AC hai?" changed
  from "not in our data" to "yes"). Synonyms never end, so now an LLM picks the feature names
  and the database answers (`api/check_feature.py`). The synonyms became test cases:
  `evals/feature_words.txt`, run with `evals/check_features.py`.
- Decided 6 Dec, LLM: OpenAI `gpt-6-luna` (the user's OpenAI credit) for the feature pick, the
  chatbot and the agent. Gemini's free tier allowed only 20 requests a day. On 194 feature test
  cases, effort "medium" got 193 right ("low" 179, "none" 177), about 1.7 s a call, $0.04 for
  all 194. `agent/chat.py` runs on it through LangChain's `ChatOpenAI` (Responses API).
- Decided 6 Dec, speech-to-text: Deepgram Nova-3 in "multi" mode with key terms. It got all 7
  clips right; Groq Whisper wrote "4,020" for "4 lakh", so Groq was removed (code, package,
  keys). Results in `evals/voice_clips/README.md`.
- Decided 6 Dec, text-to-speech: Speechify first (`simba-3.5`, Hindi voice `ishita`; free
  credits, and Gemini's price doubles on 1 Jan 2027), Gemini 3.8 Flash-Lite TTS (voice
  `hi-in-csagent-10`, Google AI credits) as the backup. `TTS_PROVIDERS` in `.env` sets the
  order; one name tests a provider alone. The text must be Devanagari with English car words:
  Roman Hinglish could not be understood with any service in the listening test, and
  Deepgram's Hindi voices did not sound good. `evals/check_tts.py` (from the user's code)
  follows the order: tested with a wrong Speechify key, Gemini spoke all 3 sentences. Real runs
  of each alone: Speechify first audio after 0.4-1.3 s, Gemini after 0.8-1.0 s, both at a
  normal pace. Gemini's temperature is `GEMINI_TTS_TEMPERATURE` in `.env` (1, as in AI Studio).
- `.env`, `.env.example`, `check_setup.py` (OpenAI, Deepgram, Speechify voice and model, Gemini
  TTS, database: all pass), `pyproject.toml`, README, `agent/README.md` and the plan doc match
  this stack.

- Level 3, the API (`api/`, run with `uv run uvicorn api.main:app --reload`, try it at
  `/docs`): `search_listings` (`GET /listings`), `get_listing` (`GET /listings/{id}`) and
  `compare_listings` (`GET /compare`). Each tool is a plain function in its own file, and
  `api/main.py` makes the endpoints. 22 checks in `evals/test_api.py` pass
  (`uv run pytest evals/test_api.py`). `api/db.py` holds the one database engine, which
  `check_feature.py` now uses too. Added `fastapi` and `uvicorn`.
- Decided 6 Dec, Level 3: search covers only the demo subset; `get_listing` and
  `compare_listings` take any listing ID, like `check_feature`. The city is required and must be
  one of the four names in the data; the schema tells the LLM "Delhi" means New Delhi and
  "Gurugram" means Gurgaon. An unknown limit is a 422 error, never ignored (FR-7). Search
  returns `total_found` and the 5 cheapest (ties by listing ID). Compare gives side-by-side rows,
  `features_not_in_all` and `notes` ("our data shows the same features", or "no feature list
  for listing 171").
- Level 3, the user (without AI): two new limits in `search_listings`, max km and max owners.
  The demo story (New Delhi, CNG, Hatchback, up to 400000, up to 70,000 km) now gives 777, 561,
  24, 848, 828; with at most 1 owner, 848 drops out. The Level 3 answers are in `LEARNING.md`.
- After review: the limits are named `max_km` (must be above 0) and `max_owners` (at least 1),
  because the LLM reads the name. `city`, `fuel` and `body_type` take one value or more ("CNG
  ya petrol", "Delhi ya Noida"); the condition is `fuel = ANY(:fuel)`, since an OR without
  brackets found 21,695 cars from every city. `transmission` stays one value: both values mean
  no limit. The city list holds only the cities the user named (FR-8). The demo-story check is
  in `evals/test_api.py`.
- Level 3, the agent: `agent/tools.py` (the four tools call the API over HTTP, `API_URL` in
  `.env`, default `http://127.0.0.1:8000`) and `agent/graph.py` (LangGraph: an `llm` node and a
  `tools` node; run with `uv run python -m agent.graph` while the API runs). `check_feature` got
  its endpoint, `GET /listings/{id}/features`; `FeatureName` (the 165 names as a type, now in
  `api/names.py`) is used by the endpoint and the tool schemas. Added `langgraph`.
- Tested 6 Dec by typing (gpt-6-luna, effort "medium"): the demo search gave 777, 561, 24, 848,
  828; "pehli wali" was 777; sunroof was "not in our data"; "doosri aur teesri" compared 561 and
  24; no city made it ask; "चार नहीं, पाँच लाख" searched again with 500000; no match offered a
  higher budget or a nearby city without searching; condition and price, EMI, Aadhaar and
  cricket were all handled as the plan says. Turns took 2.3-9.8 s (a search turn is 2 LLM calls).
- Decided 6 Dec: the reply is one text, Devanagari with English car words and numbers, both
  spoken and shown on screen. English messages get English replies.
- `LEARNING.md` has the Level 3 answers, with the agent loop.
- Three more search limits (the user's request, 6 Dec): `carmaker` ("sirf Audi"), `model`
  ("Swift" is `Maruti Swift`) and `features` ("ABS aur sunroof wali"). Each takes only names
  from our data: `api/names.py` reads `data/feature_names.txt`, `carmaker_names.txt` (42) and
  `model_names.txt` (374), which `data/build_tables.py` now writes. `features` is a WHERE
  condition (`all_features ?& :features`), so every car found has all of them, never only some
  of the 5 shown. 26 checks in `evals/test_api.py` pass. Tested typed: "Delhi mein ABS aur
  sunroof wali car" found 36 (cheapest 35266, Honda City, ₹3.47 lakh); "only audi car!" asked
  for the city; "Noida mein Swift, 5 lakh tak" found 4.
- Folders: test files and their output live in `evals/` (`feature_words.txt`, `tts_samples/`);
  `data/` holds only what the app reads; `notes/` holds private notes and saved chats.
- The Level 3 chat is saved in `notes/chats/2026-12-06-ea4abcf0.md`, and the Level 4 chat
  (6 to 12 Dec) in `notes/chats/2026-12-06-3c205162.md`.
- Level 4, part 1 (6 Dec): `agent/screen.py` (the screen: page, results in on-screen order,
  sort, open listing, compare, shortlist) and the `update_ui` tool (open a listing, add to or
  remove from the shortlist, go to a page). `search_listings` shows its results and
  `compare_listings` opens the compare page by themselves, which saves an LLM call (the plan's
  `update_ui` row says so too, the user agreed on 6 Dec). Tools send
  changes through `send_to_screen` in the graph's config; `run_turn` in `agent/graph.py`
  applies them after the turn, with tools run one at a time so the order holds. Checks:
  `evals/test_screen.py` (5 pass).
- Decided 6 Dec: the browser owns the screen and sends it with every message. A note of the
  screen goes into the chat just before each user message. With the note only in the system
  prompt, "pehli wali" after a re-sort by km stayed 777 (the chat said so a turn earlier); with
  the note before the message, it was 24 (35,000 km), as core check 2 expects. Tested typed:
  search, "pehli wali shortlist kar do" (777), re-sort, "pehli wali kitne km chali?" (24),
  "pehli wali dikhao" (opened 24). Turns took 4.9-7.0 s.
- Level 4, part 2 (6 Dec): the web app in plain HTML and JavaScript, no Node.js (the user's
  choice): `web/index.html`, `app.js`, `style.css`, served by the API at
  http://127.0.0.1:8000. Pages: results (numbered cards, sort by price, km or year), listing,
  compare and shortlist, plus a shortlist box and the chat on every page, and the demo banner.
  `agent/server.py` has `POST /chat` (port 8001): the words and the screen in, the reply and the
  new screen out; chats are kept in memory per session. Run steps in `web/README.md`.
- Tested 6 Dec in Chrome (Playwright, a throwaway script): the demo search showed 777, 561, 24,
  848, 828; "pehli wali shortlist kar do" put 777 in the box; a manual sort by km gave 24
  first, and "pehli wali kitne km chali?" answered 24, 35,000 km (core check 2); "pehli do
  compare karo" opened the compare page for 24 and 777; no browser errors. Turns took 4.8-8.5 s.
  One reply came in Roman Hinglish, not Devanagari ("Pehli listing, 24 ... chali hai").
- Fixed 6 Dec: the user opened the page from VS Code Live Server (port 5500); the chat worked,
  but card data asked port 5500 and got a 404. `app.js` now uses full addresses (`API_URL`,
  `AGENT_URL`), and the API allows pages from any local port (CORS, GET only). Checked from
  5500, `127.0.0.1:8000` and `localhost:8000`.
- Level 4, part 3 (6 Dec): `request_visit`. Table `visit_requests` in `data/schema.sql` (made
  with `IF NOT EXISTS`, so a rebuild keeps it; `UNIQUE (session_id, listing_id, visit_date)`),
  `api/request_visit.py` and `POST /visits`, the agent tool (the session ID comes from the
  config), today's date in the system prompt, and the visit rules: read back, ask, save only
  after a yes, say "Demo request saved". The city comes from the listing, not the chat; the
  contact is a fixed demo text. 28 checks in `evals/test_api.py` pass (core check 9 too).
- Tested 6 Dec, typed: after the demo search, "pehli wali Saturday ko dekhne jaana hai" read back
  listing 777, New Delhi, Saturday 12 December 2026 and asked first (core check 8); "haan" saved
  request 3 ("Demo request saved"); "ek baar phir se save kar do" got request 3 again, one row
  (core check 9). The last reply said "पहले से save है", not "Demo request saved", and had one
  Gujarati word in it ("બીજી").
- Decided 6 Dec (the user agreed): a visit is saved only after the user says yes to the
  read-back. The demo story now has 8 steps: step 7 reads back and asks, step 8 ("Haan.")
  saves. Updated in the plan (demo story, FR-18) and in core checks 1 and 8.

## Next: the user

- [ ] Listen to `speechify_*.mp3` and `gemini_*.wav` in `evals/tts_samples/`: are "4 लाख",
  "listing 777" and "2.2 लाख" spoken right?
- [x] Restart the API (`uv run uvicorn api.main:app`), start `agent.server` on port 8001, and
  try the web app at http://127.0.0.1:8000 (steps in `web/README.md`).
- [x] The 17-turn test chat in the web app (12 Dec, all 17 turns from the start): 17 of 17
  pass. The turns are in `notes/chats/2026-12-06-ea4abcf0.md`; their expected search results
  still match the database. Turns 8-11 went another way than that plan: "7 seater" has no
  filter, so the agent searched without a body type, checked seats with `get_listing` and
  asked "MUV/SUV में खोजूँ?" three times. In Gurgaon it found the 7 seater 16824 (Mahindra TUV
  300, ₹5.1 lakh). So in turn 17, "pehli wali" was 8974, the first card on screen: the agent
  read back 8974, Gurgaon, Saturday 19 December 2026, asked, and saved nothing. Every Hindi
  reply was Devanagari. Turns took 3.7-19.5 s. Not fixed yet (the user decides):
  - "7 seater": a prompt rule could search MUV and SUV at once, or ask once before searching.
    Turns 8-10 took 10.7-19.5 s.
  - Turn 6's compare did not name ABS and EBD (only in 3514's list), and the reply was about
    60 words, long for voice.
  - Turn 12 did not really answer "km driven or make year, what matters more".
- [x] The "go back" action (without AI, 12 Dec): `history` in `Screen`, `go_back` in
  `apply_change`, the browser adds to `history` on clicks, and `test_go_back`. 6 screen tests
  pass. Tested with the agent: "wapas jao" on listing 777 went back to results.
- [x] Go back, fixes from the review (Claude, at the user's request, 12 Dec): `go_to` in
  `screen.py` and `goTo` in `app.js` add a page to `history` only when the page changes (listing
  777, then 561, then back now goes to the results); the screen note says "Back goes to"; and
  `update_ui` gets the screen in the config and refuses `go_back` with no page before. A prompt
  rule alone did not work: the agent still called `go_back` and said "आप पिछले पेज पर आ गए".
  Now it says "पीछे जाने के लिए कोई पिछला पेज नहीं है". 8 screen tests, 36 in all, pass; Chrome
  tab clicks checked. The plan's `update_ui` row lists "go back".
- [x] Restart `agent.server` (port 8001), so it runs the go-back fixes (12 Dec).
- [ ] Level 4: break one thing on purpose, fix it without AI, and write it in `LEARNING.md`.

## Next: Claude

- [ ] Maybe: a script in `evals/` that types the core-check chats to the agent and checks its
  tool calls (week 5 needs it anyway).
- [ ] Week 4 (voice): replies must be Devanagari for the TTS; one typed reply was Roman, and one
  had a Gujarati word. Add a check for the script to the week-5 tests. Replies also have
  slashes ("MUV/SUV", "mileage/boot") and long dashes (—): check how the TTS reads them.
- [ ] Week 4: LiveKit gives each room an ID; pass it to `run_turn` as the session ID.
- [ ] Week 4: LiveKit's LangChain plugin passes the chat to the graph each turn, probably
  without our tool results. Check it: the agent must still know the last search's listing IDs.
  Try reasoning effort "low" for speed, and test the feature pick again with it. The agent
  imports `api/` types, so its machine also needs `DATABASE_URL` set (or move the types).
  The screen notes are SystemMessages inside the chat: check the plugin keeps them. Send each
  screen change to the browser at once (RPC), not after the turn, for FR-12's 1 second.
- [ ] Week 4: in LiveKit, build the TTS from `TTS_PROVIDERS` in the same order (LiveKit's
  Speechify and Google plugins, and its fallback adapter); check the Google plugin takes
  `gemini-3.8-flash-lite-tts` with `hi-in-csagent-10`; measure Deepgram's streaming speed; test
  clip01 ("4 lakh") again.

## Open decisions

- By week 6: hosting the web app and API. The plan says Google Cloud Run, which needs a Google
  Cloud account with billing. A VPS is the other option.
