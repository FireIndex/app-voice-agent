# Status

Updated 13 Dec 2026. Update this file at the end of every work session.

**Where we are:** all week-1 work and Level 2 are done before week 1 starts (the build runs
7 Dec 2026 to 17 Jan 2027). The stack is chosen: OpenAI `gpt-6-luna` (LLM), Deepgram
(speech-to-text), Speechify with Gemini TTS as the backup (text-to-speech, since 13 Dec). Level 3 is done: the
API (with the user's own km and owner filters) and the typed LangGraph agent that calls it.
Search also takes a carmaker, model and features (committed). Level 4's three parts are built
and committed: (1) the screen state and `update_ui`, (2) the web app, (3) `request_visit`.
"Go back" is done (the user wrote it on 12 Dec; Claude made the review fixes at the user's
request). The 17-turn test chat in the web app passed (12 Dec). The Level 4 answers in
`LEARNING.md` are written (Claude, at the user's request, 12 Dec), and "What I broke on
purpose" too (Claude, at the user's request, 13 Dec). Level 5 (voice): the user agreed to the 6-step plan on
12 Dec (below, "Next: Claude"). Steps 1-5 are built and committed (12 Dec): `agent/voice.py`
runs our graph in LiveKit (console tests by the user passed), the web app talks ("Talk", the
consent note) and the screen goes both ways over LiveKit RPC (checked with a fake agent). Also on
12-13 Dec, at the user's request, the web app got a new look (a header, a full-width home page,
a floating chat, drawn car pictures), 24 cars a page and a sort over every match (committed as
af6b3b6). On 13 Dec the challan check went live (the user asked): a demo table, `POST
/challans`, the agent's `check_challans` tool and a challans page; insurance shows as "coming
soon" (below). Also on 13 Dec (the user said yes), steps 4-6 by voice in the web app, with the
real agent and a fake mic: core check 2 and a visit row with the room name passed, and the demo
story passed steps 1-7 (step 8's "हाँ" was misheard, so the agent asked again). The 10 core
checks now run typed by script (`evals/check_core.py`): 10 of 10 pass. Later on 13 Dec: Krisp
voice isolation against background voices and noise, and the demo plate is now UP14X8705. Since
13 Dec the user does no more "without AI" tasks. Level 6 (13 Dec): tracing in Langfuse with
private numbers masked, and the guardrails (retry, tool-call limit, long messages); the daily
limit and the user's own voice test wait (the user, 13 Dec).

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
- Decided 12 Dec (the user agreed), Level 5: our own `llm_node` runs the graph, not LiveKit's
  LangChain plugin. The plugin sends the graph only the words of LiveKit's chat (tool results
  are lost), its stream also carries the tools' JSON (a fake-LLM test showed it), which it would
  speak, and its config is fixed for the whole session. Plan doc updated. The user's turn ends
  by VAD (Silero) plus `min_delay`, not LiveKit's turn-detector model (in dev mode it runs in
  LiveKit's cloud; Hindi support not checked).
- Level 5, step 1 (12 Dec): `livekit-agents` 1.9.2 with the Deepgram, Speechify and Silero
  plugins. `agent/speech.py` (STT and TTS settings; `KEY_TERMS` moved here, so
  `evals/check_stt.py` now runs with `uv run python -m evals.check_stt`). `agent/voice.py`:
  `CarAgent.llm_node` runs the graph and yields only the `llm` node's words; the chat and the
  screen live in `CarAgent`; the room name is the session ID. A turn stopped by the user is not
  saved, and its words go with the next turn. `turn_start` in `agent/graph.py` builds the
  input and config for both the typed and the spoken turn. Off by default in LiveKit, set here:
  preemptive generation off (a half sentence must not run a tool), `record=False` (no audio
  uploaded; on by default), interruption by VAD (in dev mode LiveKit's default is a cloud
  model). `GraphLLM` is a stand-in: LiveKit answers a turn only when the session has an LLM.
  2 checks in `evals/test_voice.py` (fake LLM); 38 in all pass. With the filter removed, the
  first check fails: the agent would say "OK" (update_ui's result).
- Tested 12 Dec with the real LLM, typed into `llm_node` (no voice): the demo search gave 777,
  561, 24, 848, 828 on the screen, in 75 pieces; then "pehli wali kitne saal purani hai" called
  `get_listing` for 777 (2014, 1 owner), so the tool results carry over. First words after
  4.8 s (search) and 5.8 s; whole turns 6.2 s and 7.0 s. The plan's target is 1.5 s to the
  first audio, so step 3 must cut this. One reply had a stray Roman word ("Aamma").
- Fixed 12 Dec: the user's first `console` run crashed in `speechify.TTS()`
  (`'SpeechifyEnvironment' object has no attribute 'value'`). LiveKit's Speechify plugin 1.9.2
  is written for the Speechify SDK 4 (it says `>=4.0.0`), but we had 5.0.0, which changed
  `SpeechifyEnvironment` and dropped `base_url`. `speechify-api` is now `>=4.0.0,<5`; SDK 4 has
  the same server and the calls `evals/check_tts.py` uses. Checked without network: the STT,
  the TTS and the session with our turn settings build; 38 checks pass.
- The user's second `console` run (12 Dec): Deepgram heard the user ("मैं क्या बोल रहा हूं?",
  transcript delays 0.07 s and 1.25 s), and the graph wrote a Devanagari reply about 2.4 s after
  the turn ended. No voice: Speechify answered every call with 402 `spend_cap_exceeded` ("This
  API key has reached its monthly spend cap ... resets on Jan 1"), and after 3 failures LiveKit
  closed the session. The turn whose voice failed was stopped, so its words went with the next
  turn, as designed.
- Level 5, step 2, part 1 (12 Dec): `make_tts` builds the voices in `TTS_PROVIDERS` order and
  wraps them in LiveKit's `FallbackAdapter`. Added `livekit-plugins-google`. Its Gemini client
  asked API version v1 (google-genai's new default) and got 400 "Unknown name speechConfig";
  `make_gemini` now sets `GOOGLE_GENAI_API_VERSION=v1beta`. Tested with a wrong Speechify key:
  Speechify 401, then Gemini spoke the sentence, first audio after 1.5 s, saved as
  `evals/tts_samples/fallback_gemini.wav`. The plugin has no temperature option, so
  `GEMINI_TTS_TEMPERATURE` is now used only by `evals/check_tts.py`.
- Tested 12 Dec by voice (the user, `console`, `TTS_PROVIDERS=gemini`, about 7 minutes): the
  whole chain works. "Delhi, 4 lakh, CNG hatchback" (no km limit said) showed 131, 259, 777,
  167, 885 (12 found); "pehli wali kitne km" gave 131, 89,558 km; "pehli aur doosri compare"
  opened compare 131 and 259; "wapas jao" went back to results; speaking over the agent stopped
  it (FR-5). The visit: it read back 131, New Delhi and asked "aaj, Saturday 12 December?",
  took "aaj nahi, agle Saturday" as 19 December, did not save on a misheard "Kalian", and saved
  after "Yes." (request 18, session `console`, checked in the table). A second "go back" was
  refused (no page before).
  Problems: (1) Deepgram "multi" sometimes picked another language: Indonesian ("Kalian",
  "tiga tiga") and Telugu script ("నై Indian army సెలె"); the agent then replied in Telugu.
  Deepgram has `language_hint` (Nova-3 "multi" only) to lean towards Hindi and English, not
  tried yet. (2) With `min_delay` 0.5 the turn ended at short pauses: "दिल्ली में चार लाख तक
  की CNG" | "hatchback दिखाओ"; our rule joined the words, but each cut starts an LLM call that
  is thrown away. This is the user's setting to tune. (3) Speed, from the end of speech to the
  first audio: 4.7-6.1 s with a tool (search, `get_listing`, compare, go back), about 3.1 s
  without. In the `get_listing` turn: 0.6 s wait, 4.1 s for the LLM calls and the API, 1.2 s
  for Gemini's first audio. (4) Off-topic questions (Prime Minister, army size) got one-line
  answers with numbers from the LLM's memory, as the prompt allows. (5) When the user cuts in,
  LiveKit keeps only the words spoken, but our chat keeps the whole reply. (6) Every console
  run has the session `console`.
- The user, 12 Dec: Gemini's voice sounded good. Speechify has more credits now. The user wants
  faster replies and no wasted LLM calls.
- Level 5, step 2, part 2 (12 Dec): `make_stt` sends `language_hint=["hi", "en"]`. New
  `evals/check_stt_stream.py` streams the clips live through `make_stt` (about $0.007): all 7
  right, every part named Hindi, the last words within about 0.5 s of the end of speech.
- The wasted LLM calls (3 in the voice test) came from late words, not pauses: the user stopped
  at 57.39 s, LiveKit ended the turn by VAD at 57.82 s, and "hatchback दिखाओ" arrived at
  58.70 s. LiveKit itself warns about this and suggests a larger `min_delay`. Other ways:
  `turn_detection="stt"` (wait for Deepgram's end of speech; no cut turns, but each turn waits
  for the words, live 0.07-1.35 s, about 0.45 s typical), or Deepgram Flux (`stt_v2`, with its
  own end of turn; Hindi not checked). The hint may also make the words come sooner: check in
  the next voice test before changing anything.
- Speed, typed into the graph (12 Dec, 2 turns per effort, noisy): first words of the search
  turn 7.4 s on "medium", 2.7 s "low", 2.4 s "none"; of "pehli wali kitne saal" 3.7, 3.4 and
  2.8 s. Reasoning tokens were only 0-41 even on "medium". `evals/check_features.py` tests
  `pick_features` in the API, not the agent's own pick of feature names (the `check_feature`
  tool), so a lower effort for the agent needs its own check.
- Level 5, step 3, part 1 (12 Dec): on a tool call with no words yet, `llm_node` yields "एक पल
  रुकिए। " (or "One moment. ") and a `FlushSentinel`, because LiveKit's sentence tokenizer holds
  back sentences under 20 characters. A `conversation_item_added` handler logs `time:` lines
  (how soon the agent spoke after the user stopped, the graph's first words, the voice's first
  audio). 3 checks in `evals/test_voice.py`, 39 in all, pass.
- Fixed 12 Dec: the user's next run logged "failed to emit event conversation_item_added"
  (`'AgentHandoff' object has no attribute 'metrics'`): LiveKit also adds a handoff item when
  the session starts. The time log is now the class `TurnTimes` in `agent/voice.py`, which skips
  every item that is not a `ChatMessage`; `test_turn_times` checks it (it fails without the
  skip). 40 checks pass.
- The agent's own feature pick (12 Dec, the user agreed): new `evals/check_agent_features.py`
  runs the 194 cases of `feature_words.txt` through the agent's first LLM call (real system
  prompt, tools, listing 777 open), 4 calls at a time. "medium" 190 of 194, "low" 179; median
  1.9 s and 1.8 s a call, so the effort hardly changes the speed (the earlier 7.4 vs 2.7 s was
  noise). "low" missed mostly Devanagari words ("नेविगेशन", "क्रूज", "ईएसपी"), which is how
  Deepgram writes them. Both missed the trap "seat heater hai?" (picked Heater); "medium" also
  picked "Heated Wing Mirror" for "heated seats?" and added "Audio System Remote Control" to
  steering controls. About 7,100 tokens in a call, nearly all cached: at most $0.28 for both
  runs, less with the cache. `make_llm(effort)` in `agent/graph.py` builds the LLM; the agent
  stays on "medium". `read_cases` in `evals/check_features.py` reads the cases for both tests.
- Voice test 3 (the user, 12 Dec, about 3 minutes): no wrong language ("Yes. Yes." came as
  English). On tool turns the first audio (the wait words) came 3.1-3.2 s after the user
  stopped: 0.6 s turn end, 0.9-1.2 s to the wait words, 0.6-1.5 s voice; before it was
  4.7-6.1 s. Still 2 cut turns of 7 ("पहली वाली कितने kilometer" | "चली है?", "पहली वाली
  course" | "select कर लो"); in the first, the cut turn had already said "एक पल रुकिए", so the
  user heard it twice. "शनिवार को" said on Saturday 12 Dec: the agent read back "Saturday,
  12 December 2026" (last time it asked "today or next?"), the user said "Yes. Yes.", and
  request 27 was saved for today. That read-back was heard 7.6 s late: the agent paused 3 times
  on noise ("resumed false interrupted speech"). The user asked what "wait a moment" is.
- Voice test 4 (the user, 12 Dec, about 8 minutes, Gemini voice, 26 turns): search, "pehli
  wali", compare of 3, "Mercury nahi, Mercedes" (14 found, cheapest 8082), specs (272 bhp,
  3,498 cc), "airbags kitne" ("not in our data"), a visit (request 34: 8082, New Delhi,
  12 Dec, checked in the table) and cutting in all worked. Agent spoke after the user stopped:
  3.2-8.1 s, median about 5.4 s. The graph's first words: 1.3-2.4 s without a tool, 3.2-5.4 s
  with one; Gemini's first audio 0.6-1.4 s. The slowest turns (7-8 s) had "resumed false
  interrupted speech": the agent paused on noise, likely its own voice from the laptop
  speakers. Still 5 cut turns; most were late words (the second sentence's words 1-1.5 s after
  the speech ended), one a real 2.7 s pause. Found: (1) a new search ran with no budget
  (Luxury, Mercedes): FR-4 says no search without a city and a budget, but the prompt asks
  only for the city. (2) "शनिवार को" on a Saturday again saved today. (3) Kannada script once
  ("हां, ಕೊಡೋದು"), taken as yes after the read-back. (4) "इसे हटा दो": there is no way to
  cancel a demo request; the agent said so.
- FR-4, fixed 12 Dec (the user agreed): the prompt in `agent/graph.py` now says to search only
  when the chat has a city and a budget, to ask for the missing one first, and to keep the last
  city and budget until the user changes them. Typed check, 4 chats: "Delhi mein luxury car"
  and "Noida mein Swift" asked for the budget; after a 4 lakh search, "Mercedes ka batao"
  searched with 400000 and offered a higher budget; no city asked for the city. A prompt rule,
  not a code rule: if it slips, `max_price` could become required in `SearchFilters`.
- Level 5, step 4 (12 Dec, the user agreed): the browser talks. `POST /voice-token` in
  `agent/server.py` (a LiveKit pass for the room named after the session's UUID, 1 hour).
  `web/index.html`: a "Talk" button and a consent dialog (FR-21), `livekit-client` 2.26.3 from
  jsDelivr with an `integrity` hash. `web/app.js`: after "I agree" it joins the room, plays the
  agent's voice, shows both sides' words (topic `lk.transcription`), and sends typed text to
  the voice agent (`lk.chat`) while voice is on. 2 token checks in `evals/test_voice.py`, 41 in
  all, pass. Checked in Chrome (Playwright, fake mic, no voice agent, so nothing paid): consent
  first, "Not now" asks for no pass, "I agree" joins the room with the mic on, mute works, no
  errors. A fake agent in the room found a bug: LiveKit names the agent as the sender of the
  user's words too, so they showed as the bot's and ran together. Now `lk.transcribed_track_id`
  (the user's mic track, which the agent sets) tells them apart; checked again: right.
- Level 5, step 5 (12 Dec, the user asked): the screen over LiveKit RPC. `agent/voice.py`:
  `connect_page` (not in console mode) waits for the visitor, registers `set_screen` (each
  click or sort replaces the agent's screen) and asks the page for its screen (`get_screen`);
  `Page.show` sends each change the tools make (`show_screen`), from the graph's worker thread
  to LiveKit's event loop, in order (a lock). `web/app.js` answers `get_screen` and
  `show_screen` and sends `set_screen` after each click or sort. 2 more checks in
  `evals/test_voice.py` (screens in order, with the first RPC slower; a sort by km reaches the
  next turn's screen note: "1. listing 24"); without the lock the first fails. 43 pass. In
  Chrome with a fake agent (nothing paid): `get_screen` gave the page's screen, `show_screen`
  drew 5 cards in 0.11 s (FR-12: 1 s), a sort by km sent `[24, 777, 561, 848, 828]`, a
  shortlist click sent `[24]`, no errors. Not checked yet: the real agent in a real room
  (`connect_page`), and a visit row with the room name.
- Decided 12 Dec (the user): Gemini TTS first, Speechify the backup (`TTS_PROVIDERS=gemini,
  speechify`, already so in the user's `.env`). In the voice tests Speechify's voice sounded
  worse and it read our text less well. Changed in `.env.example`, the READMEs,
  `agent/speech.py`, `pyproject.toml` comments and the plan. Gemini's price doubles on 1 Jan 2027.
- Decided 12 Dec (the user): no wait words. Removed from `agent/voice.py`, its test and the
  README; the plan's risk table says so. Tool turns are silent again until the answer
  (4.7-6.1 s in voice test 2). 39 checks pass.
- Web app redesign (12 Dec, the user asked: a clean look like ElevenLabs or Sarvam, a floating
  chat like Copilot, more than 5 listings, sort by km and the like, car pictures, and a card
  platform that can later hold a challan check):
  - Search: 24 listings a page (`page_number`), and `sort_by` (`price`, `price_high`, `km`,
    `year`) sorts every match, not only the cars on screen. The LLM uses both ("kam chali hui
    pehle", "aur dikhao"): the screen note now shows the search's limits, and the prompt says
    to search again with them. `Screen` holds the search and `total_found`, starts on the new
    "home" page, and has no `sorted_by`. A manual sort or page change runs the search again in
    the API. `get_listing` also returns `model` and `variant`. 47 checks pass.
  - Web: numbered cards with a drawn car (`web/cars.js`: 6 shapes by body type, 8 paints by
    model; never the dataset's images), a floating chat with suggestion chips and typing dots,
    an orb that follows the voice agent's state (`lk.agent.state`), and a button that ends
    voice. Fonts from Google Fonts.
  - The user's review (13 Dec): the car pictures, the chat and the card grid are good; the
    left menu should be a header, the look more luxury, and the home page below the hero was
    weak. So: a sticky header (Home, Cars, Compare, "Challan check: soon", a shortlist button
    with the saved cars' pictures for FR-12, "Talk"), a full-width hero that fits the first
    screen, and below it the numbers with the carmakers moving past, browse by body type
    (counts from the API, a click searches all four cities without the agent), how a chat
    goes, a black luxury shelf (35 cars from Mercedes-Benz, BMW, Audi, ...; those makers get
    classic paints) and the challan card, then a footer. Big headings mix a bold sans with an
    italic serif (Instrument Serif). The chat starts folded, so the hero runs edge to edge.
    Checked in Chrome at 1440, 1024 and 390 px wide: no browser errors.
  - The design guide (the user asked, 13 Dec): `web/DESIGN.md` has the whole style (colours,
    type, spacing, every part, motion, small screens, rules, and how to add a page such as
    the challan check).
  - Fixed 13 Dec: on the user's phone (Safari, `http://192.168.2.129:5500/web`) only the header
    and footer showed, and the page did not scroll. `crypto.randomUUID` exists only on https
    and localhost pages, so `app.js` stopped at its first lines; also the API and agent
    addresses were fixed to 127.0.0.1, which on a phone is the phone. Now the session ID falls
    back to random bytes, both addresses use the page's own host, both servers allow home
    network addresses (CORS: 192.168, 10, 172.16-31; other sites stay blocked), "Talk" says
    voice needs https, and the CSS has Safari's `-webkit-` blur and fade. Phone steps in
    `web/README.md`. Checked in Chrome on a non-localhost address at phone size: the whole page
    draws and scrolls, no errors; before the fix it showed the same error as the phone.
  - Checked in Chrome (Playwright, the API on a test port, a fake chat): every page draws, no
    browser errors, also at phone width. The demo search sorted by km by hand gives 24 first
    (core check 2); New Delhi up to 4 lakh gives 73 cars on 4 pages. Two real typed turns
    (gpt-6-luna, about 6 calls): "Delhi mein 4 lakh tak ki gaadi dikhao" found 73 (8359
    first); "Kam chali hui pehle dikhao" searched again with `sort_by` km: 1699, 24, 777. Turns
    took 5.4-5.7 s.
  - Plan doc: FR-7 (24 a page, other orders), FR-13 (home), the tools table, and drawn car
    pictures instead of placeholders. Core checks 1 and 5 updated.
- Phone check (13 Dec): the user restarted the API and `agent.server` with `--host 0.0.0.0` at
  08:25, after the last code change. From 192.168.2.129 the page, `/listings` and the agent's
  CORS all answer. No firewall prompt will come: Windows already allows this uv Python (3.12.13,
  which `cpython-3.12-windows-x86_64-none` links to). But the Wi-Fi "IRONMAN 2" is marked
  Public and so is that rule, so on any public Wi-Fi these servers are open too. Better: mark the
  home Wi-Fi Private and allow Python on Private only. The user chose not to (13 Dec).
- Found 13 Dec: the user's `.env` had `TTS_PROVIDERS=speechify`, not `gemini,speechify` as
  decided on 12 Dec. The user chose Gemini first again, and `.env` now says `gemini,speechify`.
- Expected voice answers (13 Dec, from the API): the demo search sorted by km gives 24 (35,000
  km), 777, 561, 848, 828. "Saturday" said on Sunday 13 Dec is Saturday 19 December 2026. The
  newest visit row was request 55.
- Challan check, the table (13 Dec, the user asked): `challans` in `data/challans.sql` (not in
  `schema.sql`, so a listings rebuild never touches it; running it again resets the demo rows).
  One row per challan, with the vehicle, licence and challan number, so a lookup can use any of
  them. The user first had an application number; it meant the challan number, so it was
  removed. Demo rows: bike UP14X8704 with 2 challans (no helmet, ₹1,000, pending, challan
  UP1400000000001; over speeding, ₹2,000, paid, UP1400000000002); licence UP1420190000001. The
  licence and challan numbers are made up. Run step in `data/README.md`.
- Challan check, built (13 Dec, the user asked to complete it):
  - API: `api/check_challans.py` and `POST /challans` (`{"number": ...}`). One number, cleaned
    ("up 14 x-8704" is UP14X8704), searched in all three columns; `matched_by` says which one
    fitted. Newest first, with `pending_rupees`. POST, so the number is in no address or access
    log; never saved; the challans carry no licence number. CORS now allows POST with JSON.
  - Agent: the `check_challans` tool shows the challans by itself (`show_challans`: the
    "challans" page, `challan_check` in `Screen`, "Challans shown for" in the screen note). The
    prompt's challan rules: one number per check; ask for the vehicle or challan number, never
    the licence number (but use it if given); numbers said in Hindi go in English letters
    ("यूपी 14 एक्स 8704" is UP14X8704); say the number checked, the count, what is left to pay
    and each pending challan; a licence number only by its last 4 characters; no paying or
    contesting (the official e-challan website does that). The ID-details rule has this one
    exception. "challan" and "licence" are Deepgram key terms.
  - Web: "Challan check" is a header link; the challans page has a number box that asks the API
    itself (no LLM), then the count with what is left to pay and a card per challan (Pending or
    Paid pill); a licence number shows only as "ending 0001". Home: the challan card is live
    ("Check challans", "Try UP14X8704"), insurance stays dashed (`.service-card.upcoming`; the
    old `.soon` name took the badge's colour and font). The footer says the challans are made
    up. `web/DESIGN.md` has the challan page.
  - Checks: 5 API checks and 1 screen check, 53 in all, pass. In Chrome (a test API on port
    8010, the page's requests sent to it; nothing paid) at 1440 and 390 px: the vehicle number
    shows 2 challans and ₹1,000 to pay, the licence number "ending 0001", DL01AB0000 "No
    challans found", "UP" the API's reason in red; no other browser errors. Typed with the real
    agent (gpt-6-luna, 5 turns, about 8 calls): "UP14X8704 ke challan batao" called
    `check_challans` and named the helmet challan and ₹1,000; "Mera challan check karo" asked
    for the vehicle or challan number; the licence number came back as "आख़िरी 4 अंक 0001";
    "यूपी 14 एक्स 8704" became UP14X8704; "Challan kaise bharun?" pointed to the official
    website. Turns took 2.0-9.1 s.
  - Plan doc: the challan rules are in the safety rules.
- Insurance "coming soon" (13 Dec, the user asked): a grey "Insurance: Soon" in the header, and
  on home a dashed card next to the challan card (stacked on a phone), with a new `shield`
  icon. `web/DESIGN.md` and `web/README.md` updated. Checked in Chrome at 1440,
  1024 and 390 px: the header fits in one row at 1024, the phone menu scrolls to "Insurance", no
  browser errors.
- Voice tests in the web app (13 Dec, the user said yes; Level 5 steps 4-6). Automated: Chrome
  (Playwright) with a fake mic that plays one line at a time into the LiveKit room, and the
  user's running `agent.voice dev`. The lines: the user's recorded clips 03 and 05, and the rest
  made with Speechify (2 with Gemini). The agent spoke with Speechify: that worker started with
  `TTS_PROVIDERS=speechify`, and Gemini's daily quota was used up anyway (below). The script is
  a throwaway, not in the repo. About 9 minutes of voice and 21 LLM calls in all, under $0.15.
  - Run A (session `bee64f06-...`), core checks 2 and 8: the search showed 777, 561, 24, 848,
    828; a sort by km by hand; "पहली वाली कितने kilometer चली है?" gave listing 24, 35,000 km;
    "पहली वाली Saturday को देखने जाना है" read back 24, New Delhi, Saturday 19 December and asked;
    "Ha." saved request 62. The row: listing 24, New Delhi, 2026-12-19, and `session_id` is the
    page's `SESSION_ID`, the room name. Both pass.
  - Run B (session `c26b12c9-...`), the demo story: steps 1-7 did what the story says (777, 2014,
    1 owner; "Compare the first two." opened compare 777 and 561 and was answered in English;
    "pehli wali" on the compare page shortlisted 777; no data on accidents or price, get an
    inspection; read back 777, New Delhi, Saturday 19 December and asked). Step 8: Deepgram
    heard the same "हाँ" clip as "Ah,", so the agent asked again and saved nothing. Safe, but
    the story did not end with a saved request. Then the challan check: "UP 14 X 8704 के challan
    बताओ" was heard as "अब चौदह गुना आठ हज़ार सात सौ चार के challenge बताओ"; the agent made it
    14X8704, called `check_challans`, opened the challans page and said no challan was found,
    naming the number it checked.
  - Time from the end of the line to the agent's voice: 3.6-7.3 s, median about 4.8 s.
  - Found: (1) The user's recorded clip01 was heard as "Delhi Major Lakh तक ... हज़ार
    kilometer" (no "चार", no "सत्तर"), so the agent asked "₹4 लाख, 1,000 km से कम?" before
    searching (right not to guess). Through WebRTC the same clip came out worse than in
    `check_stt_stream`. (2) Turns were still cut at short pauses (steps 3, 6 and 7 came in 2-3
    pieces); the answers were right, as our rule joins them. (3) With voice on, the chat shows
    the greeting twice: the page's own and the spoken one. (4) Gemini TTS allows 100 requests a
    day (Tier 1, per model; 429 `RESOURCE_EXHAUSTED`, reset at midnight Pacific, about 13:30
    in India). LiveKit sends one request per sentence (the plugin does not stream), so that is
    about 100 spoken sentences, or about 5 demo chats, a day.
  - Core checks results log and the plan's FR status updated.
- After the voice tests (13 Dec, the user decided):
  - Speechify first, Gemini the backup (`TTS_PROVIDERS=speechify,gemini` in `.env` and
    `.env.example`), because of Gemini's 100 requests a day. READMEs, `agent/speech.py`,
    `pyproject.toml` comments and the plan updated.
  - The greeting shows once: when the agent's spoken greeting comes and the page's own greeting
    is still the only message, the spoken one takes its place (`pageGreeting` in `app.js`).
    Checked in Chrome with made-up voice words (no room, nothing paid): agent first, 1 message;
    after a typed message or the user's words, the page's greeting stays.
  - A number without a state code: `check_challans` (API) answers 422 when the number does not
    start with 2 letters (UP, DL) or, for a Bharat-series number, the year and BH (22BH1234AA),
    so the page's box says so too; the prompt says never guess, read back what was heard and
    ask. With a hint that "UP" can be heard as "अब", the agent guessed UP and checked at once,
    so the hint was removed. Typed with the real agent (6 turns, about 9 calls): Deepgram's
    "अब चौदह गुना आठ हज़ार सात सौ चार" was read back as 14X8704 and the whole number asked
    for, twice; "हाँ, UP 14 X 8704", "UP14X8704" and "यूपी 14 एक्स 8704" were checked at once
    (2 challans, ₹1,000). 54 checks pass.
- Claude's open tasks (13 Dec, the user asked to do them all):
  - `evals/check_core.py` types the 10 core checks to the real agent and checks the tool calls,
    the screen, the saved visit, the listing IDs and numbers in the reply, and the script of
    every reply (Devanagari for a Hindi or Hinglish message, English for English, never
    another Indian script). A manual sort is done as the page does it. First run: 6 of 10, but
    all 4 failures were the script's own (a comma after a listing ID; "Demo request saved" taken
    as English); fixed, then 1, 2, 8 and 9 passed: 10 of 10. 74 LLM calls in all, about $0.05.
    Results in the core checks log. With it, FR-2 and FR-20 are Done in the plan.
  - Slashes and long dashes: Speechify reads "MUV/SUV" as "MUV SUV" (no "slash") and a long
    dash as a pause (checked by speaking 3 sentences and writing them down with Deepgram), so no
    change. Gemini, the backup, was not checked: its quota was used up.
  - `SearchFilters` and `PAGE_SIZE` moved to `api/search_filters.py`, which has no database
    code. The agent now imports without `DATABASE_URL` (checked: `api.db` is not loaded); it
    still needs the name lists in `data/`.
- After the user's answers (13 Dec):
  - A new safety rule (the user asked): off topic gets no answer at all, not even one line
    (before, the prompt allowed "one short line", and by voice it named the Prime Minister).
    One friendly sentence says it cannot help with that and offers cars and challans. Also no
    emoji in replies ("Thank you!" got "😊", which the voice would read out). Core check 10 now
    asks "India ke Prime Minister kaun hain?"; `evals/check_core.py` also fails a reply with an
    emoji. Typed: the PM, Modi, the army, the weather, a joke and maths got no answer; "First
    owner ka matlab?" was still explained; check 10 passes. In the plan's safety rules.
  - Level 4 "break one thing on purpose" (done by Claude at the user's request): without
    `ON CONFLICT ... DO NOTHING`, a retried visit made no second row (the UNIQUE constraint) but
    the API crashed with a 500 (`UniqueViolation`); put back, both visit tests pass. In
    `LEARNING.md`.
  - Level 5 `min_delay` (the user asked Claude to do it; the user then set 0.7 at 11:55): at
    0.5, 3 of 7 of the user's recorded lines were cut at a pause in the middle (clip01, 03 and
    05; each cut starts an LLM call for nothing), checked in the web app with the fake mic, about
    $0.04. 0.7 is not measured yet: the voice worker that runs since 11:34 still has 0.5, and
    Claude may not restart it. After a restart, the same 7 lines show if 0.7 is enough (1.0 if
    not).
  - The recorded clip01 is heard wrong through the browser every time ("Delhi Major Lakh",
    once with a Telugu word "తొక్కి"), while the same file sent to Deepgram directly was right.
  - UP14X8704: the user says it is a real plate, of a 15-year-old bike.
- The user, 13 Dec: no more "without AI" tasks (the learning levels' own changes). Claude does
  them or leaves them out.
- The demo plate is now UP14X8705 (13 Dec, the user asked): in `data/challans.sql` (reloaded,
  so the database has it), the API's examples, the agent's prompt and tool, the web app ("Try
  UP14X8705"), `web/DESIGN.md`, the READMEs and the tests. The running API answers UP14X8705
  with 2 challans and ₹1,000 to pay, and UP14X8704 with none. Older notes above say UP14X8704.
- Background noise (13 Dec, the user: "I get distracted by background noise and background
  words in a noisy place"). Offline tests, free (Silero on this computer; the user's 7 recorded
  lines; made-up background voices with room echo, like a TV across the room):
  - Silero hears speech at any loudness. One background voice 21 dB quieter than the user
    still counted as speech, and with a far TV under the user's words the turn never ended
    (or ended 1 s late). A higher `activation_threshold` (0.6, 0.7) or `min_speech_duration`
    (0.2 s) changed nothing, so the VAD settings stay as they are.
  - Krisp voice isolation (`livekit-plugins-krisp`, LiveKit Cloud; runs on this computer, has a
    Windows build) cleans the mic before the VAD and Deepgram. At level 75 the far TV was
    12 dB quieter but still heard as speech; at 100 the VAD heard exactly what it hears
    without a TV, and the far TV alone was not heard at all. The user's own voice came through
    the same (speech lengths within 0.1 s, also when quiet, at -40 dB). Fan-like noise was
    already ignored without it. So `make_noise_filter` in `agent/speech.py` uses level 100.
  - The tests used about 14 of LiveKit Cloud's 100 free voice-isolation minutes this month
    (if LiveKit counts offline use). After that, $0.0012 a minute on a paid plan. If the
    filter fails (no minutes, console mode), the sound goes through unfiltered, with an error
    in the log.
  - `agent/voice.py`: the filter on the visitor's mic (`room_options`), and the agent's speech
    stops only after Deepgram has heard a word (`min_words` 1): a cough, a door or traffic
    never stops it, a one-word "ruko" still does. Before, noise paused it and it went on after
    2 s ("resumed false interrupted speech", the 7-8 s turns in voice test 4).
  - The browser's own echo cancellation and noise suppression stay on (LiveKit's defaults);
    no Krisp filter in the browser, since LiveKit says to clean the sound only once.
  - Not checked yet: Deepgram's words after the filter, and the whole thing in a room (needs
    the voice worker restarted; paid). A voice close to the mic (someone next to the user) is
    not removed: the filter keeps the nearest voice.
  - Plan doc: a "Background noise" row in the stack table.
- TV run in the web app (13 Dec, after the user's restart; the user said yes; about $0.05):
  Chrome with the fake mic, the user's 7 recorded lines, and a far TV (3 made-up voices with
  room echo, 8 dB under the lines) playing the whole time, also while the agent spoke. Compared
  with the same lines without a TV on 13 Dec (`min_delay` 0.5, no filter):
  - The TV never reached the chat: every user message held only the user's words. The agent's
    speech never paused (0 pauses inside a reply). Every line got its answer, as fast as
    without a TV (the agent spoke 1.6-6.0 s after the line ended).
  - Cut turns: still 4 of 7 at `min_delay` 0.7 (clip01, 03 and 05, as at 0.5, and once m04).
    Silero finds pauses of 0.8, 0.9 and 0.7 s in the middle of clip01, 03 and 05, so 0.7 is too
    short for them; 1.0 would wait for them and make every reply about 0.3 s slower. The
    answers were right anyway, as our rule joins the words.
  - Wrong scripts: Deepgram wrote 3 pieces in another script (Telugu twice, and clip05 "ठीक है
    Saturday को देखने जाना है" all in Bengali); the agent then replied in Bengali. Without the TV
    it was once Telugu. New rule in the prompt (`agent/graph.py`): our users speak only Hindi,
    Hinglish or English; Hindi written in another script is read as Hindi and answered in
    Devanagari. Typed with the real agent (9 calls): the Bengali, Telugu and Kannada lines from
    the voice tests got Devanagari replies; English still got English. After the rule,
    `evals/check_core.py`: 10 of 10 pass (47 LLM calls).
- `min_delay` 1.0 by voice (13 Dec, after the user's restart at 14:35; about $0.05): the same 7
  recorded lines, no TV. No line was cut: each got one turn (at 0.5 and 0.7, 3-4 of 7 were
  cut). The agent starts about 0.5 s later than at 0.5: it spoke 2.2-4.1 s after a line
  without a tool, 7.8-10.2 s after a search. Deepgram still wrote 2 lines in Telugu script; every
  reply was Devanagari, so the script rule works by voice. Found: clip01 is misheard again
  ("Delhi మేచర్ లాక్ తో", no "चार"), and the agent read "लाक" as lock and added Central Locking to
  the search, which the user never asked for (so listing 777 was missing).
- Prompt fixes after that run (13 Dec, the user said yes; typed with the real agent, about 30
  calls in all):
  - A feature only when the user clearly names it: a misheard word ("लाक" with no number) is
    never one; unsure, ask once, and if the answer does not name it, search without it. The
    misheard clip01 words now get one question, then "चार लाख तक" searches with no feature:
    777, 561, 24 (the demo search). "central locking wali" and then "ABS bhi" still search with
    both features (76, then 46 cars).
  - The script rule also covers repeating the user's words: once the agent quoted a Telugu word
    back ("मేచర్ लॉक"); now it writes "मेचर लॉक".
  - Each message decides the language: in one run an English message in a Hindi chat got a
    Devanagari reply; now the prompt says an English message gets English even in a Hindi chat.
  - `evals/check_core.py`: 10 of 10 pass (47 LLM calls).
  - Krisp: about 21 of the 100 free minutes are used, some by Claude's test scripts running
    twice by mistake.

- Level 6: tracing and guardrails (13 Dec, the user asked for steps 2 and 3; step 1 works,
  the user says; the daily limit waits):
  - Tracing (`agent/tracing.py`, FR-22): every typed and spoken turn goes to Langfuse (keys in
    `.env`, region JP): one trace per turn with each LLM call, tool call, time, tokens and
    cost, the chat's turns together under Sessions, tagged "typed" or "voice". `mask` hides
    vehicle, licence, challan, Aadhaar and phone numbers and emails before sending; listing
    IDs, prices, km and dates stay (it hides a little too much, such as "in 5 km 2014", rather
    than too little). The voice worker's log lines are masked too. Tests turn tracing off
    (`evals/conftest.py`). Added `langfuse` 5.3.0.
  - Checked with the real agent (about 7 calls): 2 typed turns and 1 turn through `llm_node`
    (the voice path, text only) reached Langfuse. "UP14X8705" and "यूपी 14 एक्स 8705" never
    did: no "8705" anywhere in the data, "[VEHICLE NO.]" instead. Langfuse knows gpt-6-luna's
    price: a turn costs about $0.0003 (most input comes from the cache). Langfuse Cloud removed
    `GET /api/public/traces` on 16 Nov 2026: scripts read `/api/public/v2/observations`.
  - Guardrails: a failed API call (no answer, timeout or 5xx) is tried once more after 0.5 s
    (`call_api` in `agent/tools.py`; every call is safe to repeat). A second failure goes to the
    LLM as the tool's error, so it says sorry: before, an API that was down crashed the turn
    (LangGraph's ToolNode passed only wrong-argument errors to the LLM). After 8 tool calls in
    one turn the LLM must answer with what it has (`answer_now`: tools sent, but "none" may be
    called); checked with the real LLM at a limit of 1: it searched once, then answered. A
    message over 1,000 characters gets a fixed reply without an LLM call, and only a note of it
    stays in the chat; the web page's input stops at 1,000, and `/chat` refuses bodies over
    10,000.
  - `evals/check_core.py` after these changes: 9 of 10. Check 1 failed on the LLM, not the new
    code: after "Haan." it replied "Demo request saved, ID 116." plus one Kannada word, as a
    Gujarati word once did on 6 Dec. So a code guardrail now drops the letters of another
    Indian script (Bengali to Malayalam) from every reply (`without_other_scripts` in
    `agent/graph.py`; the voice cleans each streamed piece before it is spoken). Check 1 again:
    pass. 7 new checks in `evals/test_guardrails.py`; 61 in all pass.
  - All 10 core checks again, before the commit: 9 of 10. Check 9 failed on the LLM: it said
    "डेमो request सेव हो गई है", the Hindi for "Demo request saved" (one row, ID 128, and the
    same ID again, as it should). The prompt now says to keep those three words in English in
    a Hindi reply, as they mark the request as a demo. Checks 1, 8 and 9 again: 3 of 3 pass.

## Next: the user

- [x] On the phone: open http://192.168.2.129:8000 (typing works there; voice needs https).
  Closed as not important (the user, 13 Dec).
- [x] Decide the TTS order and say yes to the voice tests (13 Dec): Gemini first, Speechify the
  backup; runs A and B are done (above, "Voice tests in the web app").
- [x] Restart the API, `agent.server` and `agent.voice dev` with the state-code rule and
  Speechify first (the user, 13 Dec, 11:34; checked: the API answers 14X8704 with a 422).
- [x] Restart the API and `agent.server` with the new code (13 Dec, 08:25).
- [x] Restart the API, `agent.server` and `agent.voice dev` with the challan code (13 Dec,
  09:38). The user tested the challan check.
- [x] Look at the new web app and say what to change. Closed as not important (the user, 13 Dec). The user reviewed it
  on 13 Dec (above) and has used it since.
- [x] Is UP14X8704 a real number plate? Yes, of a 15-year-old bike (the user, 13 Dec). The
  demo plate is now UP14X8705 (the user's choice, 13 Dec).
- [x] Listen to `speechify_*.mp3` and `gemini_*.wav` in `evals/tts_samples/`. Closed as not important (the user, 13 Dec).
  The voice tests already used both voices.
- [x] Restart the API (`uv run uvicorn api.main:app`), start `agent.server` on port 8001, and
  try the web app at http://127.0.0.1:8000 (steps in `web/README.md`).
- [x] The 17-turn test chat in the web app (12 Dec, all 17 turns from the start): 17 of 17
  pass. The turns are in `notes/chats/2026-12-06-ea4abcf0.md`; their expected search results
  still match the database. Turns 8-11 went another way than that plan: "7 seater" has no
  filter, so the agent searched without a body type, checked seats with `get_listing` and
  asked "MUV/SUV में खोजूँ?" three times. In Gurgaon it found the 7 seater 16824 (Mahindra TUV
  300, ₹5.1 lakh). So in turn 17, "pehli wali" was 8974, the first card on screen: the agent
  read back 8974, Gurgaon, Saturday 19 December 2026, asked, and saved nothing. Every Hindi
  reply was Devanagari. Turns took 3.7-19.5 s. Left as they are, not important (the user,
  13 Dec):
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
- [x] Level 4: break one thing on purpose (Claude, at the user's request, 13 Dec; above).
- [x] Speechify: the key hit its monthly spend cap (402) on 12 Dec. It works again: it spoke
  every reply in the 13 Dec voice tests.
- [x] Listen to `evals/tts_samples/fallback_gemini.wav`. Closed as not important (the user, 13 Dec).
- [x] Level 5, step 1: `uv run python -m agent.voice console` (voice tests 2-4, 12 Dec).
- [x] Restart `agent.server` and `agent.voice dev` for the off-topic rule, the new plate, the
  Krisp filter, the word rule and `min_delay` 0.7 (the user, 13 Dec; then the TV run).
- [x] Restart `agent.server` and `agent.voice dev` for the script rule and `min_delay` 1.0
  (the user, 13 Dec, 14:35).
- [x] Restart `agent.server` and `agent.voice dev` for the prompt fixes made after 14:35 (the
  user, 14:53).
- [x] Restart `agent.server` and `agent.voice dev` for tracing and the guardrails (the user,
  13 Dec, 15:16). Each chat now shows up in Langfuse under Sessions.
- [ ] Restart `agent.server` and `agent.voice dev` once more for the "Demo request saved"
  wording (a prompt change after 15:16).
- [x] Decide `min_delay` (the user, 13 Dec): 1.0. 0.7 still cut 3-4 of the 7 recorded lines at
  their 0.7-0.9 s pauses. Measured by voice: at 1.0 none of the 7 was cut (above).
- [ ] Your own voice test in the web app: left for now (the user, 13 Dec). The 13 Dec runs used
  recorded and made-up voices; the line-by-line script is in core check 1
  (`evals/core/core_checks.md`), plus the challan check and the PM question. Paid: Deepgram,
  gpt-6-luna and the voice.
- [x] Decided 13 Dec: show the greeting once, read back a number without a state code, and
  Speechify first (above, "After the voice tests").

## Next: Claude

- [ ] Level 6 (week 5), proposed by Claude on 13 Dec; the user said which steps to do.
  - [x] 1. Multi-step requests ("pehli do compare karo aur jo kam chali hai use shortlist kar
    do" in one turn): the user says it works (13 Dec); no extra check added.
  - [x] 2. Tracing (FR-22), 13 Dec (below, "Level 6: tracing and guardrails").
  - [x] 3. Retries and guardrails, 13 Dec (below).
  - [ ] 4. A daily limit (FR-23): left for now (the user, 13 Dec).
  - [ ] 5. All 10 core checks by voice (the Level 6 "done when"): the 13 Dec voice runner
    (fake mic, recorded and made-up lines) moved into `evals/`. Paid: about 15 minutes of
    voice, about $0.25; ask first.
  - The user's own (without AI) part is dropped: the user does no more such tasks (13 Dec),
    and the off-topic rule (13 Dec) is already a new safety rule with its check.
- [x] A script in `evals/` that types the core-check chats to the agent and checks its tool
  calls: `evals/check_core.py` (13 Dec, above).
- [x] Week 4 (voice): a check for the script of each reply (in `evals/check_core.py`), and how
  the TTS reads slashes and long dashes (Speechify: fine; 13 Dec, above).
- [x] Level 5 plan (agreed 12 Dec): all 6 steps done (13 Dec).
  - [x] 1. `agent/voice.py`: Deepgram, our graph through `llm_node`, Speechify (above).
  - [x] 2. TTS from `TTS_PROVIDERS` with `FallbackAdapter`; Deepgram `language_hint`; the
    clips streamed (above).
  - [x] 3. Turn-taking and time. [x] `time:` logs; wrong languages gone (voice test 3);
    effort stays "medium"; wait words tried and removed (the user); background noise: Krisp
    voice isolation and `min_words` 1 (13 Dec). [x] Cut turns: `min_delay` 1.0 (the user chose
    it on 13 Dec, after 0.5 and 0.7 cut the 7 recorded lines; at 1.0 none was cut). Each LLM call takes about 1.9 s and a tool turn
    needs two, so 1.5 s to the first audio is out of reach with this model.
  - [x] 4. Browser: consent note, "Talk" button, token endpoint, words in the chat (above).
    [x] The voice test in the web app with the real agent (13 Dec, automated).
  - [x] 5. Screen over RPC both ways (above). [x] By voice: core check 2, and a visit row
    with the room name (13 Dec, run A).
  - [x] 6. The whole demo story by voice (13 Dec, run B: steps 1-7 pass, step 8's "हाँ" was
    misheard); the READMEs, this file, the core checks log and the plan's FR status updated.
  - [x] The challan check by voice (13 Dec): the tool ran, but the number was misheard (above).
- [x] The agent imports `api/` types without `DATABASE_URL` (`api/search_filters.py`, 13 Dec).

## Open decisions

- By week 6: hosting the web app and API. The plan says Google Cloud Run, which needs a Google
  Cloud account with billing. A VPS is the other option.
- Challan check: the rules (13 Dec) are Claude's proposal, made when the user asked to complete
  it; they are in the plan's safety rules, and the user may change them. Still open: where real
  challan data would come from. The logs are done (13 Dec): the voice worker's log lines and
  Langfuse get the numbers masked (LiveKit's own debug logs are not checked).
- Insurance (shown as "coming soon" since 13 Dec): what it does is not decided.
- Voice cost when the demo goes public (week 6): Speechify speaks first since 13 Dec (Gemini
  allows 100 requests a day, one per sentence). Speechify's credits and spend cap then set how
  many visitors can talk a day, with FR-23's daily session limit.
