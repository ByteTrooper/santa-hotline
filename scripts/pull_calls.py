#!/usr/bin/env python3
"""Download finished calls for the Santa Hotline agent into data/calls/.

Each call is stored as the execution payload Bolna returns, which is what the
extraction step and the review page read. Only calls in a final state are kept;
a call still in progress is reported and skipped so a half-written transcript
never reaches the organiser's page.

    BOLNA_API_KEY=... python3 scripts/pull_calls.py
    BOLNA_API_KEY=... python3 scripts/pull_calls.py --execution-id <id>
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.bolna.ai"
FINAL = {"completed", "no-answer", "busy", "failed", "canceled", "stopped", "error", "balance-low"}


def _get(path: str, key: str) -> dict | list:
    req = urllib.request.Request(f"{API}{path}", headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"GET {path} failed: {exc.code} {exc.read().decode()[:400]}")


def agent_id() -> str:
    state = ROOT / "state/agent.json"
    if not state.exists():
        raise SystemExit("no state/agent.json; run scripts/create_agent.py first")
    return json.loads(state.read_text())["agent_id"]


def execution_ids(aid: str, key: str) -> list[str]:
    payload = _get(f"/v2/agent/{aid}/executions", key)
    if isinstance(payload, list):
        rows = payload
    else:
        rows = payload.get("data") or payload.get("executions") or []
    ids = []
    for row in rows:
        if isinstance(row, dict):
            value = row.get("id") or row.get("execution_id")
            if value:
                ids.append(value)
    return ids


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execution-id", action="append", default=[], help="fetch this call instead of listing the agent's calls")
    ap.add_argument("--all", action="store_true", help="re-fetch calls already saved")
    args = ap.parse_args()

    key = os.environ.get("BOLNA_API_KEY")
    if not key:
        raise SystemExit("set BOLNA_API_KEY")

    out = ROOT / "data/calls"
    out.mkdir(parents=True, exist_ok=True)
    ids = args.execution_id or execution_ids(agent_id(), key)
    if not ids:
        print("no calls found for this agent yet")
        return

    for exec_id in ids:
        target = out / f"{exec_id}.json"
        if target.exists() and not args.all:
            print(f"{exec_id}: already saved")
            continue
        call = _get(f"/executions/{exec_id}", key)
        status = call.get("status")
        if status not in FINAL:
            print(f"{exec_id}: {status}, skipped until it finishes")
            continue
        target.write_text(json.dumps(call, indent=2) + "\n")
        print(f"{exec_id}: {status}, {call.get('conversation_duration')}s saved")


if __name__ == "__main__":
    main()
