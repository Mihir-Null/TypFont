# Run from the repository root. Requires uv and GNU Make 4.3 or later.
export PYTHONHASHSEED := 0
RUN = uv run --frozen
STEMS = typfont typfont-classic typfont-inter typfont-jetbrains-mono
FONTS = $(foreach stem,$(STEMS),dist/$(stem).otf dist/$(stem).woff2)
SOURCES = $(wildcard sources/*/*.otf sources/*/*.ttf sources/*/*.txt sources/*.txt sources/SHA256SUMS)

.PHONY: build classic test site browser compare check serve custom
build: $(FONTS)

CLASSIC = dist/typfont-classic.otf dist/typfont-classic.woff2
$(CLASSIC) &: $(filter-out src/build.py src/variants.py,$(wildcard src/*.py)) src/cm.json sources/lm/*.otf sources/newcm/*.otf uv.lock
	$(RUN) src/build.py --variant classic

$(filter-out $(CLASSIC),$(FONTS)) &: $(CLASSIC) src/build.py src/variants.py $(SOURCES) pyproject.toml
	$(RUN) src/build.py --variant all

classic: $(CLASSIC)

custom:
	$(RUN) tools/custom.py $(ARGS)

test: build
	$(RUN) python -m unittest discover -s tests -v

site: build
	$(RUN) tools/package.py

browser: site
	$(RUN) tests/browser.py
	$(RUN) tests/browser_custom.py

compare: build
	$(RUN) tests/compare.py

check: test browser compare

serve: site
	$(RUN) python -m http.server --bind 127.0.0.1 --directory _site 8792
