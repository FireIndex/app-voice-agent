"""Checks for the voice agent's turn (agent/voice.py), with a fake LLM: no paid call, no API.

Run from the repo root:   uv run pytest evals/test_voice.py
"""

import asyncio
import json
import logging
import os
import uuid
from types import SimpleNamespace

import jwt
import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from livekit.agents import AgentHandoff, AgentSession, ChatContext, ChatMessage
from pydantic import Field

import agent.graph
from agent.screen import Screen
from agent.server import app
from agent.voice import CarAgent, GraphLLM, Page, TurnTimes
from api.search_listings import SearchFilters

# A tool call that needs no API: update_ui going to the shortlist page
GO_TO_SHORTLIST = AIMessage(
    "",
    tool_calls=[
        {"name": "update_ui", "args": {"action": "go_to_page", "page": "shortlist"}, "id": "call_1"}
    ],
)
REPLY = "आपकी shortlist खुल गई है।"


class FakeLLM(BaseChatModel):
    """Gives its replies in order, each as one streamed piece, and keeps the chats it got."""

    replies: list[AIMessage]
    chats: list[list] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "fake"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.chats.append(messages)
        return ChatResult(generations=[ChatGeneration(message=self.replies.pop(0))])

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        self.chats.append(messages)
        reply = self.replies.pop(0)
        tool_calls = [
            {"name": call["name"], "args": json.dumps(call["args"]), "id": call["id"]}
            for call in reply.tool_calls
        ]
        yield ChatGenerationChunk(
            message=AIMessageChunk(content=reply.content, tool_call_chunks=tool_calls)
        )


@pytest.fixture
def fake_llm(monkeypatch):
    """Puts a fake LLM in the graph, for one test."""
    fake = FakeLLM(replies=[GO_TO_SHORTLIST, AIMessage(REPLY)])
    monkeypatch.setattr(agent.graph, "llm_with_tools", fake)
    return fake


def test_only_the_llm_words_are_spoken(fake_llm):
    """LiveKit gets the reply's words, never the tool's result. Our chat keeps the result."""

    async def one_turn():
        car_agent = CarAgent(session_id="test")
        async with AgentSession(llm=GraphLLM()) as session:
            await session.start(car_agent)
            result = await session.run(user_input="shortlist dikhao")
        return car_agent, result

    car_agent, result = asyncio.run(one_turn())

    spoken = result.expect.next_event().is_message(role="assistant").event().item
    assert spoken.text_content == REPLY
    result.expect.no_more_events()
    # The tool result stays in our chat, so the next turn knows it
    tool_results = [m.content for m in car_agent.messages if isinstance(m, ToolMessage)]
    assert tool_results == ["OK"]
    assert car_agent.screen.page == "shortlist"


def test_a_stopped_turn_comes_again(fake_llm):
    """When the user speaks again and the turn stops, its words go with the next turn."""
    car_agent = CarAgent(session_id="test")
    chat = ChatContext()
    chat.add_message(role="user", content="Delhi mein")

    async def first_words():
        turn = car_agent.llm_node(chat, [], None)
        await anext(turn)  # the LLM has started to speak...
        await turn.aclose()  # ...and the user speaks again: LiveKit stops the turn

    async def whole_turn():
        return [piece async for piece in car_agent.llm_node(chat, [], None)]

    fake_llm.replies = [AIMessage("Budget?"), AIMessage(REPLY)]
    asyncio.run(first_words())
    assert car_agent.messages == []  # the stopped turn left nothing in our chat

    chat.add_message(role="user", content="4 lakh tak")
    assert asyncio.run(whole_turn()) == [REPLY]
    user_words = [m.content for m in fake_llm.chats[-1] if m.type == "human"]
    assert user_words == ["Delhi mein 4 lakh tak"]


def test_turn_times(caplog):
    """The time log skips items that are not messages, such as the handoff at the start."""
    turn_times = TurnTimes()
    user = ChatMessage(role="user", content=["4 lakh tak"], metrics={"stopped_speaking_at": 10.0})
    agent_reply = ChatMessage(
        role="assistant", content=["5 cars मिलीं।"], metrics={"started_speaking_at": 13.25}
    )
    with caplog.at_level(logging.INFO, logger="voice"):
        for item in [AgentHandoff(new_agent_id="car_agent"), user, agent_reply]:
            turn_times.log(SimpleNamespace(item=item))
    assert "agent spoke 3.2 s after the user stopped" in caplog.text


def test_voice_token_opens_only_its_own_room():
    """The browser's pass names its session's room and nothing else (no paid call)."""
    session_id = str(uuid.uuid4())
    response = TestClient(app).post("/voice-token", json={"session_id": session_id})
    assert response.status_code == 200
    reply = response.json()
    assert reply["url"].startswith("wss://")
    claims = jwt.decode(reply["token"], os.environ["LIVEKIT_API_SECRET"], algorithms=["HS256"])
    assert claims["video"]["room"] == session_id
    assert claims["video"]["roomJoin"] is True
    assert claims["sub"] == f"visitor-{session_id}"


def test_voice_token_needs_a_uuid():
    """Any other room name is refused, so a page cannot ask for someone else's room."""
    for bad in ["", "console", "../admin", "1b4e28ba-2fa1-41d2-883f"]:
        response = TestClient(app).post("/voice-token", json={"session_id": bad})
        assert response.status_code == 422


def test_screens_reach_the_page_in_order():
    """Tools change the screen from a worker thread; the page gets each screen, in order."""
    sent = []

    class FakeBrowser:  # stands in for room.local_participant
        async def perform_rpc(self, *, destination_identity, method, payload):
            page = json.loads(payload)["page"]
            await asyncio.sleep(0.05 if page == "shortlist" else 0)  # the first one is slower
            sent.append((destination_identity, method, page))
            return "ok"

    async def two_changes():
        car_agent = CarAgent(session_id="test")
        car_agent.page = Page(SimpleNamespace(local_participant=FakeBrowser()), "visitor-1")
        for page in ["shortlist", "compare"]:  # as update_ui does, in the graph's worker thread
            change = {"action": "go_to_page", "page": page}
            await asyncio.to_thread(car_agent.change_screen, change)
        await asyncio.sleep(0.2)  # let the RPCs finish

    asyncio.run(two_changes())
    assert sent == [
        ("visitor-1", "show_screen", "shortlist"),
        ("visitor-1", "show_screen", "compare"),
    ]


def test_a_manual_sort_reaches_the_next_turn(fake_llm):
    """Core check 2 by voice: after a sort by km on the page, "pehli wali" is listing 24."""
    car_agent = CarAgent(session_id="test")
    search = SearchFilters(city=["New Delhi"], max_price=400000, sort_by="km")
    by_km = Screen(page="results", search=search, total_found=5, results=[24, 777, 561, 848, 828])
    assert car_agent.set_screen(SimpleNamespace(payload=by_km.model_dump_json())) == "ok"

    chat = ChatContext()
    chat.add_message(role="user", content="pehli wali kitne km chali?")
    fake_llm.replies = [AIMessage(REPLY)]

    async def one_turn():
        return [piece async for piece in car_agent.llm_node(chat, [], None)]

    asyncio.run(one_turn())
    screen_note = fake_llm.chats[-1][-2].content  # just before the user's words
    assert "sorted by km driven, lowest first" in screen_note
    assert "in order: 1. listing 24, 2. listing 777" in screen_note
