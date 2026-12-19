"""Parse a Bolna execution transcript into turns.

Bolna returns the transcript as plain text, one turn per line, like:

    assistant: Hi! This is the Secret Santa Hotline.
    user: Hi, I'm Priya.

Older executions sometimes use "bot:" or "agent:" for the assistant and
"caller:" for the user, so all of those are accepted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_SPEAKER = re.compile(r"^\s*(assistant|agent|bot|user|caller|human)\s*:\s*(.*)$", re.IGNORECASE)
_ASSISTANT = {"assistant", "agent", "bot"}


@dataclass(frozen=True)
class Turn:
    speaker: str  # "assistant" or "user"
    text: str


def parse(transcript: str) -> list[Turn]:
    """Return the transcript as a list of turns, in order.

    Lines that do not start with a known speaker are appended to the previous
    turn, because Bolna wraps long turns across lines.
    """
    turns: list[Turn] = []
    for raw in (transcript or "").splitlines():
        match = _SPEAKER.match(raw)
        if match:
            who = "assistant" if match.group(1).lower() in _ASSISTANT else "user"
            text = match.group(2).strip()
            if text:
                turns.append(Turn(who, text))
        elif raw.strip() and turns:
            last = turns[-1]
            turns[-1] = Turn(last.speaker, f"{last.text} {raw.strip()}".strip())
    return turns


def user_turns(turns: list[Turn]) -> list[str]:
    return [t.text for t in turns if t.speaker == "user"]


def reply_after(turns: list[Turn], question_contains: tuple[str, ...]) -> str | None:
    """First user turn that follows an assistant turn containing any of the phrases."""
    for i, turn in enumerate(turns):
        if turn.speaker != "assistant":
            continue
        low = turn.text.lower()
        if not any(q in low for q in question_contains):
            continue
        for nxt in turns[i + 1:]:
            if nxt.speaker == "user":
                return nxt.text
    return None
