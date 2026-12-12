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

## Voice (Level 5)

A third terminal runs the voice agent, which joins LiveKit Cloud (keys in `.env`):

```bash
uv run python -m agent.voice dev
```

Click "Talk". The consent note comes first, and the mic starts only after "I agree" (FR-21).
Then `app.js` gets a LiveKit pass from the agent server (`POST /voice-token`), joins the room
named after `SESSION_ID`, and turns the mic on. The voice agent joins the same room and greets.
The button then mutes and unmutes the mic.

- **The words:** the agent sends both sides' words as text streams (topic `lk.transcription`).
  `lk.transcribed_track_id` says whose voice it was: our mic's track means the user. The user's
  words come whole each time; the agent's reply comes in pieces, in time with its voice.
- **Typing while voice is on:** the message goes to the voice agent (topic `lk.chat`), so there
  is one chat. Without voice it goes to `POST /chat` as before.
- **The screen, both ways (LiveKit RPC):** when the agent joins, it asks for the screen
  (`get_screen`), so results from typed chat count. Each change its tools make comes at once
  (`show_screen`), before the reply is spoken (FR-12). Each click or sort goes to the agent
  (`set_screen`), so after a sort by km "pehli wali" is the first card on screen.
- `livekit-client` 2.26.3 comes from jsDelivr with an `integrity` hash, so a changed file does
  not run. A new version needs a new hash.
