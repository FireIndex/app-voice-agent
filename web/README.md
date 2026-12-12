# Web

The browser app (Level 4): plain HTML, CSS and JavaScript, no framework and no Node.js. The API
serves it at http://127.0.0.1:8000.

- `index.html`: the demo banner (on every page), the page tabs, the shortlist box and the chat.
- `app.js`: draws the screen and sends each typed message to the agent.
- `style.css`: the look.

## Run it

Two terminals from the repo root (the database must be running):

```bash
uv run uvicorn api.main:app                   # the API and this web app, port 8000
uv run uvicorn agent.server:app --port 8001   # the agent (agent/server.py)
```

Then open http://127.0.0.1:8000 and type, for example "Delhi mein 4 lakh tak ki CNG hatchback
chahiye". VS Code Live Server (port 5500) works too, and reloads the page when a file is saved:
`app.js` asks the API and the agent by their full addresses (`API_URL`, `AGENT_URL`), so both
servers must still run.

## How the screen and the agent stay in sync

`screen` in `app.js` has the same fields as `Screen` in `agent/screen.py`: the page, the results
in on-screen order, the sort, the open listing, the compare list, the shortlist and the pages
seen before (for "go back"; `goTo` in `app.js` and `go_to` in `screen.py` add only a new page).

- **The user clicks or sorts:** `app.js` changes `screen` and draws it again at once.
- **The user types:** `POST /chat` on the agent sends the text and `screen`. So after a manual
  sort by km, "pehli wali" is the first card on screen (core check 2).
- **The agent replies:** the reply brings the new `screen` (new search results, shortlist, open
  listing, compare page), and `app.js` draws it. Card data comes from the API (`/listings/{id}`,
  `/compare`).

## Week 4

The mic, with the consent note before it starts. The agent then runs in LiveKit, and screen
changes reach the page at once over LiveKit RPC, not at the end of the turn.
