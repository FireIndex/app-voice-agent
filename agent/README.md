# Agent

- **Week 1 (Level 1):** a text chatbot in the terminal, first with Gemini, now with OpenAI
  gpt-6-luna: a system prompt plus chat history. It becomes the agent's LLM module. Write it here, for example `agent/chat.py`, and run
  it with `uv run python -m agent.chat`.
- **Weeks 2-3 (Levels 3-4):** the LangGraph agent that calls the tools. Its LLM is OpenAI
  gpt-6-luna (`OPENAI_MODEL` in `.env`). Gemini's free tier allows too few calls for an agent.
- **Week 4 (Level 5):** the same agent inside LiveKit, with Deepgram speech-to-text and
  Speechify text-to-speech, with Gemini as the backup (the order is `TTS_PROVIDERS` in `.env`).
