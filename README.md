# Kaunsi Gaadi?

*Budget batao. Gaadi chuno.*

> **Demo project. Not a real marketplace. Listings are 2023 samples and are not for sale.**

A voice assistant for a made-up used-car marketplace. You talk in English, Hindi or Hinglish. It
searches sample listings, answers from the listing data with the listing ID, compares cars, keeps a
shortlist and saves a demo visit request.

**Status:** data, Level 1 (chatbot), Level 2 (feature check) and Level 3 (the API and a typed
agent with tools) are done. Demo target: 17 January 2027.

## Stack

| Part | Choice |
| --- | --- |
| Voice framework | LiveKit Agents (Python) |
| Agent logic | LangGraph, through LiveKit's LangChain plugin |
| LLM | OpenAI gpt-6-luna (model set in `.env`) |
| Speech-to-text | Deepgram Nova-3 in "multi" mode |
| Text-to-speech | Speechify (`simba-3.5`, voice `ishita`), Gemini TTS as the backup; order in `TTS_PROVIDERS` |
| Backend | FastAPI |
| Database | Postgres with pgvector |
| Tracing | Langfuse |
| Hosting | LiveKit Cloud (agent), Google Cloud Run (web and API) |

## Repo layout

| Folder | What goes there | From week |
| --- | --- | --- |
| `agent/` | Level 1 terminal chatbot, later the LangGraph + LiveKit voice agent | 1 |
| `data/` | Kaggle CSV (not committed), loading and cleaning scripts | 1 |
| `evals/` | The 10 core checks, voice test clips (not committed), test scripts | 1 |
| `api/` | FastAPI tools: search, listing, compare, feature check, visit request | 2 |
| `web/` | Browser app in plain HTML and JavaScript, served by the API | 3 |
| `docs/` | Plan link, "Later" list, architecture diagram | 1 |
| `scripts/` | Developer helpers such as the setup check | 1 |

## Setup

1. Install [uv](https://docs.astral.sh/uv/). It installs Python 3.12 for you.
2. Install the dependencies:
   ```bash
   uv sync
   ```
3. Copy `.env.example` to `.env` and fill in the keys for OpenAI, Deepgram, Speechify, Google AI
   (Gemini TTS) and the database.
4. Start a Postgres with pgvector, either:
   - local: install Docker Desktop, then `docker compose up -d`, or
   - hosted: create a free Postgres (for example Neon) and put its URL in `DATABASE_URL`.
5. Check that everything is reachable:
   ```bash
   uv run python scripts/check_setup.py
   ```

## Data

Sample listings come from the [Used Cars Dataset](https://www.kaggle.com/datasets/sukritchatterjee/used-cars-dataset-cardekho)
on Kaggle. The dataset is for academic and research use only, so this demo is non-commercial.
See [data/README.md](data/README.md) for the download, the terms of use and the cleaning steps.
The app draws its own car pictures (not photos) and uses its own brand name.

## Results

Test scores, speed and cost per session will be added here in week 6.
