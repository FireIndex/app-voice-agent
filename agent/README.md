# Agent

- **Week 1 (Level 1):** `chat.py`, a text chatbot in the terminal on OpenAI gpt-6-luna: a system
  prompt plus chat history. Run it with `uv run python -m agent.chat`.
- **Weeks 2-3 (Levels 3-4):** the LangGraph agent that calls the tools.
  - `tools.py`: the four tools (`search_listings`, `get_listing`, `compare_listings`,
    `check_feature`). Each one calls our API over HTTP (`API_URL` in `.env`). Their schemas come
    from the API's own types (`SearchFilters`, `FeatureName`), so the LLM and the API agree.
  - `graph.py`: the agent loop, a graph with two nodes. `llm` calls gpt-6-luna with the tools;
    if it asks for tool calls, `tools` runs them and the LLM reads the results, until it replies.
    The system prompt holds the rules from the plan (never loosen a limit, "not in our data",
    no price or condition judgment, no loans, no ID details).
  - Run it in two terminals: `uv run uvicorn api.main:app`, then `uv run python -m agent.graph`.
    It prints each tool call, the start of each result and the time of each turn.
- **Week 4 (Level 5):** the same agent inside LiveKit, with Deepgram speech-to-text and
  Speechify text-to-speech, with Gemini as the backup (the order is `TTS_PROVIDERS` in `.env`).
