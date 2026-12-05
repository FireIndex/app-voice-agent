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

- What does this code do?
- Why is it written this way?
- If it breaks, how will I fix it?
- The change I made without AI:
- What I broke on purpose, and how I fixed it:

---

## Level 2: Answers with sources (week 2)

**Done when:** a question gets the right answer with its listing ID, and you have added a synonym
yourself and seen the answer change.

**Concepts:** exact lookup vs vector search, embeddings, synonyms, citing listing IDs,
saying "not in our data"

- What does this code do?
- Why is it written this way?
- If it breaks, how will I fix it?
- The change I made without AI:
- What I broke on purpose, and how I fixed it:

---

## Level 3: Agent with tools (week 2)

**Done when:** a typed request returns the right listings in order, and you have added a new
filter (for example max km or owner) yourself.

**Concepts:** tool schemas, the agent loop, tool results, Pydantic for structured output

- What does this code do?
- Why is it written this way?
- If it breaks, how will I fix it?
- The change I made without AI:
- What I broke on purpose, and how I fixed it:

---

## Level 4: Agent that works the app (week 3)

**Done when:** "the first one" survives a manual re-sort, one demo request is saved, and you have
added a "go back" action yourself.

**Concepts:** keeping the screen and the agent in sync, saving once even when a call is retried

- What does this code do?
- Why is it written this way?
- If it breaks, how will I fix it?
- The change I made without AI:
- What I broke on purpose, and how I fixed it:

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
- The change I made without AI:
- What I broke on purpose, and how I fixed it:
