#!/usr/bin/env python3
"""Create (or update) the Santa Hotline agent on Bolna from the files in agent/.

The prompt lives in agent/prompt.md and the rest of the agent configuration in
agent/agent_config.json, so the agent is versioned in git rather than clicked
together in a dashboard. The returned agent id is written to state/agent.json
and every later script reads it from there.

    BOLNA_API_KEY=... python3 scripts/create_agent.py
    BOLNA_API_KEY=... python3 scripts/create_agent.py --update   # patch existing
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


def _request(method: str, path: str, key: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{API}{path}", data=data, method=method,
                                 headers={"Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"{method} {path} failed: {exc.code} {exc.read().decode()[:400]}")


def build_body() -> dict:
    cfg = json.loads((ROOT / "agent/agent_config.json").read_text())
    prompt = (ROOT / "agent/prompt.md").read_text().strip()
    cfg["agent_prompts"]["task_1"]["system_prompt"] = prompt
    return cfg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true", help="update the agent in state/agent.json instead of creating one")
    args = ap.parse_args()

    key = os.environ.get("BOLNA_API_KEY")
    if not key:
        raise SystemExit("set BOLNA_API_KEY")

    state = ROOT / "state/agent.json"
    body = build_body()

    if args.update:
        if not state.exists():
            raise SystemExit("no state/agent.json to update; run without --update first")
        agent_id = json.loads(state.read_text())["agent_id"]
        _request("PUT", f"/v2/agent/{agent_id}", key, body)
        print(f"updated agent {agent_id}")
    else:
        result = _request("POST", "/v2/agent", key, body)
        agent_id = result["agent_id"]
        state.parent.mkdir(exist_ok=True)
        state.write_text(json.dumps({"agent_id": agent_id, "state": result.get("state")}, indent=2) + "\n")
        print(f"created agent {agent_id}")


if __name__ == "__main__":
    main()
