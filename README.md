# Secret Santa Hotline

A phone number your team calls to give their Secret Santa wishlist, so the organiser stops chasing twelve people for budgets and gift ideas.

Built on [Bolna](https://bolna.ai) voice agents for the WeMakeDevs Voice AI Mixer, 19 Dec 2026.

## Talk to the live agent

Open **https://bytetrooper.github.io/santa-hotline/** and click the pill at the bottom right. That starts a real call with the real agent in your browser: Bolna's web-call widget, keyed to that domain only, no login, no phone. Say you want a paperback and a pen, then try to derail it: interrupt, change the budget halfway, refuse the last question.

The same agent is in the Bolna dashboard, agent id `1fce1cea-2a1f-4dc9-b895-9bbda26641be`: Agent Studio -> Santa Hotline -> Test options -> Web Call or Get a call from agent.

## The problem

Someone in every office and friend group ends up as the Secret Santa organiser. Their December goes on chasing people for a budget, a couple of gift ideas, and one thing they absolutely do not want. Half the answers arrive as "idk, surprise me", which is how three people end up with the same scented candle.

A form fixes the chasing and creates a new problem: nobody fills in forms. People will, however, answer a phone call for sixty seconds.

## What this does

1. A caller dials the Santa Hotline. The Bolna agent asks for their name, their budget, two or three gift ideas, and anything to avoid. It handles the normal mess: interrupting, changing the budget halfway, refusing a question.
2. `scripts/pull_calls.py` pulls the finished calls from Bolna, transcripts and all.
3. `scripts/extract.py` reads each transcript into a wishlist. It is rule-based on purpose: when it cannot read a field it says so, and that person is held out of the draw rather than given a pair nobody can buy for.
4. `scripts/pair.py` draws the pairs: everyone gives once, everyone receives once, nobody gets themselves, and last year's pairs are not repeated. It verifies the draw before writing it and refuses to write a broken one.
5. `scripts/build_site.py` writes `site/index.html`, the organiser's page: who gives to whom, every wishlist, and who still needs a follow-up call.

The agent itself is code, not clicks: `agent/prompt.md` and `agent/agent_config.json` are posted to Bolna by `scripts/create_agent.py`, so the prompt is reviewed in a pull request and the agent can be rebuilt from the repo.

## Run it

```bash
export BOLNA_API_KEY=...          # Bolna dashboard, Developers -> API Keys

make agent                        # create the agent from agent/, prints the agent id
make calls                        # download finished calls into data/calls/
make wishlists                    # transcripts -> data/wishlists.json
make pairs                        # wishlists -> data/pairs.json (verified)
make site                         # -> site/index.html
make test                         # 18 tests, no network
```

Then open `site/index.html`.

## Demo

`demo/santa-hotline-demo.mp4` (58 seconds): the live agent on Bolna, the pipeline running, and the repo. It is a screen walkthrough of real screens and real command output, not a recording of a phone call, because there was no phone to call from.

## What is real, and what is not

- The agent is live on Bolna: `Santa Hotline`, agent id `1fce1cea-2a1f-4dc9-b895-9bbda26641be`, created through the API from the files in `agent/`.
- The pipeline (pull, extract, pair, page) is real code with real tests, and every command in this README was run against it.
- There is no call audio in the demo. The four transcripts in `data/calls/` and `tests/fixtures/` are hand-written fixtures, written to exercise the parser and the page, so the repo can be checked without spending call credits. They are not recordings and nobody said them out loud. A trial Bolna account can only dial a number verified by SMS, and the in-browser Web Call needs a microphone, so a build done away from the venue has no way to hear its own agent end to end. That is the one gap, and it is stated here rather than papered over.

## Layout

```
agent/            the agent, as files: prompt and configuration
scripts/          create the agent, pull calls, extract, draw, build the page
src/santa/        transcript parsing, wishlist reading, pairing
tests/            unit tests plus the transcript fixture
site/             the generated organiser page
data/             pulled calls, wishlists, pairs
```

## Licence

MIT.
