# Per-model answerer runs — try different answerer models without touching the
# canonical results-<lang>/ trees.
#
# Two methods, both writing <METHOD>-<MODEL>-<LANG>.jsonl here in results/
# (":" and "/" in MODEL replaced by "_"), so the existing results stay as they
# are. Resume-safe: the answer scripts append to the output and skip
# already-answered question IDs.
#
#   hybrid8 — Hybrid k=8 (dense u BM25 union) context, replayed from the
#             canonical results-<lang>/hybrid8.jsonl so every model here gets a
#             byte-identical context (see REFERENCE below)
#   ceiling — no retrieval at all: the gold chapters as context. Retrieval is
#             model-independent, so hybrid8 feeds every model the same context;
#             ceiling isolates the same comprehension difference with a much
#             smaller context, which is cheaper and faster per question.
#
# Usage:
#   make hybrid8 MODEL=... LANG={en,ja}   # answer 50 questions -> hybrid8-<MODEL>-<LANG>.jsonl
#   make ceiling MODEL=... [LANG={en,ja}] # answer 50 questions -> ceiling-<MODEL>-<LANG>.jsonl
#                                         # (both languages, en then ja, if LANG is omitted)
#   make test    MODEL=... LANG={en,ja}   # answer question 1 only, both methods, no file output
#   make judge                            # opt-in: grade every ungraded answer file with Jev → jev/*.tsv
#   make report                           # aggregate jev/*.tsv → report.md + MODELS.svg
#
# Jev is the only judge run here. The other judges (qwen in judge/, nimble/,
# clef-flash/, clef/, openai/, ternary/) are frozen: their verdicts, last report
# and chart stay in their directories, and they have no targets
# (see ../models/README.md).
#
#   MODEL     — llm7shi model string of the answerer (e.g. google:gemini-4-31b-it)
#   LANG      — en | ja (optional for ceiling: omitted runs both)
#   NO_THINK  — ceiling only: set to 1 to disable the model's thinking channel
#               (Ollama think=False) — for small models whose CoT can run away
#               and never terminate
#
# Example:
#   make ceiling MODEL=google:gemini-4-31b-it
#   make ceiling MODEL=google:gemini-4-31b-it LANG=ja
#   make ceiling MODEL=ollama:gemma4:12b-it-qat LANG=ja NO_THINK=1

# <(...) process substitution in the `test` target needs bash, not the
# POSIX-sh default.
SHELL := /bin/bash

MODEL ?=
LANG ?=
K := 8
# NO_THINK=1 disables the model's thinking channel (Ollama think=False) for
# `make ceiling` — small models can otherwise run their CoT forever and never
# terminate.
NO_THINK ?=

# Fixed once per `make` invocation and passed to every `judge-jev.py` call in
# the `judge` target below via --started-at, so the sequential processes it
# launches show an overall-elapsed column spanning the whole run.
START_TIME := $(shell date +%s)

ROOT := ..
# hybrid8 replays this run's retrieval instead of recomputing it. Retrieval is
# supposed to be model-independent, but the dense side embeds the question at
# run time and that is not bit-stable across ollama backends (ROCm vs Vulkan
# moves cosines in the 4th decimal, enough to swap a chapter sitting near the
# top-8 cutoff). Pinning it to the canonical run makes the context identical for
# every model here, so a verdict difference is synthesis by construction.
REFERENCE := results-$(LANG)/hybrid$(K).jsonl
# ":" and "/" in MODEL (e.g. "ollama:qwen3.6", "hf.co/unsloth/gemma-4") are not
# filename-safe — sanitized to "_" here, at the layer that defines this
# directory's naming convention. The scripts write exactly the path given by
# -o / derived from the input stem.
SAFE_MODEL := $(subst /,_,$(subst :,_,$(MODEL)))
# <METHOD>-<MODEL>-<LANG>: the method leads so runs group by method, and LANG
# trails so it can be read off the filename with a plain suffix split — MODEL is
# the only field that may itself contain "-".
HYBRID_ANSWER := hybrid$(K)-$(SAFE_MODEL)-$(LANG).jsonl
# Prefix only: the ceiling recipe appends -<LANG>.jsonl for each language it runs.
CEILING_ANSWER := ceiling-$(SAFE_MODEL)

# Languages `make ceiling` runs: LANG if given, otherwise both. A LANG inherited
# from the environment is normally the shell's locale (see check-args), so
# anything but en/ja there counts as omitted; on the command line it is kept, so
# that a typo is rejected instead of silently running both.
ifeq ($(origin LANG),command line)
CEILING_LANGS := $(or $(LANG),en ja)
else
CEILING_LANGS := $(or $(filter en ja,$(LANG)),en ja)
endif

.PHONY: help check-args hybrid8 ceiling test judge report
.DEFAULT_GOAL := help

help:
	@echo "Usage: make hybrid8 MODEL=... LANG={en,ja}"
	@echo "       make ceiling MODEL=... [LANG={en,ja}] [NO_THINK=1]"
	@echo "       make test MODEL=... LANG={en,ja}"
	@echo "       make judge"
	@echo "       make report"

# Shared guard for the targets that need both MODEL and LANG (ceiling, where LANG
# is optional, has its own). The usage line names the goal actually invoked, so
# the message stays accurate for whichever target pulled this in.
#
# LANG must be checked against {en,ja} specifically, not just non-empty: make
# imports environment variables as make variables, and `LANG ?=` above does not
# override an already-set one — so a shell with LANG=ja_JP.UTF-8 (locale) set,
# which is the common case, silently leaks that value in when LANG= is omitted
# on the command line. A plain emptiness check would miss it.
check-args:
	@if [ -z "$(MODEL)" ] || { [ "$(LANG)" != "en" ] && [ "$(LANG)" != "ja" ]; }; then \
		echo "Usage: make $(firstword $(MAKECMDGOALS)) MODEL=... LANG={en,ja}"; \
		exit 2; \
	fi

hybrid8: check-args
	cd $(ROOT) && uv run answer_hybrid.py -l $(LANG) -m $(MODEL) \
		--retrieval $(REFERENCE) -o results/$(HYBRID_ANSWER)

# Perfect-retrieval ceiling: the gold chapters fed verbatim as context. No
# index needed — there is no retrieval step at all.
# Languages run one after the other, stopping at the first failure.
ceiling:
	@if [ -z "$(MODEL)" ] || [ -n "$(filter-out en ja,$(CEILING_LANGS))" ]; then \
		echo "Usage: make ceiling MODEL=... [LANG={en,ja}] [NO_THINK=1]"; \
		exit 2; \
	fi
	@for lang in $(CEILING_LANGS); do \
		echo "ceiling LANG=$$lang: $(CEILING_ANSWER)-$$lang.jsonl"; \
		(cd $(ROOT) && uv run answer_ceiling.py -l $$lang -m $(MODEL) \
			-o results/$(CEILING_ANSWER)-$$lang.jsonl $(if $(NO_THINK),--no-think,)) || exit $$?; \
	done

# Quick smoke test for backend/model trouble (e.g. the ROCm prompt-ordering
# issue in the README) — runs question 1 only, under both methods, with no
# file left behind: -o /dev/null and -i a process-substituted one-line slice
# of the questions file, so nothing in results/ or elsewhere is touched.
# questions-<lang>.jsonl lives at the repo root, one level above $(ROOT)
# (qa-eval) — hence "../questions-..." once cd'd into $(ROOT).
test: check-args
	cd $(ROOT) && uv run answer_ceiling.py -l $(LANG) -m $(MODEL) \
		-i <(head -n 1 ../questions-$(LANG).jsonl) -o /dev/null
	cd $(ROOT) && uv run answer_hybrid.py -l $(LANG) -m $(MODEL) \
		--retrieval $(REFERENCE) -i <(head -n 1 ../questions-$(LANG).jsonl) -o /dev/null

# Opt-in: Jev grading. Scans every answer file here (*-<LANG>.jsonl), skips the
# ones that already have a jev/<stem>.tsv with as many rows as the answer file
# (its header line means a complete file has one line more; a shorter one means
# a prior run was interrupted, so it's resumed). LANG comes from the filename's
# trailing field (<METHOD>-<MODEL>-<LANG>.jsonl) — no MODEL/LANG needed.
# Pending files are grouped by LANG and passed to one judge-jev.py call per
# language, so the status line reads "<stem> (i/n)" across the batch and the
# token usage lands in usage.jsonl once per language. The two calls run one
# after the other, as both update jev/MODELS.tsv.
judge:
	@for lang in en ja; do \
		files=; \
		for f in *-$$lang.jsonl; do \
			[ -e "$$f" ] || continue; \
			t="jev/$${f%.jsonl}.tsv"; \
			if [ -e "$$t" ]; then \
				n=$$(wc -l < "$$f"); jn=$$(( $$(wc -l < "$$t") - 1 )); \
				[ "$$jn" -ge "$$n" ] && { echo "skip $$f ($$t exists, $$jn/$$n rows)"; continue; }; \
				echo "resume $$f ($$t incomplete, $$jn/$$n rows)"; \
			fi; \
			files="$$files results/$$f"; \
		done; \
		[ -n "$$files" ] || continue; \
		echo "judge LANG=$$lang: $$(echo $$files | wc -w) file(s)"; \
		(cd $(ROOT) && uv run judge-jev.py -l $$lang --started-at $(START_TIME) $$files) || exit $$?; \
	done

# Aggregate every <METHOD>-<MODEL>-<LANG>.jsonl that has a matching jev/*.tsv
# into report.md (and print the same table to the terminal), then
# regenerate MODELS.svg from the same rows (via report.collect_rows), so the
# chart never drifts from the report. Mechanical, no LLM and no MODEL/LANG
# needed — this directory's own report, independent of the parent report.py,
# which scans only results-<lang>/ and ignores these runs.
report:
	cd $(ROOT) && uv run results/report.py --jev
	uv run generate_chart.py --jev
