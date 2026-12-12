"""Stream the voice test clips through the voice agent's speech-to-text, as if spoken live.

Run from the repo root:   uv run python -m evals.check_stt_stream

It uses make_stt() from agent/speech.py, so it tests the agent's own Deepgram settings. Each
clip is sent at real speed, 20 ms at a time, then 1.5 s of silence. It prints what Deepgram
heard, the language it named, and how long after the end of speech the last words arrived.
Costs about $0.006 per minute of audio (Deepgram credit); the 7 clips are under a minute.
"""

import asyncio
import time

import av
import numpy as np
from livekit import rtc
from livekit.agents import stt
from livekit.agents.utils import http_context

from agent.speech import make_stt
from evals.check_stt import AUDIO_TYPES, CLIPS_DIR, EXPECTED

RATE = 16000  # samples a second, what Deepgram gets from the agent too
FRAME = RATE // 50  # 20 ms of audio
SILENCE_AFTER = 1.5  # seconds of silence after each clip, as when the user stops talking


def read_clip(path) -> np.ndarray:
    """The clip as 16-bit mono samples at RATE."""
    resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
    pieces = []
    with av.open(str(path)) as container:
        for frame in container.decode(audio=0):
            pieces += [out.to_ndarray().reshape(-1) for out in resampler.resample(frame)]
    pieces += [out.to_ndarray().reshape(-1) for out in resampler.resample(None)]  # the rest
    return np.concatenate(pieces)


def speech_end(samples: np.ndarray) -> float:
    """Seconds from the start to the last loud 20 ms: clips end with some silence."""
    loud = [i for i in range(0, len(samples), FRAME) if np.abs(samples[i : i + FRAME]).max() > 1000]
    return (loud[-1] + FRAME) / RATE if loud else 0.0


async def stream_clip(path) -> tuple[str, list[str], float]:
    """Send one clip live. Returns the text, the languages named, and the delay in seconds."""
    samples = read_clip(path)
    samples = np.concatenate([samples, np.zeros(int(SILENCE_AFTER * RATE), dtype=np.int16)])
    stream = make_stt().stream()
    texts, languages, last_final = [], [], None

    async def listen():
        nonlocal last_final
        async for event in stream:
            if event.type == stt.SpeechEventType.FINAL_TRANSCRIPT and event.alternatives[0].text:
                texts.append(event.alternatives[0].text)
                languages.append(str(event.alternatives[0].language))
                last_final = time.perf_counter()

    listener = asyncio.create_task(listen())
    start = time.perf_counter()
    for number, i in enumerate(range(0, len(samples), FRAME)):
        # Wait until this frame's real time, so Deepgram gets the audio at speaking speed
        await asyncio.sleep(max(0.0, start + number * FRAME / RATE - time.perf_counter()))
        chunk = samples[i : i + FRAME]
        stream.push_frame(rtc.AudioFrame(chunk.tobytes(), RATE, 1, len(chunk)))
    stream.end_input()
    await listener

    spoken_until = start + speech_end(samples)
    delay = (last_final - spoken_until) if last_final else float("nan")
    return " ".join(texts), languages, delay


async def main() -> None:
    http_context._new_session_ctx()  # LiveKit makes this inside a job; a script makes its own
    clips = [path for path in CLIPS_DIR.rglob("*") if path.suffix.lower() in AUDIO_TYPES]
    clips.sort(key=lambda path: (path.stem, path.parent.name))
    for clip in clips:
        heard, languages, delay = await stream_clip(clip)
        print(f"\n{clip.parent.name}/{clip.name}")
        print(f"  said:  {EXPECTED.get(clip.stem, '(not in the script)')}")
        print(f"  heard: {heard}")
        print(f"  languages: {', '.join(languages)}; last words {delay:.2f} s after speech ended")
    await http_context._close_http_ctx()


if __name__ == "__main__":
    asyncio.run(main())
