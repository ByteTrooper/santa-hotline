"""Turn one call's turns into a wishlist, and say plainly what is missing.

This is deliberately rule-based rather than a model call: the organiser needs
to know why a value was read the way it was, and a rule that misses a field can
say so. Anything the rules cannot fill is left empty and listed in `missing`,
which the organiser sees on the review page.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

from .transcript import Turn, reply_after, user_turns

_NUMBER_WORDS = {
    "five hundred": 500, "a thousand": 1000, "one thousand": 1000, "two thousand": 2000,
    "fifteen hundred": 1500, "two fifty": 250, "five fifty": 550, "seven fifty": 750,
    "eight hundred": 800, "nine hundred": 900, "twelve hundred": 1200,
}
_BUDGET = re.compile(r"(?:₹|rs\.?|inr|rupees?)?\s*(\d[\d,]*)\s*(k|thousand|hundred)?", re.IGNORECASE)
_AVOID_HINTS = ("don't want", "do not want", "not want", "avoid", "nothing", "hate")
_YES = {"yes", "yeah", "yep", "correct", "that's right", "thats right", "right", "perfect"}
_IDEA_HINTS = (
    "would love", "i'd love", "id love", "i like", "i'd like", "id like", "want",
    "could use", "gift", "book", "headphone", "coffee", "chocolate", "plant", "game",
    "shirt", "socks", "mug", "watch", "perfume", "keyboard", "mouse", "speaker",
)
_FILLER = {"maybe", "something", "anything", "stuff", "things", "nothing really", "not really", "surprise me"}
_LEAD_IN = re.compile(
    r"^(?:and |or |also |honestly |please |maybe )*"
    r"(?:i'd love|i would love|i'd like|i would like|i want|i like|could use|would love)\s+"
    r"(?:a |an |the )?",
    re.IGNORECASE,
)
_NAME_STOP = {"hi", "hello", "hey", "my", "name", "is", "i'm", "im", "it's", "its", "this", "here",
              "yeah", "yes", "no", "nope", "nah", "none", "skip", "later", "why", "what"}


@dataclass
class Wishlist:
    name: str = ""
    budget_inr: int | None = None
    ideas: list[str] = field(default_factory=list)
    avoid: str = ""
    missing: list[str] = field(default_factory=list)
    transcript: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip(" .!?")


def _name_from(turns: list[Turn]) -> str:
    answer = reply_after(turns, ("your first name", "your name", "who am i speaking", "name?"))
    if not answer:
        return ""
    for word in re.findall(r"[A-Za-z][A-Za-z'\-]*", _clean(answer)):
        low = word.lower()
        if low in _NAME_STOP or len(word) < 2:
            continue
        return word.capitalize()
    return ""


def _budget_candidates(text: str) -> list[int]:
    """Every budget-shaped number in one answer, in the order it was said.

    Callers correct themselves forward ("maybe a thousand? actually eight
    hundred"), so the caller of this function takes the last usable value.
    """
    low = text.lower()
    found: list[tuple[int, int]] = []
    for phrase, value in _NUMBER_WORDS.items():
        start = low.find(phrase)
        if start >= 0:
            found.append((start, value))
    for match in _BUDGET.finditer(low):
        digits = match.group(1).replace(",", "")
        if not digits:
            continue
        value = int(digits)
        unit = (match.group(2) or "").lower()
        if unit in ("k", "thousand"):
            value *= 1000
        elif unit == "hundred":
            value *= 100
        if 50 <= value <= 100_000:
            found.append((match.start(), value))
    return [value for _, value in sorted(found)]


def _budget_from(turns: list[Turn]) -> int | None:
    answer = reply_after(turns, ("budget", "spend", "rupees", "how much"))
    if answer:
        candidates = _budget_candidates(answer)
        if candidates:
            return candidates[-1]
    for text in user_turns(turns):
        candidates = _budget_candidates(text)
        if candidates:
            return candidates[-1]
    return None


def _avoid_from(turns: list[Turn]) -> str:
    for i, turn in enumerate(turns):
        if turn.speaker != "assistant":
            continue
        low = turn.text.lower()
        if any(hint in low for hint in ("avoid", "don't want", "not want", "rather not", "not get")):
            for nxt in turns[i + 1:]:
                if nxt.speaker != "user":
                    continue
                text = _clean(re.split(r"(?<=[.!?])\s+", nxt.text)[0])
                if text.lower() in _YES or len(text) < 3:
                    continue
                return text
            return ""
    return ""


def _ideas_from(turns: list[Turn], taken: set[str]) -> list[str]:
    ideas: list[str] = []
    for text in user_turns(turns):
        clean = _clean(text)
        low = clean.lower()
        if low in _YES or clean in taken or len(clean) < 4:
            continue
        if any(hint in low for hint in _AVOID_HINTS):
            continue
        if not any(hint in low for hint in _IDEA_HINTS):
            continue
        for piece in re.split(r"(?<=[.!?])\s+|\s*(?:,| and | also | plus | maybe )\s*", clean):
            piece = _LEAD_IN.sub("", _clean(piece))
            piece = _clean(piece)
            if len(piece) < 4 or piece.lower() in _YES:
                continue
            if piece.lower().strip(".") in _FILLER:
                continue
            if piece.lower().startswith(("i ", "i'", "honestly", "whatever")):
                continue  # a sentence about the caller, not a gift
            if piece not in ideas:
                ideas.append(piece)
    return ideas[:3]


def from_turns(turns: list[Turn], transcript: str = "") -> Wishlist:
    name = _name_from(turns)
    budget = _budget_from(turns)
    avoid = _avoid_from(turns)
    taken = {name, avoid} - {""}
    ideas = _ideas_from(turns, taken)

    missing: list[str] = []
    if not name:
        missing.append("name")
    if budget is None:
        missing.append("budget")
    if len(ideas) < 2:
        missing.append("gift ideas (fewer than two heard)")
    if not avoid:
        missing.append("nothing-to-avoid answer (optional)")

    return Wishlist(name=name, budget_inr=budget, ideas=ideas, avoid=avoid,
                    missing=missing, transcript=transcript)
