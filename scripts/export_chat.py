"""Save a Claude Code chat as a readable Markdown file in notes/chats/ (not committed).

Run from the repo root:
    uv run python scripts/export_chat.py <path to the chat .jsonl file>

Claude Code keeps every chat as one .jsonl file in
C:/Users/<you>/.claude/projects/<project folder>/.
Only your messages and Claude's replies are saved. Tool calls, tool output and
Claude's thinking are left out, so the file stays short enough to read.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

NOTES_DIR = Path(__file__).parent.parent / "notes" / "chats"
# Text that the app adds to your messages (you did not type it)
ADDED_BY_APP = re.compile(r"<(system-reminder|ide_[a-z_]+)>.*?</\1>", re.DOTALL)


def message_text(entry: dict) -> str:
    content = entry["message"]["content"]
    if isinstance(content, str):
        return content
    return "\n\n".join(block["text"] for block in content if block.get("type") == "text")


def local_time(timestamp: str) -> str:
    """'2026-12-05T04:13:01.134Z' -> '2026-12-05 09:43' in your computer's time zone."""
    utc = datetime.fromisoformat(timestamp)
    return utc.astimezone().strftime("%Y-%m-%d %H:%M")


def main() -> None:
    chat_file = Path(sys.argv[1])
    parts = []
    first_time = ""
    for line in chat_file.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        # Keep only real messages: skip app notes and the automatic chat summary
        if entry.get("type") not in ("user", "assistant"):
            continue
        if entry.get("isMeta") or entry.get("isCompactSummary"):
            continue
        text = ADDED_BY_APP.sub("", message_text(entry)).strip()
        if not text:
            continue
        when = local_time(entry["timestamp"])
        first_time = first_time or when
        who = "You" if entry["type"] == "user" else "Claude"
        # A line and a bold name, because replies have their own ## headings
        parts.append(f"---\n\n**{who}** ({when})\n\n{text}\n")

    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    out_file = NOTES_DIR / f"{first_time[:10]}-{chat_file.stem[:8]}.md"
    header = f"# Chat {chat_file.stem}\n\nSaved from {chat_file.name}.\n\n"
    out_file.write_text(header + "\n".join(parts), encoding="utf-8")
    print(f"Saved {len(parts)} messages to {out_file}")


if __name__ == "__main__":
    main()
