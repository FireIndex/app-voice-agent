"""Level 5: the voice agent. LiveKit runs it: Deepgram turns speech into text, our LangGraph agent
(agent/graph.py) answers, and the voice in agent/speech.py speaks the answer.

LiveKit calls CarAgent.llm_node once per user turn. It runs our graph and passes on only the
LLM's words, piece by piece, so the voice can start before the reply is complete. We do not use
LiveKit's LangChain plugin: it sends the graph only the words of the chat (so the tool results
are lost), and it would speak the tools' JSON results too.

In the web app, the screen goes both ways over LiveKit RPC (Page, below): the browser sends it
after every click or sort, and the agent sends each change its tools make, at once (FR-12).

Run from the repo root, with the API running (uv run uvicorn api.main:app):
    uv run python -m agent.voice console   # talk through this computer's mic and speakers
    uv run python -m agent.voice dev       # wait for visitors of the web app (LiveKit Cloud)
"""

import asyncio
import logging

from langchain_core.messages import AIMessageChunk
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    ChatMessage,
    JobContext,
    JobProcess,
    cli,
    llm,
    room_io,
)
from livekit.plugins import silero

from agent.graph import graph, too_long, turn_start, without_other_scripts
from agent.screen import Screen, apply_change
from agent.speech import make_noise_filter, make_stt, make_tts
from agent.tools import API_URL, api_is_up
from agent.tracing import mask_text

# The same first words as the web app's chat (demo story, step 1)
GREETING = "नमस्ते! किस city में और कितने budget तक की गाड़ी दिखाऊँ?"

logger = logging.getLogger("voice")


class GraphLLM(llm.LLM):
    """A stand-in. LiveKit answers a turn only when the session has an LLM, but our LLM sits
    inside the graph, which CarAgent.llm_node runs. So this one is never called."""

    def chat(self, **kwargs):
        raise NotImplementedError("CarAgent.llm_node runs the graph")


class Page:
    """The visitor's browser in the LiveKit room. The agent sends it each new screen."""

    def __init__(self, room: rtc.Room, identity: str) -> None:
        self.room = room
        self.identity = identity  # the visitor's participant
        self.loop = asyncio.get_running_loop()  # LiveKit's event loop
        self.in_order = asyncio.Lock()  # screens reach the page in the order they were made

    def show(self, screen: Screen) -> None:
        """Sends a screen. The tools run in a worker thread, so the RPC goes to LiveKit's loop."""
        asyncio.run_coroutine_threadsafe(self.send(screen.model_dump_json()), self.loop)

    async def send(self, screen_json: str) -> None:
        async with self.in_order:
            try:
                await self.room.local_participant.perform_rpc(
                    destination_identity=self.identity, method="show_screen", payload=screen_json
                )
            except rtc.RpcError as error:  # the page may have closed: the reply is still spoken
                logger.warning("the page did not take the screen: %s", error.message)


class CarAgent(Agent):
    """One voice chat. It keeps the whole chat and the screen, like agent/server.py does."""

    def __init__(self, session_id: str) -> None:
        super().__init__(instructions="")  # the graph has its own system prompt
        self.session_id = session_id
        self.messages = []  # the whole chat, tool calls and results included
        self.screen = Screen()
        self.heard = set()  # IDs of LiveKit's user messages that our chat already has
        self.page = None  # the visitor's browser; none in console mode

    def change_screen(self, change: dict) -> None:
        """The tools call this with each screen change. The page gets it at once (FR-12)."""
        self.screen = apply_change(self.screen, change)
        logger.info("screen change: %s", change)
        if self.page:
            self.page.show(self.screen)

    def set_screen(self, call: rtc.RpcInvocationData) -> str:
        """The page calls this after every click or sort: the browser owns the screen."""
        self.screen = Screen.model_validate_json(call.payload)
        return "ok"

    async def llm_node(self, chat_ctx, tools, model_settings):
        """One turn: runs the graph and yields the LLM's words as they come."""
        # The user's words the graph has not seen. LiveKit stops a turn when the user speaks
        # again; that turn's words never reached our chat, so they come again now.
        new = [m for m in chat_ctx.messages() if m.role == "user" and m.id not in self.heard]
        user_text = " ".join(m.text_content or "" for m in new).strip()
        if not user_text:
            return
        logger.info("user: %s", mask_text(user_text))  # no vehicle or phone number in the log

        refusal = too_long(user_text)  # a long message gets a fixed reply, no LLM call
        if refusal:
            self.messages += refusal
            self.heard.update(m.id for m in new)
            yield refusal[-1].text
            return

        graph_input, config = turn_start(
            self.messages, user_text, self.screen, self.session_id, self.change_screen, "voice"
        )
        chat = graph_input["messages"]
        modes = ["messages", "values"]  # the LLM's words as they come, and the chat after each step
        async for mode, data in graph.astream(graph_input, config, stream_mode=modes):
            if mode == "values":
                chat = data["messages"]
                continue
            piece, step = data
            # Speak only the LLM's own words: this stream also carries the tools' JSON results
            if step["langgraph_node"] == "llm" and isinstance(piece, AIMessageChunk):
                words = without_other_scripts(piece.text)  # never speak a Kannada or Gujarati word
                if words:
                    yield words

        # Saved only after the whole turn, so a stopped turn leaves no half step in the chat
        self.messages = chat
        self.heard.update(m.id for m in new)
        logger.info("agent: %s", mask_text(chat[-1].text))


class TurnTimes:
    """Logs where the time went in each turn. LiveKit measures it on each chat message."""

    def __init__(self) -> None:
        self.user_stopped_at = None  # when the user stopped speaking in the last turn

    def log(self, event) -> None:
        """Called for each item LiveKit adds to its chat."""
        message = event.item
        if not isinstance(message, ChatMessage):  # a handoff to our agent comes here too
            return
        times = message.metrics
        if message.role == "user":
            self.user_stopped_at = times.get("stopped_speaking_at")
            logger.info(
                "time: words %s after speech, turn ended %s after speech",
                seconds(times.get("transcription_delay")),
                seconds(times.get("end_of_turn_delay")),
            )
        elif (
            message.role == "assistant" and self.user_stopped_at and "started_speaking_at" in times
        ):
            logger.info(
                "time: agent spoke %s after the user stopped (graph's first words %s, voice %s)",
                seconds(times["started_speaking_at"] - self.user_stopped_at),
                seconds(times.get("llm_node_ttft")),
                seconds(times.get("tts_node_ttfb")),
            )


def seconds(value: float | None) -> str:
    """1.234 -> "1.2 s"; a time LiveKit did not measure -> "?"."""
    return "?" if value is None else f"{value:.1f} s"


async def connect_page(ctx: JobContext, agent: CarAgent) -> None:
    """Links the agent and the visitor's browser, and takes the screen the page shows now."""
    visitor = await ctx.wait_for_participant()
    ctx.room.local_participant.register_rpc_method("set_screen", agent.set_screen)
    agent.page = Page(ctx.room, visitor.identity)
    # The page may show results from typed chat already, so "pehli wali" means its first card
    try:
        screen_json = await ctx.room.local_participant.perform_rpc(
            destination_identity=visitor.identity, method="get_screen", payload=""
        )
        agent.screen = Screen.model_validate_json(screen_json)
    except rtc.RpcError as error:  # an old page without get_screen: start with an empty screen
        logger.warning("the page did not send its screen: %s", error.message)


server = AgentServer()


def prewarm(proc: JobProcess) -> None:
    """Runs once per process, before any session: loading the VAD model takes a moment."""
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    """Runs once for each room (one visitor). LiveKit calls it when someone joins."""
    session = AgentSession(
        stt=make_stt(),
        llm=GraphLLM(),
        tts=make_tts(),
        vad=ctx.proc.userdata["vad"],  # Silero, on this computer: is someone speaking?
        turn_handling={
            "turn_detection": "vad",  # the user's turn ends after a silence (no extra model)
            # Seconds of silence before the agent answers. The user's recorded lines pause 0.7-0.9 s
            # in the middle: 0.5 and 0.7 cut them into two turns (13 Dec)
            "endpointing": {"min_delay": 1.0},
            "interruption": {
                "mode": "vad",  # the user's voice stops the agent's speech
                # ... but only once Deepgram heard a word: a cough, a door or traffic never does
                "min_words": 1,
            },
            # LiveKit could start the LLM before the user has finished. Our tools change the
            # screen and save visits, so a half sentence must never run them.
            "preemptive_generation": {"enabled": False},
        },
    )
    session.on("conversation_item_added", TurnTimes().log)
    agent = CarAgent(session_id=ctx.room.name)  # one room per visitor, so its name is the session
    if not ctx.is_fake_job():  # console mode has no browser
        await connect_page(ctx, agent)
    # The visitor's mic is cleaned before the VAD and Deepgram hear it (a TV, people nearby)
    mic = room_io.AudioInputOptions(noise_cancellation=make_noise_filter())
    # record=False: no audio or transcript is uploaded to LiveKit (plan: audio is not saved)
    await session.start(
        agent=agent,
        room=ctx.room,
        room_options=room_io.RoomOptions(audio_input=mic),
        record=False,
    )
    await session.say(GREETING)


if __name__ == "__main__":
    if not api_is_up():
        print(f"The API is not running at {API_URL}. Start it first:")
        print("  uv run uvicorn api.main:app")
    else:
        cli.run_app(server)
