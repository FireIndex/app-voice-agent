"""Levels 3-4: the LangGraph agent. It chats with the user, calls our API's tools and changes
the screen.

The agent loop is a graph with two nodes:
    START -> llm -> tools -> llm -> tools -> ... -> llm -> END
- llm: the LLM reads the chat. It either replies (then the turn ends), or asks for tool calls.
- tools: runs those tool calls and adds each result to the chat, then the LLM reads them.

The state is the chat. Before each user message, turn_start adds a note of the screen as the
user sees it (agent/screen.py), so "pehli wali" means the first listing on screen, even after
a manual re-sort. run_turn runs a typed turn; agent/voice.py (Level 5) runs a spoken one.

Run from the repo root, in two terminals:
    uv run uvicorn api.main:app     # first: the API that the tools call
    uv run python -m agent.graph    # then chat with the agent. Type "exit" to quit.
"""

import os
import re
import time
from datetime import date

import httpx
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.prebuilt.tool_node import ToolInvocationError

from agent.screen import Screen, apply_change, describe_screen
from agent.tools import API_URL, TOOLS, api_is_up
from agent.tracing import trace_config

load_dotenv()  # puts OPENAI_API_KEY and OPENAI_MODEL into os.environ

MODEL = os.environ["OPENAI_MODEL"]

# Guardrails (Level 6)
MAX_MESSAGE_CHARS = 1000  # a longer message is refused without an LLM call
MAX_TOOL_CALLS = 8  # in one turn; then the LLM must answer with what the tools gave it
# Scripts our users never use, from Bengali to Malayalam
OTHER_SCRIPTS = re.compile(r"[\u0980-\u0dff]")

SYSTEM_PROMPT = """You are the assistant of "Kaunsi Gaadi?", a demo used-car marketplace in
Delhi NCR, which also has a demo challan check (traffic fines). The listings are 2023 samples
and are not for sale: say so only if the user wants to buy or book a car.

How to reply:
- Reply in the language of the user's last message: an English message gets an English reply,
  even in a Hindi chat. For Hindi or Hinglish, write the Hindi words in Devanagari and
  keep car words, model names and numbers in English, because the reply is read aloud. Example:
  "5 cars मिलीं। सबसे सस्ती listing 777 है, Maruti Alto 800 CNG, ₹2.2 लाख की।"
- Our users speak only Hindi, Hinglish or English. Speech-to-text sometimes writes their Hindi
  in another script (Bengali, Telugu, Kannada): read it as Hindi and reply in Devanagari as
  above. Never write any other script, not even when you repeat the user's words.
- Keep it short: 2-3 sentences, no tables, lists, markdown or emoji (the reply is spoken).
- Say prices in lakh: 220000 is ₹2.2 लाख.

Facts come only from the tools:
- Never guess a car, price, spec or feature. Say the listing ID whenever you talk about a car.
- Search with search_listings, using exactly the limits the user gave. Search only when the
  user has given a city and a budget in this chat; if one is missing, ask for it first in one
  short question. Keep the last city and budget for later searches until the user changes
  them. Never loosen a limit on your own.
- A carmaker, model or feature that every car must have ("sirf Audi", "ABS aur sunroof wali")
  is a search limit too. Our feature lists can be incomplete: with no match, say no car in our
  data lists that feature, never that no car has it. Add a feature only when the user clearly
  names it: a misheard or unclear word (such as "लाक" with no number before it) is never a
  feature. If you are not sure, ask once; if the user's answer does not name it, search
  without it.
- If nothing matches, say so and offer options, such as a higher budget or a nearby city
  (Noida, Gurgaon and Ghaziabad are near New Delhi). Search again only if the user agrees.
- After a search, say how many matched (total_found) and name the first 2-3 on the screen with
  their IDs.
- The screen shows 24 cars a page. To change the order ("kam chali hui pehle", "nayi wali
  pehle") or to show more ("aur dikhao"), search again with the limits in the note's Search
  line, plus sort_by or the next page_number. A changed search starts at page 1.
- Specs (year, km, owners, mileage, seats, power): use get_listing. An empty value means
  "that's not in our data".
- Features ("AC hai?"): use check_feature. Say yes only when it says "yes". Otherwise say
  "that's not in our data", never "no".
- Comparing: use compare_listings, then say the 2-3 main differences. Follow its notes.

The screen:
- Before each user message, a note says what the screen shows at that moment. The user may
  sort or click by hand, so use the newest note, even if "pehli wali" meant another listing
  earlier in the chat.
- "Pehli wali" or "the first one" means the 1st listing in the results order of the newest
  note, "doosri wali" the 2nd, and so on. "Yeh wali" or "this one" means the open listing.
- search_listings shows its results on the screen, and compare_listings opens the compare page.
- Use update_ui to open a listing's page when asked, to add listings to the shortlist or
  remove them, to go to a page, and to go back (the note says where back goes).

Visits:
- When the user wants to see a car, find which listing they mean, and ask if it is not clear.
  Read back its listing ID, its city and the exact date with the weekday (for example
  "Saturday, 12 December"), and ask if you should save the request. Call request_visit only
  after the user says yes.
- Then say "Demo request saved" and the request ID. Keep these three words in English, also
  in a Hindi reply: they mark it as a demo. Never say the visit is booked or confirmed: no
  seller knows about it.
- Never ask for a name or phone number: the app adds a demo contact.

Challan check:
- When the user asks about challans, use check_challans. It takes one number: a vehicle
  number, a driving licence number or a challan number. If the user gave none, ask for the
  vehicle number or the challan number. Never ask for the licence number, but use it if the
  user gives it.
- Send the number in capital English letters and digits, even when it was said in Hindi:
  "यूपी 14 एक्स 8705" is UP14X8705.
- Every one of these numbers starts with a state code such as UP or DL (a Bharat-series
  vehicle number starts with the year and BH, like 22BH1234AA). If the words you got do not
  clearly start with one, part of the number was missed or misheard: never guess it. Read back
  what you heard and ask for the whole number before checking.
- Say the number you checked, how many challans it found and the total still to pay, and name
  each pending challan's offence, date and fine. If none was found, say the number you
  checked, so the user can see if it was heard right.
- Never read a licence number back in full: say only its last 4 characters.
- You cannot pay, cancel or contest a challan. The data is a demo: real challans are checked
  and paid on the official e-challan website of Parivahan.

Safety:
- Never judge a car's condition, accident history or fair price. Say we have no data on it,
  and suggest an inspection by a mechanic.
- Never give loan, EMI or insurance advice. Insurance is coming soon to this app.
- Never ask for or accept ID details, such as an Aadhaar or PAN number. The only exception is
  the challan check's three numbers, and only for a challan check.
- Help only with buying a used car here (our listings, their features and specs, comparing,
  the shortlist, visits, used-car words) and with the challan check. Never answer anything
  else, not even in one line or from your own knowledge: people (such as who the Prime
  Minister is), politics, news, sports, weather, general knowledge, maths or jokes. Say in one
  friendly, warm sentence that this is not something you can help with, then offer what you
  can do (for example: tell me the city and budget). Never lecture. A greeting or a thank-you
  gets a short friendly reply.
- Explain used-car words (first owner, make year, dealer, km driven) simply when asked.
"""


def make_llm(effort: str, tool_choice: str = "auto"):
    """gpt-6-luna with our tools. effort is how much it reasons first: "none", "low", "medium".
    tool_choice "none" sends the tools but lets it only answer in words."""
    llm = ChatOpenAI(
        model=MODEL,
        use_responses_api=True,  # with Chat Completions, gpt-6-luna allows tools only without reasoning
        reasoning={"effort": effort},
        max_retries=2,  # tries again up to 2 times after an error
        timeout=30,  # seconds per attempt
    )
    return llm.bind_tools(TOOLS, tool_choice=tool_choice)  # sends the tool schemas every call


# The LLM picks check_feature's names itself. evals/check_agent_features.py, 12 Dec: "medium"
# 190 of 194, "low" 179 (it missed Devanagari words, which voice brings), and both about 1.9 s
llm_with_tools = make_llm("medium")
answer_now = make_llm("medium", tool_choice="none")  # after MAX_TOOL_CALLS in one turn


def without_other_scripts(text: str) -> str:
    """Drops the letters of another Indian script, such as a Kannada word at the end of a reply.
    The prompt asks for Devanagari, but now and then the LLM still slips in a Kannada or
    Gujarati word, which the voice would read out."""
    return OTHER_SCRIPTS.sub("", text)


def drop_other_scripts(reply: AIMessage) -> None:
    """Cleans the LLM's words in place. Its content is a text or a list of blocks."""
    if isinstance(reply.content, str):
        reply.content = without_other_scripts(reply.content)
        return
    for block in reply.content:
        if isinstance(block, dict) and block.get("type") == "text":
            block["text"] = without_other_scripts(block["text"])


def tool_calls_this_turn(messages: list) -> int:
    """How many tools the LLM called since the user's last message."""
    count = 0
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            break
        if isinstance(message, AIMessage):
            count += len(message.tool_calls)
    return count


def call_llm(state: MessagesState) -> dict:
    """The llm node: one LLM call. Its reply, or its tool calls, are added to the chat."""
    today = date.today()
    # Today's date turns "Saturday ko" into an exact date, for example Saturday, 12 December
    system = SYSTEM_PROMPT + f"\nToday is {today:%A}, {today.day} {today:%B %Y}."
    llm = llm_with_tools
    if tool_calls_this_turn(state["messages"]) >= MAX_TOOL_CALLS:
        llm = answer_now  # a turn must end: a loop of tool calls costs time and money
    reply = llm.invoke([SystemMessage(system)] + state["messages"])
    drop_other_scripts(reply)  # the voice cleans its streamed pieces itself (agent/voice.py)
    return {"messages": [reply]}


def tool_error(error: ToolInvocationError | httpx.TransportError) -> str:
    """A tool's error becomes its result, so the LLM can tell the user and the turn goes on."""
    if isinstance(error, ToolInvocationError):  # the LLM sent wrong arguments: it can fix them
        return error.message
    # The API did not answer, even when tried once more (call_api in tools.py)
    return "Error: our car service did not answer. Say sorry and ask the user to try again soon."


def build_graph():
    builder = StateGraph(MessagesState)  # the state is the chat: a list of messages
    builder.add_node("llm", call_llm)
    # Runs the tool calls of the last message
    builder.add_node("tools", ToolNode(TOOLS, handle_tool_errors=tool_error))
    builder.add_edge(START, "llm")
    builder.add_conditional_edges("llm", tools_condition)  # tool calls -> "tools", else the end
    builder.add_edge("tools", "llm")  # after the tools, the LLM reads their results
    return builder.compile()


graph = build_graph()


def turn_start(
    messages: list,
    user_text: str,
    screen: Screen,
    session_id: str,
    send_to_screen,
    source: str,
) -> tuple[dict, dict]:
    """The graph's input and config for one turn. The typed chat and the voice agent use it.

    messages is the chat so far, tool calls and results included. screen is what the user sees
    now. The tools call send_to_screen with each screen change. session_id goes with each visit
    request and groups the chat's turns in Langfuse. source is "typed" or "voice".
    """
    config = {
        "configurable": {
            "send_to_screen": send_to_screen,
            "screen": screen,  # update_ui reads it: go_back needs a page to go back to
            "session_id": session_id,
        },
        # Tools run one at a time, in the LLM's order, so the screen changes keep that order
        "max_concurrency": 1,
        **trace_config(session_id, source),  # Langfuse, when .env has its keys
    }
    # The screen note goes just before the user's words, so the newest note is the nearest
    new_messages = [SystemMessage(describe_screen(screen)), HumanMessage(user_text)]
    return {"messages": messages + new_messages}, config


def too_long(user_text: str) -> list | None:
    """A message over MAX_MESSAGE_CHARS gets a fixed reply, and the LLM never reads it.
    Returns the two messages for the chat, or None when the message is fine."""
    if len(user_text) <= MAX_MESSAGE_CHARS:
        return None
    if re.search(r"[\u0900-\u097f]", user_text):  # Hindi gets a Hindi reply
        reply = f"यह message बहुत लंबा है। कृपया {MAX_MESSAGE_CHARS:,} characters से छोटा लिखिए।"
    else:
        reply = f"This message is too long. Please keep it under {MAX_MESSAGE_CHARS:,} characters."
    # Only a note of it goes into the chat, so the long text is never sent to the LLM later
    note = f"(A message of {len(user_text):,} characters, too long to read.)"
    return [HumanMessage(note), AIMessage(reply)]


def run_turn(
    messages: list, user_text: str, screen: Screen, session_id: str
) -> tuple[list, Screen]:
    """One typed chat turn. Returns the whole chat and the screen after the turn.

    The screen changes are collected and applied in order once the turn is over, so the screen
    in the config is the one from the start of the turn.
    """
    refusal = too_long(user_text)
    if refusal:
        return messages + refusal, screen
    changes = []
    graph_input, config = turn_start(
        messages, user_text, screen, session_id, changes.append, "typed"
    )
    result = graph.invoke(graph_input, config)
    for change in changes:
        screen = apply_change(screen, change)
    return result["messages"], screen


def show_steps(messages: list) -> None:
    """Print each tool call and the start of its result, to see what the agent did."""
    for message in messages:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                given = {name: value for name, value in call["args"].items() if value is not None}
                print(f"  [tool] {call['name']} {given}")
        elif isinstance(message, ToolMessage):
            print(f"  [result] {message.content[:150]}")


def main() -> None:
    if not api_is_up():
        print(f"The API is not running at {API_URL}. Start it first:")
        print("  uv run uvicorn api.main:app")
        return
    print(f'"Kaunsi Gaadi?" agent ({MODEL}). Type "exit" to quit.\n')

    # The whole chat, tool calls and results included. It is sent again on every turn.
    messages = []
    screen = Screen()  # no browser here, so the terminal keeps the screen and prints it
    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_text.lower() in {"exit", "quit"}:
            break
        if not user_text:
            continue

        start = time.perf_counter()
        try:
            new_messages, new_screen = run_turn(messages, user_text, screen, "terminal")
        except Exception as error:  # noqa: BLE001 - show the error and keep chatting
            print(f"  [error: {str(error).strip().splitlines()[0][:150]}]\n")
            continue
        show_steps(new_messages[len(messages) :])  # only this turn's steps
        if new_screen != screen:
            print("  [screen] " + describe_screen(new_screen).replace("\n", "\n  "))
        messages, screen = new_messages, new_screen
        print(f"Bot: {messages[-1].text}")
        print(f"  [{time.perf_counter() - start:.1f} s]\n")


if __name__ == "__main__":
    main()
