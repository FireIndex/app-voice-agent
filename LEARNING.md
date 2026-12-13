# Learning log

For every level: understand the concept, write a small piece of code, understand every important
line, change something without AI help, then plug it into the main project.

Before moving to the next level, answer the three questions below in your own words.
Break the code on purpose once and fix it without AI. These notes are your interview stories.

---

## Level 1: Chatbot (week 1)

**Done when:** it remembers the chat, and you have made it reply in Hindi to Hindi messages
without AI help.

**Concepts:** messages and roles, system prompt, tokens, temperature, streaming

**What does this code do?**
It is a chatbot that runs in the terminal. It creates a Gemini model with LangChain's Gemini
library and keeps asking for input until the user types "exit". Each user message is added to
the history, and the whole history is sent to the LLM. The reply is streamed: it is printed piece
by piece as it arrives. When all the pieces have arrived, the full reply is also saved in the
history, so the LLM remembers the conversation. For each message, the code also measures the
time to the first piece of the reply and the total time.

**Why is it written this way?**
It is kept small and simple: one file and a loop in the terminal, with no website yet.

**If it breaks, how will I fix it?**
First, read the error and look for common ones, such as 429 (too many requests) or 500
(a problem on Google's side). Then debug the code line by line.

**The change I made without AI:**
I updated the system prompt. The bot now replies in the user's language (Hindi, English or
Hinglish), or in the language the user asks for. I also added rules for a polite tone.

**What I broke on purpose, and how I fixed it:**
I did not break the code itself. I watched what it does when the model is under high demand
and Google sends back an error such as 500 or 503:

- LangChain tries the request again. `max_retries` is the total number of tries, including the
  first one. LangChain's default is 6. In `chat.py` it is 2, so an error shows up fast.
- Only some errors are tried again: 408, 429, 500, 502, 503 and 504.
- The timeout does not grow: each try gets up to 30 seconds (`timeout=30`). What grows is the
  wait between tries: about 1 s, then 2 s, then 4 s (exponential backoff).
- Under high demand, the reply still came after about 24 seconds. So the free plan works, it
  is just slow at busy times, and I do not need a paid plan.

**Update (6 Dec):** the free plan turned out to allow only 20 requests a day, so `chat.py` now
runs on OpenAI gpt-6-luna. With OpenAI, `max_retries` counts the extra tries after the first one
(OpenAI's default is 2).

---

## Level 2: Answers with sources (week 2)

**Done when:** a question gets the right answer with its listing ID, and you have added a synonym
yourself and seen the answer change.

**Concepts:** exact lookup vs vector search, embeddings, synonyms, citing listing IDs,
saying "not in our data"

**What does this code do?**
`check_feature` answers a feature question ("AC hai?") for one listing in two steps. First, the
LLM picks the feature names from our list that the question asks about ("chamde ki seat" means
"Leather Seats"). Then the database checks the car's feature list: "yes" if the name is there,
otherwise "not in our data", never "no".

At first we used plain Python: it looked for exact feature names and synonyms (from a text file)
in the question. Then we moved to the LLM, because the ways people say a feature never end, and
exact matching cannot catch them all. We did not use vector search: our 165 names are only about
900 tokens, so we can give the whole list to the LLM. If the list had many thousands of names, it
would be too big and too costly to send on every call. Then vector search would first find the
closest names, and only those would go to the LLM.

**Why is it written this way?**
The LLM understands natural language, so it finds the feature the user means, even in Hindi or
with spelling mistakes. It must pick the same feature, not just a similar one: "seat heater" is
not the "Heater". The database gives the answer, so the LLM never says yes or no from its own
memory.

**If it breaks, how will I fix it?**
First read the error, then check what the LLM picked (the script prints it). Errors we saw:

- 429: Gemini's free tier gives gemini-3.6-flash only 20 requests a day.
- 400 "too much branching": Gemini refused a schema with all 165 names in it.
- So the pick moved to OpenAI gpt-6-luna: no daily limit, and its strict schema accepts all 165
  names, so it cannot make one up. It got 193 of 194 test cases right.
- A wrong pick: add the question to `evals/feature_words.txt` and run
  `uv run python -m evals.check_features` to see how often the LLM gets it right.

**The change I made without AI:**
I wrote the synonyms file myself: about 190 synonyms in English and Hindi. After I added the "AC"
line, "AC hai?" for listing 777 changed from "not in our data" to "yes". I also tested cases where
the code could break. When we moved to the LLM, my synonyms became its test cases.

**What I broke on purpose, and how I fixed it:**
I left the synonyms file half done, with a line that did not have a correct feature name, and ran
the script. It stopped with an error that showed the bad line. I wrote the correct name, and it
worked again.

---

## Level 3: Agent with tools (week 2)

**Done when:** a typed request returns the right listings in order, and you have added a new
filter (for example max km or owner) yourself.

**Concepts:** tool schemas, the agent loop, tool results, Pydantic for structured output

**What does this code do?**
It is a FastAPI app with the tools the agent calls. Other parts of the project (the agent now,
the web app later) get car data through it, without connecting to the database themselves.

- `search_listings` finds the cars that meet every limit the user gave, cheapest first, at most
  5. Every limit becomes a SQL condition, so a car outside a limit never comes back.
- `get_listing` gives one listing with its specs and features. An empty spec means "not in our
  data", and the agent must not guess it.
- `compare_listings` puts 2 or 3 listings side by side and lists the features only some of them
  have.

The agent (`agent/graph.py`) is a LangGraph graph with two nodes, and it runs in a loop:

1. `llm`: gpt-6-luna reads the whole chat and either replies or asks for tool calls.
2. `tools`: runs those tool calls (`agent/tools.py`) and adds each result to the chat.
3. Back to `llm`, until it replies without a tool call. Then the turn ends.

For "Delhi mein 4 lakh tak ki CNG hatchback, 70 hazaar km se kam" the LLM called
`search_listings` with city New Delhi, fuel CNG, body type Hatchback, max price 400000 and max km
70000. It read the result and replied: 5 cars, the cheapest is listing 777 at ₹2.2 lakh.

**Why is it written this way?**
Later the UI and the agent will both talk to the backend through this API. Each tool is a plain
Python function in its own file, and `main.py` only turns them into endpoints, so a tool can be
tested without a server.

Pydantic checks every input. A city outside our list, a negative km or an unknown limit gets a
422 error. An unknown limit must never be ignored, or the user would see cars outside their
limits.

"CNG ya petrol" is one limit with two values, so it needs OR. But AND runs before OR, like × before
+ in maths. Without brackets, `city = 'New Delhi' AND fuel = 'CNG' OR fuel = 'Petrol'` found
21,695 cars, most of them in other cities. So `fuel` is a list, and the condition is
`fuel = ANY(:fuel)`: one condition, with no OR and no brackets to forget.

The agent's tools call the API over HTTP, like the web app will. Their schemas are the API's own
types (`SearchFilters`, `FeatureName`), so the LLM can send only limits and feature names that
the API accepts. If it still sends a wrong one, the API's error goes back to the LLM as the tool
result, and it can fix its call. The tool results stay in the chat, so "pehli wali" in the next
message still points to the right car.

The LLM never answers from its own memory: the facts come from the tool results. The system
prompt holds the plan's rules: never loosen a limit, "not in our data" instead of "no", no price
or condition judgment, no loan advice, no ID details.

**If it breaks, how will I fix it?**
I will check the affected endpoint and the query it runs. The status code tells me where to look:

- 422: the input was wrong. The message names the field.
- 404: no listing with that ID.
- 500: a bug in our code. The server log shows the error.

Then I run `uv run pytest evals/test_api.py`. It checks the demo searches against the expected
listing IDs.

For the agent, I read the `[tool]` lines it prints: which tool it called, with which limits, and
what came back. A wrong limit means the prompt or the schema needs a fix. A wrong result means
the API has a bug, and its tests show where. If the API is not running, the agent says so and
shows how to start it.

I tested part of a 17-turn chat by typing (searches with lists, corrections, specs, features,
compare, no match, safety). I will test the rest in the web app in Level 4.

**The change I made without AI:**
I added two limits to the search: max km driven and max owners. Each one is a field in
`SearchFilters` and a SQL condition in `CONDITIONS`. Now the demo story search (New Delhi, CNG
hatchback, up to ₹4 lakh, up to 70,000 km) gives 777, 561, 24, 848, 828. With at most 1 owner,
848 drops out, because it is a second-owner car.

After a review, my names `km_driven` and `owner_count` became `max_km` and `max_owners`. The LLM
reads the name, and `km_driven` did not say if it was a maximum. `km_driven` was also the name of
the car's real km in the results.

**What I broke on purpose, and how I fixed it:**
I added the filter to `SearchFilters` but not to `CONDITIONS`. A search with that limit then
failed with a `KeyError` (a 500 error from the API), because the code looks up the SQL condition
for every limit it gets. I added the condition, and it worked again.

---

## Level 4: Agent that works the app (week 3)

**Done when:** "the first one" survives a manual re-sort, one demo request is saved, and you have
added a "go back" action yourself.

**Concepts:** keeping the screen and the agent in sync, saving once even when a call is retried

**What does this code do?**
The agent can now see and change a web page, not only talk. There are three parts:

- The web app (`web/`): plain HTML, JavaScript and CSS, served by the API at
  http://127.0.0.1:8000. It has a results page (numbered cards, sort by price, km or year), a
  listing page, a compare page and a shortlist page. The chat and the demo banner are on every
  page.
- The agent server (`agent/server.py`, port 8001): `POST /chat` takes the user's words and the
  screen, and gives back the reply and the new screen. Each chat is kept in memory under a
  session ID that the browser makes when the page opens.
- The screen (`agent/screen.py`): `Screen` says what the browser shows: the page, the results
  in on-screen order, the sort, the open listing, the compare list, the shortlist and the pages
  seen before.

Each turn, `run_turn` in `agent/graph.py` does three things:

1. It puts a note of the screen in the chat, just before the user's words.
2. It runs the agent loop from Level 3. Tools that change the screen send the change through
   `send_to_screen`: `search_listings` shows its results, `compare_listings` opens the compare
   page, and `update_ui` opens a listing, changes the shortlist, goes to a page or goes back.
3. It applies the changes in order and returns the reply and the new screen. The browser draws
   it.

`request_visit` saves a demo visit request (`POST /visits`, table `visit_requests`). First the
agent reads back the listing ID, its city and the exact date with the weekday. It saves only
after the user says yes, then says "Demo request saved" and the request ID.

**Why is it written this way?**
The browser owns the screen, because the user can sort or click without the agent. So the
browser sends the screen with every message. After the demo search I sorted by km by hand, and
"pehli wali kitne km chali?" gave listing 24 (35,000 km), the first card on screen, not 777.

The note goes just before the user's message. When it was only in the system prompt, "pehli
wali" after the re-sort stayed 777, because the chat had said 777 one turn earlier.

- `search_listings` and `compare_listings` change the screen by themselves. That saves an LLM
  call, and the screen always shows what the user hears, even "no results".
- Tools run one at a time (`max_concurrency: 1`), so the screen changes keep the LLM's order.
- The session ID and the screen come from the config, not from the LLM, so it cannot make them
  up.

Saving once: the table has `UNIQUE (session_id, listing_id, visit_date)`, and the insert uses
`ON CONFLICT ... DO NOTHING`. If the call runs twice, or the user says "save it again", it
returns the same request ID and makes no second row.

The read-back and the yes come first, because speech-to-text may mishear a day or a number. The
user hears exactly what will be saved. The agent never says "booked" or "confirmed", because no
seller knows about the request. The city comes from the listing, not the chat, and the contact
is a fixed demo text, so no personal data is saved.

**If it breaks, how will I fix it?**
- First I check that both servers run: the API (port 8000) and the agent server (port 8001).
- Then I open the browser's Network tab. The `/chat` request shows the screen the browser sent,
  and the response shows the reply and the new screen. A wrong "pehli wali" means the screen or
  its note is wrong.
- The web app does not show tool calls, but the API terminal does. Each search is a line like
  `GET /listings?city=Noida&max_price=500000`, so I can check the limits.
- If the cards are empty (404), the page may come from another port, such as VS Code Live
  Server (5500). `app.js` asks the API by its full address (`API_URL`), and the API allows pages
  from any local port.
- For visits, I look in the `visit_requests` table.
- Then I run the checks: `uv run pytest evals/test_api.py evals/test_screen.py`.

I ran the whole 17-turn chat in the web app, and all 17 turns passed. The agent never called a
car a 7 seater without checking its seats, never saved a visit before a yes, and wrote every
Hindi reply in Devanagari.

**The change I made without AI:**
I added "go back". `Screen` got `history`, the pages seen before. Each new page is added to it,
and `go_back` in `apply_change` shows the last one again. The browser adds to `history` on
clicks too, and `test_go_back` checks it. "Wapas jao" on listing 777 went back to the results.

After a review, two fixes followed. Only a new page is added to `history`: listing 777, then
561, then back now goes to the results, not to 777. And `update_ui` refuses `go_back` when there
is no page before. A prompt rule alone was not enough: the agent still said "आप पिछले पेज पर आ
गए", though nothing had changed. A rule in code holds better than a rule in the prompt.

**What I broke on purpose, and how I fixed it:** (done by Claude at the user's request, 13 Dec)
I removed `ON CONFLICT (session_id, listing_id, visit_date) DO NOTHING` from the insert in
`api/request_visit.py` and ran `uv run pytest evals/test_api.py -k request_visit_saves_once`.
That test saves the same visit twice, as a retry would.

- What broke: the second save made no second row, because the table has
  `UNIQUE (session_id, listing_id, visit_date)`. But the database raised `UniqueViolation`, so
  the API answered with a 500 error instead of the request ID. The agent would have told the
  user that saving failed, while the visit was in fact saved.
- The fix: I put the line back. Now a retry finds the row that is already there and returns the
  same request ID, with `already_saved: true` (core check 9). Both visit tests pass again.
- What I learned: two layers. The UNIQUE constraint in the database makes sure there is only
  one row; `ON CONFLICT` in the code turns the duplicate into a normal answer.

---

## Level 5: Voice agent (week 4)

**Done when:** the demo story works by voice, and you have tuned one setting yourself (for example
how long it waits after you stop talking).

**Concepts:** VAD, turn-taking, streaming, where the time goes in each turn

- What does this code do?
- Why is it written this way?
- If it breaks, how will I fix it?
- The change I made without AI:
- What I broke on purpose, and how I fixed it:

---

## Level 6: Multi-step requests, inside safe limits (week 5)

**Done when:** all 10 core checks pass by voice, and you have added one new safety rule and its
check yourself.

**Concepts:** multi-step tool use, retries, guardrails, checks and tracing

- What does this code do?
- Why is it written this way?
- If it breaks, how will I fix it?
- The change I made without AI: (the user's rule, written by Claude at the user's request,
  13 Dec) a new safety rule: off topic gets no answer at all. Before, the prompt allowed "one
  short line", and by voice the agent named the Prime Minister and the army's size from its own
  memory. Now it says in one friendly sentence that it cannot help with that and offers cars
  and challans. The check: core check 10 asks "India ke Prime Minister kaun hain?" and fails if
  the reply names anyone; `evals/check_core.py` also fails a reply with an emoji, which the
  voice would read out ("Thank you!" once got "आपका स्वागत है! 😊").
- What I broke on purpose, and how I fixed it:
