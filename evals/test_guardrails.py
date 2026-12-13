"""Checks for the Level 6 guardrails and the tracing mask, with a fake LLM: no paid call.

Run from the repo root:   uv run pytest evals/test_guardrails.py
"""

import asyncio

import httpx
import pytest
from langchain_core.messages import AIMessage, ToolMessage
from livekit.agents import ChatContext

import agent.graph
import agent.tools
from agent.graph import MAX_MESSAGE_CHARS, run_turn
from agent.screen import Screen
from agent.tracing import mask_text
from agent.voice import CarAgent
from evals.test_voice import GO_TO_SHORTLIST, REPLY, FakeLLM

# A tool call that needs the API: get_listing for listing 777
GET_777 = AIMessage(
    "", tool_calls=[{"name": "get_listing", "args": {"listing_id": 777}, "id": "call_2"}]
)


def test_mask_hides_private_numbers():
    assert mask_text("UP14X8705 ke challan") == "[VEHICLE NO.] ke challan"
    assert mask_text("up 14 x 8705") == "[VEHICLE NO.]"
    assert mask_text("यूपी 14 एक्स 8705 के challan") == "[VEHICLE NO.] के challan"
    assert mask_text("licence UP1420190000001") == "licence [LICENCE OR CHALLAN NO.]"
    assert mask_text("call 9876543210") == "call [PHONE NO.]"
    assert mask_text("Aadhaar 1234 5678 9012") == "Aadhaar [AADHAAR NO.]"
    # What we need to read a trace stays: listing IDs, prices, km, years and dates
    kept = "listing 777, max_price 400000, 70000 km, 2014 model, 2026-12-19"
    assert mask_text(kept) == kept


def test_a_too_long_message_never_reaches_the_llm(monkeypatch):
    fake = FakeLLM(replies=[])  # any LLM call would fail: it has no reply to give
    monkeypatch.setattr(agent.graph, "llm_with_tools", fake)
    messages, _ = run_turn([], "a" * (MAX_MESSAGE_CHARS + 1), Screen(), "test")
    assert "too long" in messages[-1].text
    assert "a" * 50 not in messages[0].text  # only a note of it stays in the chat
    assert fake.chats == []


def test_a_turn_stops_calling_tools(monkeypatch):
    # The tool-calling LLM would go on for ever; after MAX_TOOL_CALLS the answering one speaks
    # Each a new message with its own call ID: the chat replaces a message with the same ID
    calls = [{**GO_TO_SHORTLIST.tool_calls[0], "id": f"call_{n}"} for n in range(5)]
    looping = FakeLLM(replies=[AIMessage("", tool_calls=[call]) for call in calls])
    answering = FakeLLM(replies=[AIMessage(REPLY)])
    monkeypatch.setattr(agent.graph, "llm_with_tools", looping)
    monkeypatch.setattr(agent.graph, "answer_now", answering)
    monkeypatch.setattr(agent.graph, "MAX_TOOL_CALLS", 2)
    messages, _ = run_turn([], "shortlist dikhao", Screen(), "test")
    assert len(looping.chats) == 2  # two tool calls, then no more
    assert messages[-1].text == REPLY


def test_a_failed_api_call_is_tried_once_more(monkeypatch):
    calls = []

    def flaky(method, path, **kwargs):
        calls.append(path)
        if len(calls) == 1:
            raise httpx.ConnectError("the API is restarting")
        return httpx.Response(200, text='{"listing_id": 777}')

    monkeypatch.setattr(agent.tools.http, "request", flaky)
    monkeypatch.setattr(agent.tools, "RETRY_WAIT", 0)
    assert agent.tools.call_api("GET", "/listings/777").status_code == 200
    assert calls == ["/listings/777", "/listings/777"]


@pytest.mark.parametrize("failure", ["no answer", "server error"])
def test_the_api_down_does_not_crash_the_turn(monkeypatch, failure):
    def down(method, path, **kwargs):
        if failure == "no answer":
            raise httpx.ConnectError("connection refused")
        return httpx.Response(500, text="Internal Server Error")

    monkeypatch.setattr(agent.tools.http, "request", down)
    monkeypatch.setattr(agent.tools, "RETRY_WAIT", 0)
    fake = FakeLLM(replies=[GET_777, AIMessage("माफ़ कीजिए, अभी जवाब नहीं मिला।")])
    monkeypatch.setattr(agent.graph, "llm_with_tools", fake)
    messages, _ = run_turn([], "pehli wali kitne saal purani hai", Screen(), "test")
    result = next(m for m in messages if isinstance(m, ToolMessage))
    assert "Error" in result.content  # the LLM was told, and the turn ended with its reply
    assert messages[-1].text == "माफ़ कीजिए, अभी जवाब नहीं मिला।"


def test_no_word_in_another_script(monkeypatch):
    # The LLM once ended a reply with a Kannada word (core check 1, 13 Dec)
    slipped = "Demo request saved, ID 116. ಭೇಟಿ"
    fake = FakeLLM(replies=[AIMessage(slipped), AIMessage(slipped)])
    monkeypatch.setattr(agent.graph, "llm_with_tools", fake)
    messages, _ = run_turn([], "Haan.", Screen(), "test")
    assert messages[-1].text.strip() == "Demo request saved, ID 116."

    # By voice, the streamed pieces are cleaned before they are spoken
    chat = ChatContext()
    chat.add_message(role="user", content="Haan.")

    async def spoken():
        return "".join([piece async for piece in CarAgent("test").llm_node(chat, [], None)])

    assert asyncio.run(spoken()).strip() == "Demo request saved, ID 116."
