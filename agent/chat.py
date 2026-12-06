"""Level 1: a text chatbot in the terminal.

Run from the repo root:   uv run python -m agent.chat
Type "exit" (or press Ctrl+C) to quit.

It first ran on Gemini. It runs on OpenAI now (OPENAI_MODEL in .env), because Gemini's
free tier allows only 20 requests a day.
"""

import os
import time

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

load_dotenv()  # puts the keys from .env into os.environ

MODEL = os.environ["OPENAI_MODEL"]

SYSTEM_PROMPT = """You are the assistant of "Kaunsi Gaadi?", a demo used-car marketplace.
Help the user find a used car. Keep every reply short: 2-3 sentences.
You have no listings yet, so never invent cars, prices or availability.
Match the user's language and communication style:
- If the user communicates in Hindi, respond in Hindi.
- If the user communicates in English, respond in English.
- If the user communicates in Hinglish, respond in natural Hinglish.
- If the user explicitly requests a preferred language, prioritize that language until they request a change.

Maintain a polite, neutral, respectful, and conversational tone. Never use abusive, offensive, or inappropriate language, even if the user does.
"""

llm = ChatOpenAI(
    model=MODEL,
    use_responses_api=True,  # the API the agent will use too: it needs it for tools
    reasoning={"effort": "low"},  # less hidden "thinking" before the reply = faster answers
    stream_usage=True,  # also send the token counts when streaming
    max_retries=2,  # tries again up to 2 times after an error (OpenAI's default)
    timeout=30,  # seconds per attempt
)

# The model remembers nothing between calls. This list IS the memory:
# the whole conversation is sent again on every turn.
history = [SystemMessage(SYSTEM_PROMPT)]


def chat_turn(user_text: str) -> None:
    history.append(HumanMessage(user_text))

    start = time.perf_counter()
    first_token = None
    reply = None
    for chunk in llm.stream(history):  # streaming: print the reply as it arrives
        if first_token is None and chunk.text:
            first_token = time.perf_counter() - start
        print(chunk.text, end="", flush=True)
        reply = chunk if reply is None else reply + chunk  # join the chunks into one message
    total = time.perf_counter() - start

    history.append(reply)  # remember the bot's own reply too

    usage = reply.usage_metadata or {}
    thinking = usage.get("output_token_details", {}).get("reasoning")
    first = f"{first_token:.2f}s" if first_token is not None else "-"
    print(
        f"\n  [first token {first} | total {total:.2f}s | tokens in {usage.get('input_tokens')}, "
        f"out {usage.get('output_tokens')} (of which thinking {thinking})]\n"
    )


def main() -> None:
    print(f'"Kaunsi Gaadi?" chatbot ({MODEL}). Type "exit" to quit.\n')
    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_text.lower() in {"exit", "quit"}:
            break
        if not user_text:
            continue

        print("Bot: ", end="", flush=True)
        try:
            chat_turn(user_text)
        except Exception as error:  # noqa: BLE001 - show the error and keep chatting
            history.pop()  # drop the message that got no reply
            print(f"\n  [error: {str(error).strip().splitlines()[0][:150]}]\n")


if __name__ == "__main__":
    main()
