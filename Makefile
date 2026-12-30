# Run from the repository root. Requires uv and GNU Make 4.3 or later.
export PYTHONHASHSEED := 0
RUN = uv run --frozen
FONTS = dist/typfont.otf dist/typfont.woff2

.PHONY: build test site browser compare check serve
build: $(FONTS)

$(FONTS) &: src/*.py src/cm.json sources/*/*.otf pyproject.toml uv.lock
	$(RUN) src/build.py

test: build
	$(RUN) python -m unittest discover -s tests -v

site: build
	$(RUN) tools/package.py

browser: site
	$(RUN) tests/browser.py

compare: build
	$(RUN) tests/compare.py

check: test browser compare

serve: site
	$(RUN) python -m http.server --bind 127.0.0.1 --directory _site 8792
