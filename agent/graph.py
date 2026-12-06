"""Level 3: the LangGraph agent. It chats with the user and calls our API's tools.

The agent loop is a graph with two nodes:
    START -> llm -> tools -> llm -> tools -> ... -> llm -> END
- llm: the LLM reads the chat. It either replies (then the turn ends), or asks for tool calls.
- tools: runs those tool calls and adds each result to the chat, then the LLM reads them.

Run from the repo root, in two terminals:
    uv run uvicorn api.main:app     # first: the API that the tools call
    uv run python -m agent.graph    # then chat with the agent. Type "exit" to quit.
"""

import os
import time

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agent.tools import API_URL, TOOLS, api_is_up

load_dotenv()  # puts OPENAI_API_KEY and OPENAI_MODEL into os.environ

MODEL = os.environ["OPENAI_MODEL"]

SYSTEM_PROMPT = """You are the assistant of "Kaunsi Gaadi?", a demo used-car marketplace in
Delhi NCR. The listings are 2023 samples and are not for sale: say so only if the user wants to
buy or book a car.

How to reply:
- Reply in the user's language. For Hindi or Hinglish, write the Hindi words in Devanagari and
  keep car words, model names and numbers in English, because the reply is read aloud. Example:
  "5 cars मिलीं। सबसे सस्ती listing 777 है, Maruti Alto 800 CNG, ₹2.2 लाख की।"
- Keep it short: 2-3 sentences, no tables, lists or markdown.
- Say prices in lakh: 220000 is ₹2.2 लाख.

Facts come only from the tools:
- Never guess a car, price, spec or feature. Say the listing ID whenever you talk about a car.
- Search with search_listings, using exactly the limits the user gave. If the user gave no
  city, ask for it first. Never loosen a limit on your own.
- A carmaker, model or feature that every car must have ("sirf Audi", "ABS aur sunroof wali")
  is a search limit too. Our feature lists can be incomplete: with no match, say no car in our
  data lists that feature, never that no car has it.
- If nothing matches, say so and offer options, such as a higher budget or a nearby city
  (Noida, Gurgaon and Ghaziabad are near New Delhi). Search again only if the user agrees.
- After a search, say how many matched (total_found) and name the cheapest few with their IDs.
  "Pehli wali" means the first listing of the last search, "doosri wali" the second.
- Specs (year, km, owners, mileage, seats, power): use get_listing. An empty value means
  "that's not in our data".
- Features ("AC hai?"): use check_feature. Say yes only when it says "yes". Otherwise say
  "that's not in our data", never "no".
- Comparing: use compare_listings, then say the 2-3 main differences. Follow its notes.

Safety:
- Never judge a car's condition, accident history or fair price. Say we have no data on it,
  and suggest an inspection by a mechanic.
- Never give loan, EMI or insurance advice.
- Never ask for or accept ID details, such as an Aadhaar or PAN number.
- If the chat goes off topic, answer in one short line and bring it back to cars politely.
- Explain used-car words (first owner, make year, dealer, km driven) simply when asked.
"""

llm = ChatOpenAI(
    model=MODEL,
    use_responses_api=True,  # with Chat Completions, gpt-6-luna allows tools only without reasoning
    # The LLM now picks the feature names too: "medium" got 193 of 194 test cases, "low" 179
    reasoning={"effort": "medium"},
    max_retries=2,  # tries again up to 2 times after an error
    timeout=30,  # seconds per attempt
)
llm_with_tools = llm.bind_tools(TOOLS)  # sends the tool schemas with every call


def call_llm(state: MessagesState) -> dict:
    """The llm node: one LLM call. Its reply, or its tool calls, are added to the chat."""
    reply = llm_with_tools.invoke([SystemMessage(SYSTEM_PROMPT)] + state["messages"])
    return {"messages": [reply]}


def build_graph():
    builder = StateGraph(MessagesState)  # the state is the chat: a list of messages
    builder.add_node("llm", call_llm)
    builder.add_node("tools", ToolNode(TOOLS))  # runs the tool calls of the last message
    builder.add_edge(START, "llm")
    builder.add_conditional_edges("llm", tools_condition)  # tool calls -> "tools", else the end
    builder.add_edge("tools", "llm")  # after the tools, the LLM reads their results
    return builder.compile()


graph = build_graph()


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
            result = graph.invoke({"messages": messages + [HumanMessage(user_text)]})
        except Exception as error:  # noqa: BLE001 - show the error and keep chatting
            print(f"  [error: {str(error).strip().splitlines()[0][:150]}]\n")
            continue
        show_steps(result["messages"][len(messages) :])  # only this turn's steps
        messages = result["messages"]
        print(f"Bot: {messages[-1].text}")
        print(f"  [{time.perf_counter() - start:.1f} s]\n")


if __name__ == "__main__":
    main()
