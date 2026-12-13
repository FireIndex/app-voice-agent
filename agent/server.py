"""Level 4: the agent's web server. The web app sends each typed chat message here.

Run from the repo root, in a second terminal (the API must run too, it serves the web app):
    uv run uvicorn api.main:app                   # the API and the web app, port 8000
    uv run uvicorn agent.server:app --port 8001   # this server
Then open http://127.0.0.1:8000

Each request brings the user's words and the screen as the browser shows it now, so manual
sorts and clicks count (FR-9). The reply brings the bot's words and the new screen.

Level 5: POST /voice-token gives the browser a LiveKit pass for its own room, so it can talk to
the voice agent (agent/voice.py), which must run too: uv run python -m agent.voice dev
"""

import os
from datetime import timedelta

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from livekit import api
from pydantic import BaseModel, Field

from agent.graph import run_turn
from agent.screen import Screen

app = FastAPI(title="Kaunsi Gaadi? agent")

# The web app comes from the API (port 8000), a different origin, so the browser asks this
# server first. Allow a page from this computer, or from a phone on the same Wi-Fi (a home
# network address), on any port: the same rule as in api/main.py. Week 6 hosting sets the
# real address.
LOCAL_PAGES = (
    r"http://(127\.0\.0\.1|localhost"
    r"|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+):\d+"
)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=LOCAL_PAGES,
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)

# Session ID -> the chat so far, tool calls and results included. In memory only: a demo has
# few visitors, and a restart starts every chat again.
CHATS: dict[str, list] = {}


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, description="Made by the browser when the page opens")
    # Over MAX_MESSAGE_CHARS (1,000) run_turn answers kindly, without the LLM. Bodies longer
    # than this are refused at the door with a 422.
    text: str = Field(min_length=1, max_length=10_000)
    screen: Screen


class ChatReply(BaseModel):
    reply: str
    screen: Screen


@app.post("/chat")
def chat(request: ChatRequest) -> ChatReply:
    """One chat turn: the agent replies and may change the screen."""
    messages = CHATS.get(request.session_id, [])
    messages, screen = run_turn(messages, request.text, request.screen, request.session_id)
    CHATS[request.session_id] = messages
    return ChatReply(reply=messages[-1].text, screen=screen)


# A UUID, such as 1b4e28ba-2fa1-41d2-883f-0016d3cca427, which crypto.randomUUID() makes
UUID = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"


class TokenRequest(BaseModel):
    session_id: str = Field(pattern=UUID)  # random, so no one can guess another visitor's room


class VoiceToken(BaseModel):
    url: str  # the LiveKit Cloud project, wss://...
    token: str


@app.post("/voice-token")
def voice_token(request: TokenRequest) -> VoiceToken:
    """A LiveKit pass that lets the browser join only the room named after its session."""
    token = (
        api.AccessToken()  # signed with LIVEKIT_API_KEY and LIVEKIT_API_SECRET from .env
        .with_identity(f"visitor-{request.session_id}")
        .with_grants(api.VideoGrants(room_join=True, room=request.session_id))
        .with_ttl(timedelta(hours=1))
        .to_jwt()
    )
    return VoiceToken(url=os.environ["LIVEKIT_URL"], token=token)
