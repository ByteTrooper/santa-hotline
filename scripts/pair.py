#!/usr/bin/env python3
"""Turn data/wishlists.json into data/pairs.json, refusing to emit a broken set.

Anyone whose call was too patchy to use (no name, or fewer than two gift ideas)
is held out of the draw and listed as needing a follow-up, rather than being
given a pair nobody can buy for.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from santa.pairing import Impossible, Pair, assign, verify  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--previous", default="data/previous_pairs.json",
                    help="last year's pairs, to avoid repeating them")
    args = ap.parse_args()

    wishlists = json.loads((ROOT / "data/wishlists.json").read_text())
    ready, held = [], []
    for record in wishlists:
        usable = record["name"] and len(record["ideas"]) >= 2 and record["budget_inr"]
        (ready if usable else held).append(record)

    previous: list[Pair] = []
    previous_path = ROOT / args.previous
    if previous_path.exists():
        previous = [Pair(p["giver"], p["receiver"]) for p in json.loads(previous_path.read_text())]

    names = [r["name"] for r in ready]
    try:
        pairs = assign(names, previous=previous, seed=args.seed)
    except Impossible as exc:
        raise SystemExit(f"cannot draw: {exc}")

    problems = verify(pairs, names, previous)
    if problems:
        raise SystemExit("refusing to write an invalid draw: " + "; ".join(problems))

    out = {
        "seed": args.seed,
        "pairs": [{"giver": p.giver, "receiver": p.receiver} for p in pairs],
        "held_out": [{"name": r["name"], "missing": r["missing"]} for r in held],
    }
    (ROOT / "data/pairs.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"drew {len(pairs)} pairs, verified; {len(held)} held out")
    for p in pairs:
        print(f"  {p.giver} -> {p.receiver}")
    for r in held:
        print(f"  held: {r['name']} ({', '.join(r['missing'])})")


if __name__ == "__main__":
    main()
