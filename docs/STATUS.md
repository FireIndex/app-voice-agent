# Status

Updated 6 Dec 2026. Update this file at the end of every work session.

**Where we are:** all week-1 work and Level 2 are done before week 1 starts (the build runs
7 Dec 2026 to 17 Jan 2027). The stack is chosen: OpenAI `gpt-6-luna` (LLM), Deepgram
(speech-to-text), Speechify with Gemini as the backup (text-to-speech). Next is Level 3.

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

- Folders: test files and their output live in `evals/` (`feature_words.txt`, `tts_samples/`);
  `data/` holds only what the app reads; `notes/` holds private notes and saved chats.
- This session's chat is saved in `notes/chats/2026-12-05-28ba746b.md`.

## Next: the user

- [ ] Commit this session's work with `git add -A` first: some files have both staged and
  unstaged changes.
- [ ] Listen to `speechify_*.mp3` and `gemini_*.wav` in `evals/tts_samples/`: are "4 लाख",
  "listing 777" and "2.2 लाख" spoken right?
- [ ] Level 3, without AI: add a new filter (max km or owner) to `search_listings`

## Next: Claude

- [ ] Level 3: `search_listings` (built from the demo-story SQL), `get_listing` (it also
  answers spec questions) and `compare_listings` in FastAPI, then the LangGraph agent. The city
  comes from a fixed list ("Delhi" means New Delhi, "Gurugram" means Gurgaon), because
  speech-to-text misspells names. In the agent, the LLM picks the feature names itself when it
  calls `check_feature`, so `pick_features` is no longer needed there. Use the Responses API
  (`use_responses_api=True`, as in `agent/chat.py`): with Chat Completions, `gpt-6-luna` allows
  tools only with reasoning effort "none".
- [ ] The agent's spoken replies must be Devanagari with English car words, for the TTS. Decide
  in Level 3 whether the screen shows the same text.
- [ ] Week 4: in LiveKit, build the TTS from `TTS_PROVIDERS` in the same order (LiveKit's
  Speechify and Google plugins, and its fallback adapter); check the Google plugin takes
  `gemini-3.8-flash-lite-tts` with `hi-in-csagent-10`; measure Deepgram's streaming speed; test
  clip01 ("4 lakh") again.

## Open decisions

- By week 6: hosting the web app and API. The plan says Google Cloud Run, which needs a Google
  Cloud account with billing. A VPS is the other option.
