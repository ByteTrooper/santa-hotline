#!/usr/bin/env python3
"""Read the saved calls and write data/wishlists.json.

One call is one person's wishlist. A caller who phoned twice keeps the later
call, because that is the one where they corrected themselves.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from santa.transcript import parse  # noqa: E402
from santa.wishlist import from_turns  # noqa: E402


def main() -> None:
    calls = sorted((ROOT / "data/calls").glob("*.json"))
    if not calls:
        raise SystemExit("no calls in data/calls; run scripts/pull_calls.py first")

    by_name: dict[str, dict] = {}
    for path in calls:
        call = json.loads(path.read_text())
        transcript = call.get("transcript") or ""
        if not transcript.strip():
            continue
        wish = from_turns(parse(transcript), transcript)
        if not wish.name:
            wish.name = f"caller-{path.stem[:8]}"
        record = wish.as_dict()
        record["call_id"] = call.get("id", path.stem)
        record["duration_s"] = call.get("conversation_duration")
        record["phone"] = call.get("user_number")
        by_name[wish.name] = record

    out = ROOT / "data/wishlists.json"
    out.write_text(json.dumps(sorted(by_name.values(), key=lambda r: r["name"].lower()), indent=2) + "\n")
    print(f"{len(by_name)} wishlists written to {out.relative_to(ROOT)}")
    for record in by_name.values():
        gaps = ", ".join(record["missing"]) or "nothing missing"
        print(f"  {record['name']}: budget {record['budget_inr'] or '?'}, {len(record['ideas'])} ideas, gaps: {gaps}")


if __name__ == "__main__":
    main()
