"""Level 4: the agent's web server. The web app sends each typed chat message here.

Run from the repo root, in a second terminal (the API must run too, it serves the web app):
    uv run uvicorn api.main:app                   # the API and the web app, port 8000
    uv run uvicorn agent.server:app --port 8001   # this server
Then open http://127.0.0.1:8000

Each request brings the user's words and the screen as the browser shows it now, so manual
sorts and clicks count (FR-9). The reply brings the bot's words and the new screen.
In week 4 the voice agent (LiveKit) takes over this job.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agent.graph import run_turn
from agent.screen import Screen

app = FastAPI(title="Kaunsi Gaadi? agent")

# The web app comes from the API (port 8000), a different origin, so the browser asks this
# server first. Allow a page from any port on this computer. Week 6 hosting sets the real one.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(127\.0\.0\.1|localhost):\d+",
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)

# Session ID -> the chat so far, tool calls and results included. In memory only: a demo has
# few visitors, and a restart starts every chat again.
CHATS: dict[str, list] = {}


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, description="Made by the browser when the page opens")
    text: str = Field(min_length=1, max_length=1000)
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
