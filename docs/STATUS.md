# Status

Updated 5 Dec 2026. Update this file at the end of every work session.

**Where we are:** setup is done before week 1 starts (the build runs 7 Dec 2026 to 17 Jan 2027).
The Level 1 chatbot and the data tables work. All week-1 checks pass, and the Langfuse keys work.

## Done

- Project scaffold and `scripts/check_setup.py`
- Level 1: the terminal chatbot (`agent/chat.py`) and its LEARNING.md answers
- Data: `data/load_raw.py` and `data/build_tables.py`, the Delhi NCR demo subset, and the test
  data in `evals/core/core_checks.md`
- Plan doc: Delhi instead of Lucknow, and "up to 5 listings"

## Next: the user

- [ ] Data exercises, without AI:
  - Write the demo-story SQL query. Expected: 777, 561, 24, 848, 828. With a 60,000 km limit,
    only 777, 561 and 24 are left.
  - Write a feature check for listing 24: "Air Conditioner", "Sun Roof", "Central Locking".
  - Remove the CNG rule in `pick_demo_subset`, see the demo check fail, then fix it.
- [ ] Level 1 "break it on purpose" (LEARNING.md)
- [ ] Record the 5 voice clips (the script is in `evals/voice_clips/README.md`)

## Next: Claude

- [ ] The Groq speech-to-text test script, once the clips are in `evals/voice_clips/`
- [ ] Not decided yet: a local LiveKit server instead of LiveKit Cloud, and Gemini TTS (AI Studio
  key) before Google Cloud WaveNet. Once the user decides, update the plan doc, `.env.example`
  and `check_setup.py`.

## Coming in week 2

- The `search_listings` tool, built from the demo-story SQL. It must understand "Delhi" as
  "New Delhi" and "Gurugram" as "Gurgaon".
- The user writes the feature synonyms from `data/feature_names.txt` (the Level 2 change made
  without AI).
