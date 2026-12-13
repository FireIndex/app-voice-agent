# Web

The browser app (Levels 4-5): plain HTML, CSS and JavaScript, no framework and no Node.js. The API
serves it at http://127.0.0.1:8000.

- `index.html`: the demo banner (on every page), the header (Home, Cars, Compare, Challan
  check, insurance marked "coming soon", the shortlist button with the saved cars' pictures,
  FR-12, and "Talk"), the footer, the floating chat and the consent note.
- `app.js`: draws the pages (home, results, listing, compare, shortlist), sends each typed
  message to the agent, and runs voice.
- `cars.js`: the car pictures. The demo uses no photos (never the dataset's), so each car is
  drawn as an SVG: the shape comes from its body type (hatchback, sedan, SUV, MUV, van, coupe),
  the paint from its model. The same model always gets the same paint; luxury makers
  (Mercedes-Benz, BMW, Audi, ...) get classic paints such as black, silver and navy.
- `style.css`: the look. Colours and sizes are named once, at the top. Every page sits in one
  middle column (`.container`); with the chat open on a wide screen, the column keeps clear of
  it.
- `DESIGN.md`: the design guide (colours, type, spacing, every part, motion, small screens),
  so a new page such as the challan check looks the same.

## Run it

Two terminals from the repo root (the database must be running):

```bash
uv run uvicorn api.main:app                   # the API and this web app, port 8000
uv run uvicorn agent.server:app --port 8001   # the agent (agent/server.py)
```

Then open http://127.0.0.1:8000 and type, for example "Delhi mein 4 lakh tak ki CNG hatchback
chahiye", or click one of the example chips. VS Code Live Server (port 5500) works too, and
reloads the page when a file is saved: `app.js` asks the API and the agent by their full
addresses (`API_URL`, `AGENT_URL`, on the same host as the page), so both servers must still
run. After a change to a `.py` file, restart that server (or start it with `--reload`).

### On a phone (same Wi-Fi)

The phone opens the page by this computer's address on the home network (`ipconfig` shows it,
for example 192.168.2.129). The servers must listen on that address too:

```bash
uv run uvicorn api.main:app --host 0.0.0.0
uv run uvicorn agent.server:app --host 0.0.0.0 --port 8001
```

Then open http://192.168.2.129:8000 on the phone (Live Server works too:
http://192.168.2.129:5500/web/).

- The first time, Windows asks whether Python may use the network: allow it on private networks.
- `--host 0.0.0.0` lets every device on the Wi-Fi use the agent, and so your OpenAI credit. Use
  it only on your home Wi-Fi.
- Typing works, voice does not: browsers give the mic only to https pages and to the computer
  itself, and "Talk" says so. Voice on the phone needs https, which hosting brings (week 6).

## The pages

- **Home:** a full-width hero ("Talk to the assistant", example requests, three drawn cars),
  the numbers and the carmakers in our data, browse by body type, how a chat goes, the luxury
  shelf, and the services: the challan check (live) and insurance (coming soon). The body
  type tiles and "See all" search the API directly, in all four cities, without the agent;
  the counts and the luxury cars come from the API when the page first opens.
- **Results:** the search's limits as chips, a sort menu (price low to high or high to low, km
  driven, make year), up to 24 numbered cards (#1 is "pehli wali") and page buttons.
- **Listing:** the car's key facts, specifications, features and the shortlist button.
- **Compare** and **Shortlist:** as the agent or the user filled them.
- **Challan check:** a box for a vehicle, licence or challan number. The page asks the API
  itself (`POST /challans`, no LLM), like a manual sort; the agent's `check_challans` opens the
  same page. Then the count, what is left to pay, and one card per challan with a Pending or
  Paid pill. A licence number shows only by its last 4 characters. Demo data.
- **The chat:** floats on the right and folds into an "Ask Kaunsi Gaadi" button. It starts
  folded, so the home page runs edge to edge; "Talk", a chip or the button opens it. Chips
  over the text box suggest what to say on each page; a click sends them like typed words.

## How the screen and the agent stay in sync

`screen` in `app.js` has the same fields as `Screen` in `agent/screen.py`: the page, the search
behind the results (its limits, `sort_by` and `page_number`), how many cars it found, the
results in on-screen order, the open listing, the compare list, the shortlist and the pages seen
before (for "go back"; `goTo` in `app.js` and `go_to` in `screen.py` add only a new page).

- **The user clicks:** `app.js` changes `screen` and draws it again at once.
- **The user sorts, turns the page or browses from home:** `app.js` runs the search itself in
  the API (`GET /listings`), so a sort by km covers every car found, not only the 24 on screen.
  The new search goes into `screen`, so the agent sees it in its next screen note.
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

Click "Talk" or the mic button. The consent note comes first, and the mic starts only after
"I agree" (FR-21). Then `app.js` gets a LiveKit pass from the agent server
(`POST /voice-token`), joins the room named after `SESSION_ID`, and turns the mic on. The voice
agent joins the same room and greets. The mic button then mutes and unmutes the mic, and the red
button ends the voice chat.

- **The words:** the agent sends both sides' words as text streams (topic `lk.transcription`).
  `lk.transcribed_track_id` says whose voice it was: our mic's track means the user. The user's
  words come whole each time; the agent's reply comes in pieces, in time with its voice.
- **The mic:** the browser's own echo cancellation and noise suppression stay on (LiveKit's
  defaults). Background voices are removed on the agent's side (Krisp, `agent/README.md`), so
  the page must not add Krisp's browser filter too: LiveKit says to clean the sound only once.
- **The orb:** LiveKit's agent sets its `lk.agent.state` attribute (listening, thinking,
  speaking). The orb moves with it and the words under the assistant's name say it.
- **Typing while voice is on:** the message goes to the voice agent (topic `lk.chat`), so there
  is one chat. Without voice it goes to `POST /chat` as before.
- **The screen, both ways (LiveKit RPC):** when the agent joins, it asks for the screen
  (`get_screen`), so results from typed chat count. Each change its tools make comes at once
  (`show_screen`), before the reply is spoken (FR-12). Each click, sort or page change goes to
  the agent (`set_screen`), so after a sort by km "pehli wali" is the first card on screen.
- **Tested 13 Dec** with the real agent: after a sort by km, "pehli wali kitne km" was listing
  24, a visit saved a row with the room name as its session, and the demo story ran by voice
  (results in `docs/STATUS.md`).
- **The greeting shows once:** the agent says the page's greeting out loud, so its spoken
  words take the place of the page's own (`pageGreeting`), unless something came after it.
- `livekit-client` 2.26.3 comes from jsDelivr with an `integrity` hash, so a changed file does
  not run. A new version needs a new hash. The fonts (Inter, Plus Jakarta Sans, Instrument
  Serif, Noto Sans Devanagari) come from Google Fonts.
