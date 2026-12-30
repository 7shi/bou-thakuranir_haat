# Per-model answerer runs

This directory holds runs with **answerer models other than the default**
`google:gemma-4-31b-it`, without touching the canonical `results-<lang>/`
trees — the existing per-strategy results stay as they are, and each new
(method, model, language) triple gets its own file here.

Two methods are available:

- **hybrid8** — Hybrid k=8 (dense ∪ BM25 union; [HYBRID.md](../HYBRID.md))
  context, **replayed** from the canonical `results-<lang>/hybrid8.jsonl` via
  `answer_hybrid.py --retrieval` rather than recomputed. Retrieval is supposed to
  be model-independent, but the dense side embeds the question at run time and
  that is not bit-stable across ollama backends — ROCm vs Vulkan moves cosines in
  the 4th decimal, enough to swap a chapter sitting near the top-8 cutoff (see
  [MEMO.md](../MEMO.md)). Replaying pins `hits` and `expanded`, so every model
  here answers a byte-identical context and only the answer is generated.
- **ceiling** — no retrieval at all: the gold chapters as context
  (`answer_ceiling.py`). This is the cleaner model comparison: the context is
  fixed by the gold annotation, so it is byte-identical for every model and
  every run with nothing to pin, and the whole difference is synthesis. It is
  also much smaller than a hybrid8 context, hence cheaper and faster per
  question.

Filenames encode the method, model and language so multiple experiments coexist
("`:`" and "`/`" in the model string are replaced by "`_`"):

- `<METHOD>-<MODEL>-<LANG>.jsonl` — answers, e.g.
  `hybrid8-google_gemini-4-31b-it-ja.jsonl`
- `jev/<METHOD>-<MODEL>-<LANG>.tsv` — Jev probabilities (`judge-jev.py`,
  opt-in; see [models/JEV.md](../models/JEV.md)), with `jev/MODELS.tsv` recording the Jev
  version and scheme per file; the run's cost and time are in
  [jev/README.md](jev/README.md)
- `judge/`, `nimble/`, `clef-flash/`, `clef/`, `openai/`, `ternary/` — the
  frozen judges (qwen's `judge.py` and the others compared in
  [models/README.md](../models/README.md)). Each keeps its verdicts, its last
  report and chart, and a README.md on its grading run; none is run on new
  answer files.

The method leads so runs group by method, and the language trails so it can be
read straight off the filename — the model is the only field that may itself
contain "`-`".

The scores in this README are **Jev** (`jev-1.14.0`) verdicts, each question
counting as its most probable verdict, aggregated by `report.py --jev` into
[report.md](report.md). The `jev-1.13.0` verdicts are kept frozen in
`jev-1.13.0/`, with their last [report-jev.md](jev-1.13.0/report-jev.md);
how the two versions compare is in [models/JEV-1.14.md](../models/JEV-1.14.md). The `ollama:qwen3.6` verdicts, the judge of the
main table in [README.md](../README.md), stay frozen in `judge/` with their last
[report.md](judge/report.md). How this directory switched from qwen to Jev —
the introduction experiment, the grading run, and a per-model comparison of
the two judges with the expected score E computed from the Jev probabilities
— is recorded in [jev/README.md](jev/README.md).

## Usage

Run via [Makefile](Makefile) (the directory's default target prints the usage
line):

```
make hybrid8 MODEL=... LANG={en,ja}   # answer 50 questions → hybrid8-<MODEL>-<LANG>.jsonl
make ceiling MODEL=... [LANG={en,ja}] # answer 50 questions → ceiling-<MODEL>-<LANG>.jsonl (both languages if LANG is omitted)
make test    MODEL=... LANG={en,ja}   # answer question 1 only, both methods, no file output
make judge                            # opt-in: grade every ungraded answer file with Jev → jev/*.tsv
make report                           # aggregate jev/*.tsv → report.md + MODELS.svg
```

- `MODEL` — llm7shi model string of the answerer (e.g.
  `google:gemini-4-31b-it`, `ollama:gemma4:31b-it-qat`)
- `LANG` — `en` | `ja` (selects the questions file and, for hybrid8, the
  reference run whose retrieval is replayed)

`make test` is a smoke test, not a data run: it answers question 1 under both
methods and writes to `/dev/null`, so it leaves nothing in `results/` — useful
for checking a model/backend combination (e.g. the ROCm issue below) without
polluting the directory with a throwaway file to clean up afterward.

`make judge` needs neither: it scans this directory for answer files that have
no complete `jev/` counterpart yet, reads the language off each filename, and
passes the pending files to one `judge-jev.py` call per language.

Example:

```
make ceiling MODEL=google:gemini-4-31b-it LANG=ja
```

## Ceiling: comparing answerer models

`ceiling` puts the gold chapters in the context and nothing else, so the context
is byte-identical for every model and every run, with nothing to pin. Retrieval
is not a variable at all here and the whole difference is **synthesis**, which
is what makes this the comparison worth growing: one more model costs 100
questions and no index.

Rows are grouped by provider, and within the same model series, ordered
roughly by performance (not a strict mechanical sort on any single column).

| Model | English | Japanese |
| --- | --- | --- |
| `copilot:grok-4.7` | 98 (48/2/0) | 92 (42/8/0) |
| `copilot:grok-4.6` | 95 (45/5/0) | 93 (43/7/0) |
| `copilot:grok-4.5` | 94 (44/6/0) | 93 (43/7/0) |
| `copilot:kimi-k3` | 97 (47/3/0) | 93 (43/7/0) |
| `copilot:kimi-k2.7-code` | 96 (46/4/0) | 92 (42/8/0) |
| `copilot:gpt-6-luna` | 93 (43/7/0) | 91 (41/9/0) |
| `copilot:gpt-5.6-luna` | 92 (42/8/0) | 89 (40/9/1) |
| `copilot:claude-sonnet-5.5` | 97 (47/3/0) | 93 (44/5/1) |
| `copilot:claude-sonnet-5` | 95 (45/5/0) | 86 (37/12/1) |
| `copilot:claude-haiku-5.5` | 87 (37/13/0) | 83 (34/15/1) |
| `copilot:claude-haiku-4.5` | 88 (38/12/0) | 87 (37/13/0) |
| `copilot:mai-code-2` | 92 (42/8/0) | 90 (40/10/0) |
| `copilot:mai-code-2-flash` | 92 (42/8/0) | 83 (34/15/1) |
| `copilot:mai-code-1.1-flash` | 89 (39/11/0) | 81 (32/17/1) |
| `google:gemini-4-argon` | 96 (46/4/0) | 91 (41/9/0) |
| `google:gemini-4-helium` | 95 (45/5/0) | 92 (42/8/0) |
| `google:gemini-4-hydrogen` | 94 (44/6/0) | 91 (41/9/0) |
| `google:gemini-4-carbon` | 93 (43/7/0) | 91 (41/9/0) |
| `google:gemini-4-neon` | 93 (43/7/0) | 93 (43/7/0) |
| `google:gemini-3.8-flash` | 91 (42/7/1) | 92 (43/6/1) |
| `google:gemini-3.7-flash` | 91 (42/7/1) | 89 (40/9/1) |
| `google:gemini-3-flash-preview` | 95 (45/5/0) | 93 (43/7/0) |
| `google:gemini-2.5-flash` | 87 (38/11/1) | 83 (33/17/0) |
| `google:gemini-3.5-flash-lite` | 80 (34/12/4) | 76 (31/14/5) |
| `google:gemma-4-31b-it` | 96 (46/4/0) | 88 (38/12/0) |
| `google:gemma-4-26b-a4b-it` | 86 (37/12/1) | 85 (36/13/1) |
| `ollama:gemma4:26b-a4b-it-qat` | 85 (36/13/1) | 83 (33/17/0) |
| `ollama:gemma4:12b-it-qat` | 75 (30/15/5) | 72 (27/18/5) |
| `ollama:muse-glimmer` (1.0, 30B Dense) | 93 (43/7/0) | 92 (42/8/0) |
| `ollama:qwen4` (35B-A3B) | 97 (48/1/1) | 89 (41/7/2) |
| `ollama:qwen3.8` (27B) | 97 (47/3/0) | 91 (42/7/1) |
| `ollama:qwen3.6` (35B-A3B) | 89 (39/11/0) | 85 (35/15/0) |
| `ollama:qwen3.5:9b` | 78 (30/18/2) | 72 (25/22/3) |
| `ollama:qwen3.5:4b` | 71 (23/25/2) | 64 (21/22/7) |
| `ollama:ornith-1.5:122b` | 95 (45/5/0) | 92 (42/8/0) |
| `ollama:flint` (39.8B-A2.5B) | 82 (32/18/0) | 73 (27/19/4) |
| `llama.cpp:Ternary-Bonsai-2-27B-PTQ1_0` | 91 (41/9/0) | 88 (38/12/0) |
| `llama.cpp:Underdog-Saluki-27B-1.0-IQ2-mix` | 90 (40/10/0) | 83 (33/17/0) |
| `llama.cpp:MAI-Code-1.1-Flash-Q2-XS` | 89 (39/11/0) | 80 (30/20/0) |
| `strata:Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S` | 96 (46/4/0) | 95 (45/5/0) |
| `strata:ornith-1.5-35b-a3b-q4_k_m` | 92 (42/8/0) | 88 (38/12/0) |
| `strata:inkling-2-mini-sq-20` | 89 (39/11/0) | 82 (33/16/1) |
| `strata:ling-3.2-air-sq-96` | 84 (34/16/0) | 81 (31/19/0) |
| `strata:qwen4-35b-a3b-compact` | 96 (46/4/0) | 91 (42/7/1) |
| `strata:qwen4-35b-a3b-compact_loop` | 94 (45/4/1) | 89 (39/11/0) |
| `openai:gpt-6-astra` | 94 (44/6/0) | 92 (42/8/0) |
| `openai:gpt-6.1-sol` | 96 (46/4/0) | 89 (39/11/0) |
| `openai:gpt-6-sol` | 96 (46/4/0) | 92 (42/8/0) |
| `openai:gpt-5.6-sol` | 92 (42/8/0) | 89 (39/11/0) |
| `openai:gpt-6.1-terra` | 93 (43/7/0) | 90 (40/10/0) |
| `openai:gpt-5.6-terra` | 93 (43/7/0) | 89 (39/11/0) |
| `openai:gpt-6-luna` | 95 (45/5/0) | 87 (37/13/0) |
| `openai:gpt-5.6-luna` | 93 (43/7/0) | 90 (40/10/0) |
| `opencode:glm-5.3` | 98 (48/2/0) | 96 (46/4/0) |
| `opencode:glm-5.4` | 99 (49/1/0) | 99 (49/1/0) |
| `opencode:muse-spark-1.3-contributor-free` | 99 (49/1/0) | 97 (47/3/0) |
| `opencode:muse-spark-1.2-contributor-free` | 98 (48/2/0) | 97 (47/3/0) |
| `opencode:union-alpha` | 97 (47/3/0) | 94 (44/6/0) |
| `opencode:ling-3.1-flash-free` | 97 (47/3/0) | 89 (39/11/0) |
| `opencode:fledge-alpha-free` | 94 (44/6/0) | 93 (43/7/0) |
| `opencode:step-5-preview-free` | 95 (45/5/0) | 86 (37/12/1) |
| `opencode:longcat-2.5-preview-free` | 94 (44/6/0) | 87 (38/11/1) |
| `opencode:mimo-v2.6-flash-free` | 95 (45/5/0) | 89 (41/7/2) |
| `opencode:mimo-v2.5-free` | 95 (45/5/0) | 87 (38/11/1) |
| `opencode:big-pickle` | 91 (41/9/0) | 86 (36/14/0) |
| `openrouter:stealth/ox-alpha` (320B-A18B) | 98 (48/2/0) | 96 (46/4/0) |
| `openrouter:stealth/crouton-alpha` | 94 (44/6/0) | 89 (39/11/0) |
| `openrouter:stealth/space-bunny-alpha` | 88 (38/12/0) | 80 (30/20/0) |
| `openrouter:minimax/minimax-m4` | 94 (44/6/0) | 95 (45/5/0) |
| `openrouter:minimax/minimax-m3.1-flash:free` | 89 (39/11/0) | 81 (31/19/0) |
| `openrouter:minimax/minimax-m3:free` | 96 (46/4/0) | 91 (41/9/0) |
| `openrouter:minimax/minimax-m2.7:free` | 87 (37/13/0) | 82 (32/18/0) |
| `openrouter:mistralai/mistral-5-flash` | 96 (46/4/0) | 89 (40/9/1) |
| `openrouter:mistralai/mistral-5-nano` | 86 (37/12/1) | 86 (37/12/1) |
| `openrouter:apodex/apodex-1.1-mini:free` | 92 (42/8/0) | 88 (38/12/0) |
| `openrouter:poolside/laguna-xs-2.1:free` | 79 (30/19/1) | 64 (21/22/7) |
| `openrouter:poolside/laguna-s-2.1:free` | 80 (31/18/1) | 64 (21/22/7) |
| `openrouter:cohere/north-mini-code:free` | 83 (34/15/1) | 65 (22/21/7) |
| `openrouter:deepseek/deepseek-v4.1-flash` | 94 (44/6/0) | 87 (38/11/1) |
| `openrouter:deepseek/deepseek-v4.1-flash-1017` | 93 (44/5/1) | 89 (39/11/0) |
| `openrouter:deepseek/deepseek-v4.1-flash-1214` | 96 (46/4/0) | 90 (40/10/0) |
| `openrouter:inclusionai/ling-3.0-flash-fin:free` | 89 (39/11/0) | 82 (32/18/0) |
| `openrouter:meta/muse-ember-1.1:free` | 97 (47/3/0) | 96 (46/4/0) |
| `openrouter:meta/muse-glimmer-1.5` (30B Dense) | 95 (45/5/0) | 95 (45/5/0) |
| `openrouter:nvidia/nemotron-3-ultra-550b-a55b:free` | 94 (44/6/0) | 91 (41/9/0) |
| `openrouter:nvidia/nemotron-3-super-120b-a12b:free` | 86 (36/14/0) | 85 (35/15/0) |
| `openrouter:nvidia/nemotron-3.5-super-vl:free` | 95 (45/5/0) | 93 (43/7/0) |
| `openrouter:nvidia/nemotron-3.5-lightning:free` | 85 (35/15/0) | 77 (29/19/2) |
| `openrouter:reflection/beam-1.0-501b-a23b` | 96 (46/4/0) | 89 (40/9/1) |
| `openrouter:recursive/flint-v1.1:free` | 87 (37/13/0) | 75 (29/17/4) |
| `openrouter:amazon/ergo-1.0` | 96 (46/4/0) | 95 (45/5/0) |
| `openrouter:baidu/ernie-5.5-flash-preview:free` | 99 (49/1/0) | 94 (44/6/0) |
| `openrouter:tencent/hy4` | 97 (47/3/0) | 95 (45/5/0) |
| `openrouter:tencent/hy4-flash` | 92 (42/8/0) | 90 (41/8/1) |
| `openrouter:xiaomi/mimo-v2.6-pro` | 96 (46/4/0) | 89 (40/9/1) |
| `openrouter:moonshotai/kimi-k2.5` | 93 (43/7/0) | 91 (41/9/0) |
| `openrouter:thinkingmachines/inkling-2-small` | 94 (44/6/0) | 94 (44/6/0) |
| `openrouter:xingchen-agi/xing4.0-29b-a4b:free` | 80 (32/16/2) | 68 (23/22/5) |
| `sarashina:sarashina3-mini` | 76 (26/24/0) | 70 (25/20/5) |
| `sarashina:sarashina3-nano` | 64 (19/26/5) | 68 (22/24/4) |

(Weighted score `(correct + 0.5×partial) / n`, as an integer percentage rounded
down, then correct/partial/incorrect out of 50 in parentheses. The
`gemma-4-31b-it` row is the canonical `results-<lang>/ceiling.jsonl` run,
graded in `results-<lang>/jev/ceiling.tsv`; the other rows live in this
directory and are aggregated in [report.md](report.md).
The `opencode:*` rows are produced by a separate pipeline that drives the
`opencode` coding-agent CLI instead of the llm7shi-based `answer_ceiling.py`
used for every other row — see [opencode/README.md](../opencode/README.md).)

* **No model is perfect, and the top is compressed.** The best scores are 99
  in English (`glm-5.4`, `muse-spark-1.3-contributor-free` and
  `baidu/ernie-5.5-flash-preview:free`, followed by
  `glm-5.3`, `muse-spark-1.2-contributor-free`, `stealth/ox-alpha` and
  `grok-4.7` at 98) and 99 in Japanese (`glm-5.4`, followed by
  `muse-spark-1.3/1.2-contributor-free` at 97). The 59 best
  English models lie within 93–99, and one
  question moves a score by 1 point (correct ↔ partial) or 2 (correct ↔
  incorrect), so neighbours there differ by one or two questions, within the
  grading noise. [jev/README.md](jev/README.md)'s expected score E is the finer tiebreaker.
* **The floor sits far below.** English goes down to 64 (`sarashina3-nano`) and
  Japanese to 64 (`qwen3.5:4b` and both `poolside/laguna-*-2.1:free`),
  even with the gold chapters
  supplied. Almost every loss is a partial on a multi-chapter `cross` question
  (26–50): the answer covers some of the gold's elements and misses others.
* **Japanese costs almost every model.** 92 of the 100 models score lower in
  Japanese; only `sarashina3-nano` (4 points), `gemini-3.8-flash` and
  `minimax/minimax-m4` (1 point each) score higher, and `gemini-4-neon`, `glm-5.4`,
  `thinkingmachines/inkling-2-small`, `mistralai/mistral-5-nano` and
  `meta/muse-glimmer-1.5` tie.
  The largest English-to-Japanese gaps are the 18 points of
  `cohere/north-mini-code:free`, then `poolside/laguna-s-2.1:free`'s 16 and
  `poolside/laguna-xs-2.1:free`'s 15.
* **`llama.cpp:Ternary-Bonsai-2-27B-PTQ1_0` is a ternary ({-1, 0, +1})
  quantization of Qwen 3.8 27B, not an independent model.** Its
  publisher claims 98.2% performance retention against the full-precision
  base at a 9x smaller footprint (5.9 GB). Here it scores 91/88 against
  qwen3.8's 97/91, about 94% of the base in English and 97% in Japanese,
  somewhat below that claim.
* **`llama.cpp:Underdog-Saluki-27B-1.0-IQ2-mix` is also based on Qwen 3.8
  27B**, here run as an IQ2 mix quantization. It scores 90/83 against
  qwen3.8's 97/91, about 93% of the base in English and 91% in Japanese,
  below `Ternary-Bonsai-2-27B-PTQ1_0` (1 point lower in English, 5 points
  lower in Japanese).
* **`llama.cpp:MAI-Code-1.1-Flash-Q2-XS` is a Q2_XS quantization of the
  same model as `copilot:mai-code-1.1-flash`.** It scores 89/80 against the
  Copilot row's 89/81, the same in English and 1 point lower in Japanese. The
  Copilot row is a cloud API whose serving conditions (precision, settings)
  are not disclosed, so it is a reference point rather than a confirmed
  full-precision baseline.
* **`strata:Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S` is a separate, larger model,
  not a quantization of the 27B**: Qwen 3.8 Flash Next 125B-A6B (MoE, 51B of
  it n-gram embeddings), GSQ-RCO quantized to IQ3_S and run with Strata. It
  scores 96/95 against qwen3.8's 97/91, 1 point lower in English and 4 points
  higher in Japanese, and above the two quantized 27B models in both
  languages.
* **`strata:ornith-1.5-35b-a3b-q4_k_m` is the 35B-A3B MoE of the same Ornith
  1.5 series as `ollama:ornith-1.5:122b`**, run with Strata from the
  Q4_K_M GGUF. It reportedly shares the sparse-hybrid layout of Qwen 3.6
  35B-A3B. It scores 92/88, 3 and 4 points below the 122B's 95/92, and 3
  points above `ollama:qwen3.6` (35B-A3B)'s 89/85 in both languages.
* **`strata:inkling-2-mini-sq-20` is Thinking Machines' Inkling 2 Mini**
  (26.4B total, 3.4B active MoE that loops its middle layers), in Strata's
  SQ-20 quantization, the largest of its three (about 19 GB). It scores
  89/82.
  `openrouter:thinkingmachines/inkling-2-small`, Inkling 2 Small served
  through OpenRouter, scores 94/94.
* **`strata:qwen4-35b-a3b-compact_loop` is `strata:qwen4-35b-a3b-compact`
  modified to pass through its middle (core) layers twice per token.** It scores
  94/89 against the base's 96/91, 2 points lower in both languages.
* **`openrouter:recursive/flint-v1.1:free` is Recursive's Flint 1.1, the
  successor to `ollama:flint` (Flint 1.0).** Both are 39.8B-total,
  2.5B-active MoE models built for coding agents. It scores 87/75 against
  1.0's 82/73, 5 points higher in English and 2 in Japanese.
* **`openrouter:stealth/space-bunny-alpha` is the pre-release of
  `openrouter:minimax/minimax-m3.1-flash:free`.** The release scores 89/81
  against the alpha's 88/80, 1 point higher in both languages, within the
  grading noise.
* **`opencode:glm-5.4` scores at the top, alongside its predecessor
  `opencode:glm-5.3`.** It scores 99/99 against 98/96, losing a single
  `cross` question to a partial in each language (Q37 in English, Q34 in
  Japanese), and is the only model without a Japanese drop at that level.
* **Three models needed `NO_THINK=1` to produce a usable ceiling run.**
  `ollama:gemma4:12b-it-qat` stays on task in English without it (the English
  row above), but in Japanese its thinking trace sometimes loses track of the
  context and produces no usable answer, so the Japanese row is a
  `NO_THINK=1` run. `ollama:qwen3.5:9b` is worse: with thinking enabled its CoT
  falls into a loop and never terminates, so both rows above are `NO_THINK=1`
  runs. `ollama:qwen3.5:4b` was presumed even less stable and was only run with
  `NO_THINK=1`.

## Hybrid8 vs. ceiling: what retrieval costs

The models run under both methods — the default `google:gemma-4-31b-it`,
`ollama:qwen3.8`, and `openrouter:stealth/ox-alpha` — each read
**byte-identical contexts** under each method. The Gemma numbers
are the canonical `results-<lang>/{hybrid8,ceiling}.jsonl` runs; the qwen3.8
and `stealth/ox-alpha` hybrid8 runs replay `hits` and `expanded` straight from
`results-<lang>/hybrid8.jsonl`. So retrieval is not a variable *between the
models* either, and the ceiling → hybrid8 step is the price of answering from
a k=8 retrieved context instead of the gold one.

| Model | Method | English | Japanese |
| --- | --- | --- | --- |
| `google:gemma-4-31b-it` | ceiling | 96 (46/4/0) | 88 (38/12/0) |
| `google:gemma-4-31b-it` | hybrid8 | 87 (39/9/2) | 81 (32/17/1) |
| `ollama:qwen3.8` | ceiling | 97 (47/3/0) | 91 (42/7/1) |
| `ollama:qwen3.8` | hybrid8 | 92 (42/8/0) | 87 (39/9/2) |
| `openrouter:stealth/ox-alpha` | ceiling | 98 (48/2/0) | 96 (46/4/0) |
| `openrouter:stealth/ox-alpha` | hybrid8 | 97 (47/3/0) | 96 (46/4/0) |

- **`stealth/ox-alpha` pays the least for retrieval.** It drops 0.010 in
  English (0.980 → 0.970), even though the hybrid8 context misses gold
  chapters on 5 of 50 questions, and nothing in Japanese (0.960 → 0.960).
- **qwen3.8 and Gemma pay more.** qwen3.8 drops 0.050 in English (0.970 →
  0.920) and 0.040 in Japanese (0.910 → 0.870); Gemma drops 0.090 (0.960 →
  0.870) and 0.070 (0.880 → 0.810), the bottom of the three under both
  methods.
- **Small differences are within the noise.** Individual verdicts flip in both
  directions between the two methods: for `stealth/ox-alpha` in Japanese, 1
  question gets worse at hybrid8 and 1 gets better, for no net change.
  Gemma (9 worse and 2 better in English, 8 and 1 in Japanese) and
  qwen3.8 (5 and 0 in English, 6 and 3 in Japanese) lose clearly more.

### Hybrid8: every question any model missed

Includes every question graded `partial`/`incorrect` by any of the three
models, plus every question with a gold chapter absent from the k=8 context
even when all three models still answered correctly — a mechanical
retrieval-failure check independent of the judge verdicts. Table shows only
where things went wrong: `correct` verdicts are blanked to `-` so `partial`/
`incorrect` stand out; "missing" lists the gold chapter(s) not among the k=8
expanded hits.

| Lang | Q | type | Gemma 4 | qwen3.8 | ox-alpha | missing |
| --- | --- | --- | --- | --- | --- | --- |
| en | 17 | single | incorrect | - | - | — |
| en | 26 | cross | partial | partial | - | — |
| en | 29 | cross | incorrect | - | - | — |
| en | 30 | cross | partial | - | - | — |
| en | **31** | cross | partial | partial | partial | **Ch22** |
| en | **32** | cross | partial | partial | partial | **Ch15** |
| en | 34 | cross | - | partial | - | — |
| en | 36 | cross | partial | partial | - | — |
| en | 37 | cross | partial | partial | - | — |
| en | **38** | cross | - | - | - | **Ch32** |
| en | **42** | cross | partial | partial | - | **Ch23** |
| en | 46 | cross | partial | - | - | — |
| en | 48 | cross | partial | - | - | — |
| en | **50** | cross | partial | partial | partial | **Ch23** |
| ja | **27** | cross | partial | partial | partial | **Ch33** |
| ja | 29 | cross | incorrect | incorrect | - | — |
| ja | 30 | cross | partial | partial | - | — |
| ja | 31 | cross | partial | - | - | — |
| ja | **32** | cross | partial | partial | partial | **Ch15** |
| ja | 34 | cross | partial | - | partial | — |
| ja | 35 | cross | partial | partial | - | — |
| ja | 36 | cross | partial | partial | - | — |
| ja | 37 | cross | - | partial | - | — |
| ja | 39 | cross | partial | - | - | — |
| ja | 40 | cross | partial | - | - | — |
| ja | 41 | cross | partial | - | - | — |
| ja | **42** | cross | partial | incorrect | partial | **Ch23, Ch29** |
| ja | 43 | cross | partial | - | - | — |
| ja | 44 | cross | partial | - | - | — |
| ja | 46 | cross | partial | partial | - | — |
| ja | 47 | cross | partial | partial | - | — |
| ja | 48 | cross | partial | - | - | — |
| ja | 49 | cross | partial | - | - | — |
| ja | 50 | cross | - | partial | - | — |

* **Cross-reference synthesis dominates the table.** Every row but one is
  `cross`; the `single` question is en Q17, one of Gemma's misses.
* **Eight rows are shared blind spots — gold chapters absent from the k=8
  context:** en Q31, en Q32, en Q38, en Q42, ja Q32, and ja Q42 (all six
  documented in
  [HYBRID.md § Shared blind spots](../HYBRID.md#shared-blind-spots) — four for
  English at `k≤10`, two for Japanese), plus en Q50 and ja Q27 (the same
  failure mode at k=8, not among HYBRID.md's `k≤10` blind spots). Most of
  these are graded `partial` for all three models, and only qwen3.8 on ja Q42
  is `incorrect`. The `correct` verdicts left there (en Q38 for all three
  models, en Q42 for `stealth/ox-alpha`) reflect prior knowledge or a lenient
  verdict, not reading comprehension. Restricting to the questions
  whose gold chapters are actually present — English n=45, Japanese n=47 —
  each model's correct/partial/incorrect becomes: Gemma 38/5/2 (en), 32/14/1
  (ja); qwen3.8 41/4/0 (en), 39/7/1 (ja); `stealth/ox-alpha` 45/0/0 (en),
  46/1/0 (ja). On the evidence actually supplied, `stealth/ox-alpha` scores
  1.000 (en) and 0.989 (ja), qwen3.8 0.956 and 0.904, and Gemma trails at
  0.900 and 0.830.
* **Most of the remaining rows are Gemma's partials on cross questions whose
  gold chapters are present**, the same incompleteness that drives the
  ceiling scores, made more frequent by the larger context.
* **Long-context distraction shows up on ja Q29.** Its gold chapters are in the
  k=8 context, yet at hybrid8 both Gemma and qwen3.8 answer it with an
  unrelated subplot (Surma's secret payments to the families of Sitaram and
  Bhagavat) and are graded `incorrect`. Gemma is `partial` there at ceiling;
  qwen3.8 is already `incorrect` at ceiling, where it gives the official order
  instead of the secret action. `stealth/ox-alpha` answers it correctly under
  both methods.

## Prompt ordering: the ROCm red herring

An early `ollama:qwen3.6` hybrid8 run appeared to lose the question entirely:
instead of answering, the model replied to the context as if it were a pasted
excerpt. The obvious reading was weak long-range attention over the ~10-24k
token hybrid8 context, so `answer_question` was restructured to send
`[context, preamble, question]` as separate parts — the RAG convention of
putting the question last, next to the answer position.

That diagnosis was wrong. The failure is specific to the **ROCm** backend; with
the **Vulkan** backend the original single merged prompt (question first,
context after) answers correctly on the same model and the same contexts. The
restructuring is therefore reverted, for two reasons beyond it being
unnecessary:

1. **Question-first is itself the more interesting test.** Putting the question
   last makes it harder to lose, which is precisely why it hides the failure
   mode worth measuring here — whether a model loses the *beginning* of a long
   prompt.
2. **Changing the prompt invalidates the existing answers.** Every result in
   `results-<lang>/` and in this directory was produced with the question-first
   prompt; a prompt change should come with a full re-run, not a silent mix of
   two prompt shapes in one table.

So the prompt shape stays as originally written, and backend choice — not
prompt engineering — is what to check when a local model appears to ignore the
question.

## Notes

- Both scripts are **resume-safe**: they append and skip question IDs already
  present in the output file, so an interrupted run is continued by re-running
  the same command.
- **Neither method needs the embedding index.** hybrid8 replays a stored
  retrieval and ceiling does none, so no run here loads
  `qa-eval/index-<lang>.safetensors`, builds a BM25 index, or calls the
  embedding model. The reference run `results-<lang>/hybrid8.jsonl` must exist;
  it is produced by the parent Makefile, not by this one.
- The replay resolves the reference `expanded` list against
  `all/<lang>-gemini.jsonl` and asserts every scene is found, so a reference run
  built on a different scene set fails loudly instead of silently answering a
  different context.
- The parent `report.py` does not scan this directory (its method discovery
  reads only `results-<lang>/hybrid<k>.jsonl`), so these runs never leak into
  the main table. `make report` here is the independent aggregation: it reuses
  the parent's `accuracy` / `retrieval` helpers but simply tallies every
  `jev/*.tsv` present in this directory and writes `report.md`.
- `report.md` and `MODELS.svg` are generated — re-run `make report`
  after judging a new model rather than editing them by hand.
