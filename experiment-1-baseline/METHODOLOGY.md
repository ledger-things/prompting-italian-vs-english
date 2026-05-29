# Methodology & declarations

## Experiment
Tests whether identical prompts produce different outputs in Italian vs English
**instructions**, holding the **output language constant**: every EN prompt ends
with "Respond in Italian" (P6: "Field values in Italian where applicable"), so
both IT and EN versions produce Italian output. Only the language of the
*instructions* differs. Prompts were run exactly as written in
`cheatsheet-test.md` — not edited, optimized, or fixed.

## Model (declared)
- Generation runs executed by sub-agents with `model: opus`, which in this
  session resolves to **claude-opus-4-7** (Opus 4.7), matching the file's
  declared model-under-test.
- The SAME model is used for every IT and EN run.

## Parameters & isolation
- **Isolation:** one fresh sub-agent per run → **150 runs** = 15 patterns × 2
  languages × 5 repetitions. No shared context between any two runs
  (true "new conversation per prompt").
- **Same dispatch path** for IT and EN (same agent type, same model, same
  wrapper), so parameters are held identical across the pair.
- **Repetitions:** 5 per (pattern, language) to expose temperature variance.

## Order of execution
With per-run isolation there is **no residual context**, so IT-first vs EN-first
ordering has no possible effect (order bias is structurally eliminated). A
nominal order is still recorded for documentation: patterns 1–8 = IT-first,
patterns 9–15 = EN-first. Within the isolated design this is descriptive only.

## Sample inputs
- 11 patterns need placeholder input (4,5,6,7,8,9,11,12,13,14,15); 4 do not
  (1,2,3,10). See `sample_inputs.md`.
- One realistic sample input per pattern; the **identical text** is inserted in
  both the IT and EN version of a pair. Inputs are in Italian (the output
  language for both sides), so the input is a held-constant factor.
- Pattern 9 contains two placeholder tokens; the same input was inserted at both
  (uniform "fill every placeholder" rule). No prompt text was added or removed.

## Delivery wrapper (constant, identical for IT and EN)
Each generation agent receives the same template: "read prompt file X, complete
it, write your full response to output file Y, then reply done." The only
per-run difference is the two file paths. The prompt body the model acts on is
verbatim. This wrapper is a minor deviation from a pristine chat session but is
identical across IT and EN, so it cannot bias the comparison.

## Metrics — computed deterministically by `metrics.py`, NOT by the agents
This keeps the numbers objective and reproducible. Per run we record:
- `word_count`, `char_count`
- `token_estimate` — APPROXIMATE only (chars/4). **Exact API token counts are
  not accessible** from sub-agent results in this harness; this is a disclosed
  limitation.
- length-limit compliance + signed deviation (patterns with a word limit)
- required item-count compliance (bullets / ideas / names / milestones / etc.)
- format compliance (valid JSON parse / table present / bullet list present)
- presence of explicitly-forbidden elements (regex on output text)

Some checks are **heuristic** (syllable estimates in P12; per-item word limits;
time-block arithmetic in P13) and are flagged as such in the CSV/summary.
Semantic "must include X" requirements that cannot be verified mechanically
(e.g. "include a precise new deadline", "don't be passive-aggressive") are
marked `n/a` rather than guessed — no subjective judgment is made.

## Limitations I cannot control (disclosed up front)
1. Temperature cannot be explicitly set or read for sub-agents (identical across
   IT/EN, but not certified = 1.0 as the file specifies).
2. Exact token usage not accessible → token figures are estimates.
3. Generation occurs inside a sub-agent wrapper, not a raw chat turn.

## Anomaly handling
Missing or empty output files are detected by the metrics script and the
specific run is re-dispatched (not silently dropped); re-runs are noted.

## Out of scope (per brief)
No subjective quality scores, no "which language is better" judgment. The file's
setup section mentions a 1–10 quality score; the brief overrides it, so it is
omitted.
