# Status

Updated 5 Dec 2026. Update this file at the end of every work session.

**Where we are:** all week-1 work is done before week 1 starts (the build runs 7 Dec 2026 to
17 Jan 2027). All setup checks pass, LiveKit keys included. Next is Level 2 (week 2 work).

## Done

- Project scaffold and `scripts/check_setup.py`
- Level 1: the terminal chatbot (`agent/chat.py`) and its LEARNING.md answers
- Data: `data/load_raw.py` and `data/build_tables.py`, the Delhi NCR demo subset, and the test
  data in `evals/core/core_checks.md`
- Plan doc: Delhi instead of Lucknow, and "up to 5 listings"
- Data exercises (the user): the demo-story SQL query, the CNG rule and the listing 24
  feature check
- Voice clips: 7 clips from 3 speakers. `evals/check_stt.py` tests them; the results are in
  `evals/voice_clips/README.md`. Use language "hi" and the word hint. Lakh amounts are the weak
  spot, and names like Noida can come back misspelled.
- LiveKit Cloud keys are in `.env`
- Decided: LiveKit Cloud for now (a local server maybe later), and Gemini TTS with the AI Studio
  key (`gemini-3.8-flash-lite-tts`), so no Google Cloud account for voice. Plan doc,
  `.env.example`, `check_setup.py` and README are updated.

## Next: the user

- [ ] Level 2, without AI: write the feature synonyms from `data/feature_names.txt`, after
  Claude builds `check_feature`
- [ ] Level 3, without AI: add a new filter (max km or owner) to `search_listings`

## Next: Claude

- [ ] Level 2: the `check_feature` tool. It answers "AC hai?" for a listing from
  `all_features`, with the listing ID, or says "not in our data". Explain the code to the user.
- [ ] Level 3: `search_listings` (built from the demo-story SQL), `get_listing` and
  `compare_listings` in FastAPI, then the LangGraph agent. The city comes from a fixed list
  ("Delhi" means New Delhi, "Gurugram" means Gurgaon), because speech-to-text misspells names.
- [ ] Week 4: check that LiveKit's Gemini TTS plugin works with `gemini-3.8-flash-lite-tts`
  (API version v1beta). One sentence took 6.6 s without streaming, so measure it with streaming.
- [ ] Week 4: test clip01 ("4 lakh") again through LiveKit.

## Open decision (by week 6)

- Hosting the web app and API: the plan says Google Cloud Run, which needs a Google Cloud
  account with billing. A VPS is the other option.
