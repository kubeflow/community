# Run from this directory, or: make -C yearbook <target>
YEAR ?= $(shell date -u +%Y)
OUT ?= site/data
HISTORY ?= build/history
.PHONY: collect backfill test demo preview
collect:   ## needs GH_TOKEN; writes edition.json to $(OUT) and $(YEAR).json to $(HISTORY)
	python3 collector/collect.py --year $(YEAR) --out $(OUT) --history-dir $(HISTORY)
backfill:  ## one-off, needs GH_TOKEN; rewrites data/cohort.json
	python3 collector/backfill_cohort.py --before $(YEAR)-01-01
test:
	python3 -m unittest discover -s tests -v
	node --check site/app.js
	node --check site/poster.js
	node --check site/share.js
	node tests/test_share.js
	node tests/test_poster.js
demo:      ## fictional, labelled demo data in site/data (gitignored)
	python3 tests/demo.py
preview:
	@echo "Serving http://localhost:8080  (try /?user=new-contributor and /?user=demo-maintainer after 'make demo')"
	python3 -m http.server 8080 --directory site
