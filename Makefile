# Santa Hotline. BOLNA_API_KEY must be set for the two network targets.
.PHONY: agent agent-update calls wishlists pairs site test clean

agent:
	python3 scripts/create_agent.py

agent-update:
	python3 scripts/create_agent.py --update

calls:
	python3 scripts/pull_calls.py

wishlists:
	python3 scripts/extract.py

pairs:
	python3 scripts/pair.py

site:
	python3 scripts/build_site.py

test:
	python3 -m unittest discover -s tests -v

clean:
	rm -rf data/calls/*.json data/wishlists.json data/pairs.json site/index.html state/agent.json
