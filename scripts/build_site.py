#!/usr/bin/env python3
"""Render site/index.html: the organiser's one page, plus each person's card.

The page is generated from data/, so it always matches the draw that was
actually verified. It is a static file with no server behind it.
"""

from __future__ import annotations

import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

STYLE = """
:root { color-scheme: light dark; --bg:#0f1720; --card:#17222e; --ink:#eef3f8; --muted:#9fb0c0; --accent:#e2564a; }
* { box-sizing: border-box; }
body { margin:0; font:16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
       background:var(--bg); color:var(--ink); }
header { padding:32px 24px 8px; max-width:960px; margin:0 auto; }
h1 { margin:0 0 4px; font-size:28px; letter-spacing:-0.02em; }
p.lede { color:var(--muted); margin:0 0 24px; }
main { max-width:960px; margin:0 auto; padding:0 24px 64px; }
section { margin-bottom:32px; }
h2 { font-size:14px; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); margin:0 0 12px; }
table { width:100%; border-collapse:collapse; }
th, td { text-align:left; padding:10px 12px; border-bottom:1px solid #26333f; vertical-align:top; }
th { font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
tr:last-child td { border-bottom:none; }
.grid { display:grid; gap:16px; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); }
.card { background:var(--card); border-radius:12px; padding:16px 18px; }
.card h3 { margin:0 0 6px; font-size:17px; }
.card .budget { color:var(--accent); font-weight:600; }
.card ul { margin:8px 0 0; padding-left:18px; color:var(--muted); }
.card .avoid { color:var(--muted); font-size:14px; margin-top:10px; }
.gap { color:#f0b429; font-size:14px; }
.empty { color:var(--muted); font-style:italic; }
footer { color:var(--muted); font-size:13px; padding:0 24px 48px; max-width:960px; margin:0 auto; }
"""


def esc(value) -> str:
    return html.escape("" if value is None else str(value))


def main() -> None:
    wishlists = json.loads((ROOT / "data/wishlists.json").read_text())
    pairs_path = ROOT / "data/pairs.json"
    draw = json.loads(pairs_path.read_text()) if pairs_path.exists() else {"pairs": [], "held_out": []}

    rows = "".join(
        f"<tr><td>{esc(p['giver'])}</td><td>{esc(p['receiver'])}</td></tr>" for p in draw["pairs"]
    ) or "<tr><td colspan='2' class='empty'>No draw yet. Run scripts/pair.py.</td></tr>"

    cards = []
    for record in wishlists:
        ideas = "".join(f"<li>{esc(i)}</li>" for i in record["ideas"]) or "<li class='empty'>none recorded</li>"
        gaps = ""
        if record["missing"]:
            gaps = f"<div class='gap'>Still needed: {esc(', '.join(record['missing']))}</div>"
        cards.append(
            "<div class='card'>"
            f"<h3>{esc(record['name'])}</h3>"
            f"<div class='budget'>{esc(record['budget_inr'] or 'budget not given')}</div>"
            f"<ul>{ideas}</ul>"
            f"<div class='avoid'>Avoid: {esc(record['avoid'] or 'nothing mentioned')}</div>"
            f"{gaps}</div>"
        )

    held = ""
    if draw.get("held_out"):
        items = "".join(
            f"<li>{esc(h['name'])}: {esc(', '.join(h['missing']))}</li>" for h in draw["held_out"]
        )
        held = f"<section><h2>Held out of the draw</h2><ul>{items}</ul></section>"

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Secret Santa, sorted by phone</title>
<style>{STYLE}</style>
</head>
<body>
<header>
  <h1>Secret Santa, sorted by phone</h1>
  <p class="lede">{len(wishlists)} wishlists collected by the Santa Hotline, {len(draw['pairs'])} pairs drawn.</p>
  <p class="lede">The voice agent behind this is live on Bolna. <strong>Click the pill at the bottom right and give it a wishlist</strong>: that is the real agent on a real web call, the same one the pipeline reads. Agent id 1fce1cea-2a1f-4dc9-b895-9bbda26641be.</p>
</header>
<main>
  <section>
    <h2>Who gives to whom</h2>
    <table><thead><tr><th>Giver</th><th>Receives</th></tr></thead><tbody>{rows}</tbody></table>
  </section>
  {held}
  <section>
    <h2>Wishlists</h2>
    <div class="grid">{''.join(cards) or "<p class='empty'>No calls yet.</p>"}</div>
  </section>
</main>
<footer>Built on Bolna. Wishlists are read from transcripts by scripts/extract.py; anything it could not read is listed as still needed rather than guessed. The four wishlists on this page are hand-written fixtures, not recordings: the pipeline that reads real calls is the same one.</footer>
<!-- The real agent, callable from this page: Bolna's web-call widget, keyed to this domain only. -->
<bolna-widget
  agent-id="1fce1cea-2a1f-4dc9-b895-9bbda26641be"
  public-key="pk_8430bf9d1c98da6ac3c8e6fd5958f67c"
  variant="pill"
  heading="Secret Santa Hotline"
  subheading="Give your wishlist in a minute">
</bolna-widget>
<script src="https://cdn.jsdelivr.net/gh/bolna-ai/web-call@v3.1.0/dist/bolna-widget.min.js" async></script>
</body>
</html>
"""
    target = ROOT / "site/index.html"
    target.write_text(page)
    # GitHub Pages serves /docs on main, so keep a copy there for the hosted page.
    docs = ROOT / "docs"
    if docs.is_dir():
        (docs / "index.html").write_text(page)
    print(f"wrote {target.relative_to(ROOT)} ({len(page)} bytes)")


if __name__ == "__main__":
    main()
