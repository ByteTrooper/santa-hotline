"""Assign Secret Santa pairs: everyone gives to exactly one person, nobody to themselves.

Constraints this respects:
- no self-pairs
- no repeat of a pair from last year, when last year's pairs are supplied
- deterministic for a given seed, so a rerun does not reshuffle the office

It retries random derangements and keeps the first one that satisfies every
constraint; for the group sizes an office or friend group actually has, that
lands in a handful of tries. If the constraints are impossible it says so
instead of returning a broken set.
"""

from __future__ import annotations

import random
from dataclasses import dataclass


class Impossible(Exception):
    """The constraints cannot all be satisfied for this group."""


@dataclass(frozen=True)
class Pair:
    giver: str
    receiver: str


def _derangement(names: list[str], rng: random.Random) -> list[str]:
    receivers = names[:]
    for _ in range(200):
        rng.shuffle(receivers)
        if all(a != b for a, b in zip(names, receivers)):
            return receivers
    raise Impossible("could not find a derangement")


def assign(names: list[str], previous: list[Pair] | None = None, seed: int = 7,
           max_attempts: int = 500) -> list[Pair]:
    if len(names) < 3:
        raise Impossible("a Secret Santa needs at least three people")
    if len(set(names)) != len(names):
        raise Impossible("names must be unique")

    banned = {(p.giver, p.receiver) for p in (previous or [])}
    rng = random.Random(seed)
    for _ in range(max_attempts):
        receivers = _derangement(names, rng)
        pairs = [Pair(a, b) for a, b in zip(names, receivers)]
        if not any((p.giver, p.receiver) in banned for p in pairs):
            return pairs
    raise Impossible("no valid assignment without repeating last year's pairs")


def verify(pairs: list[Pair], names: list[str], previous: list[Pair] | None = None) -> list[str]:
    """Return a list of problems; empty means the assignment is valid."""
    problems: list[str] = []
    if sorted(p.giver for p in pairs) != sorted(names):
        problems.append("every person must give exactly once")
    if sorted(p.receiver for p in pairs) != sorted(names):
        problems.append("every person must receive exactly once")
    for p in pairs:
        if p.giver == p.receiver:
            problems.append(f"{p.giver} is paired with themselves")
    for p in previous or []:
        if any(q.giver == p.giver and q.receiver == p.receiver for q in pairs):
            problems.append(f"repeat of last year's pair {p.giver} -> {p.receiver}")
    return problems
