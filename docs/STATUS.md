# Status

Updated 6 Dec 2026. Update this file at the end of every work session.

**Where we are:** all week-1 work and Level 2 are done before week 1 starts (the build runs
7 Dec 2026 to 17 Jan 2027). The stack is chosen: OpenAI `gpt-6-luna` (LLM), Deepgram
(speech-to-text), Speechify with Gemini as the backup (text-to-speech). Level 3 has started:
Level 3 is done: the API (with the user's own km and owner filters) and the typed LangGraph
agent that calls it. Next is Level 4: the web app, `update_ui` and `request_visit`.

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
- This session's chat is saved in `notes/chats/2026-12-06-ea4abcf0.md`.

## Next: the user

- [ ] Listen to `speechify_*.mp3` and `gemini_*.wav` in `evals/tts_samples/`: are "4 लाख",
  "listing 777" and "2.2 लाख" spoken right?
- [ ] Finish the 17-turn test chat in the web app (half was typed on 6 Dec). The turns and
  their expected results are in `notes/chats/2026-12-06-ea4abcf0.md`. Turns 8 (seats, which has
  no filter) and 17 (a visit before `request_visit` exists) are the likely failures.

## Next: Claude

- [ ] Maybe: a script in `evals/` that types the core-check chats to the agent and checks its
  tool calls (week 5 needs it anyway).
- [ ] Level 4 (week 3): the web app, `update_ui` and `request_visit`. "Pehli wali" must follow
  the screen's order after a manual re-sort (FR-9).
- [ ] Week 4: LiveKit's LangChain plugin passes the chat to the graph each turn, probably
  without our tool results. Check it: the agent must still know the last search's listing IDs.
  Try reasoning effort "low" for speed, and test the feature pick again with it. The agent
  imports `api/` types, so its machine also needs `DATABASE_URL` set (or move the types).
- [ ] Week 4: in LiveKit, build the TTS from `TTS_PROVIDERS` in the same order (LiveKit's
  Speechify and Google plugins, and its fallback adapter); check the Google plugin takes
  `gemini-3.8-flash-lite-tts` with `hi-in-csagent-10`; measure Deepgram's streaming speed; test
  clip01 ("4 lakh") again.

## Open decisions

- By week 6: hosting the web app and API. The plan says Google Cloud Run, which needs a Google
  Cloud account with billing. A VPS is the other option.
