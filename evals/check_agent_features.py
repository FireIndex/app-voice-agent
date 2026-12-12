"""Level 5: does the agent's own LLM pick the right feature names for check_feature?

evals/check_features.py tests pick_features in the API. The agent does not use it: its LLM
picks the names itself, as the check_feature tool's argument. This test runs the same cases
(feature_words.txt) through the agent's first step, with its real system prompt and tools.

Run from the repo root:   uv run python -m evals.check_agent_features low       (all cases)
                          uv run python -m evals.check_agent_features medium 10 (first 10)

The first word is the reasoning effort ("none", "low" or "medium"). Each case is one LLM call
with the whole prompt and the tool schemas, so all cases cost a few cents. A case passes when
the names sent to check_feature are exactly the wanted ones; a trap passes when none are sent.
"""

import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from langchain_core.messages import HumanMessage, SystemMessage

import agent.graph
from agent.screen import Screen, describe_screen
from evals.check_features import read_cases

# Every question is about listing 777, open on the screen, as after "pehli wali dikhao"
SCREEN = Screen(page="listing", results=[777, 561, 24, 848, 828], open_listing=777)


def agent_pick(words: str) -> dict:
    """One case: the names the agent sends to check_feature, its tools, time and tokens."""
    chat = [SystemMessage(describe_screen(SCREEN)), HumanMessage(f"Listing 777 mein: {words}")]
    start = time.perf_counter()
    reply = agent.graph.call_llm({"messages": chat})["messages"][0]
    calls = reply.tool_calls
    names = {
        name
        for call in calls
        if call["name"] == "check_feature"
        for name in call["args"].get("feature_names", [])
    }
    return {
        "names": sorted(names),
        "tools": [call["name"] for call in calls] or ["(no tool, a reply)"],
        "seconds": time.perf_counter() - start,
        "tokens_in": reply.usage_metadata["input_tokens"],
        # OpenAI keeps the same start of a prompt for a while: those tokens cost less
        "tokens_cached": reply.usage_metadata.get("input_token_details", {}).get("cache_read", 0),
        "tokens_out": reply.usage_metadata["output_tokens"],
    }


def main() -> None:
    effort = sys.argv[1]
    cases = read_cases()
    if len(sys.argv) > 2:
        cases = cases[: int(sys.argv[2])]
    agent.graph.llm_with_tools = agent.graph.make_llm(effort)

    # 4 calls at a time: about 2 minutes for all. More at once makes each call slower.
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(agent_pick, [words for words, _ in cases]))

    misses = 0
    for (words, name), result in zip(cases, results, strict=True):
        wanted = [name] if name else []  # nothing after "=": pick nothing
        if result["names"] == wanted:
            print(f"ok    {words!r} -> {result['names']}")
        else:
            misses += 1
            print(f"MISS  {words!r} -> {result['names']}, wanted {wanted}, tools {result['tools']}")

    times = sorted(result["seconds"] for result in results)
    tokens_in = sum(result["tokens_in"] for result in results)
    tokens_out = sum(result["tokens_out"] for result in results)
    tokens_cached = sum(result["tokens_cached"] for result in results)
    print(f"\nEffort {effort}: {len(cases) - misses} of {len(cases)} right, {misses} misses.")
    print(f"Seconds a call: median {statistics.median(times):.1f}, slowest {times[-1]:.1f}")
    # $0.10 / $0.50 per 1M tokens (.env.example); cached input costs less, so this is the most
    print(f"Tokens: {tokens_in} in ({tokens_cached} cached), {tokens_out} out")
    print(f"Cost: at most ${tokens_in / 1e7 + tokens_out / 2e6:.3f}, less for the cached tokens")


if __name__ == "__main__":
    main()
