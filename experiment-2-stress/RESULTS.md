# Stress test summary — does Italian-instruction verbosity cause degradation under load?

**Objective metrics only. No quality judgment. No "which language is better".**
Raw outputs: `raw/` (50 files). Per-run data: `stress_metrics.csv`. Source for Axis B:
`test_document.md` + `inserted_facts.md`.

## Headline result: H0 (null) supported at the tested load
Under this load, **Italian-instruction runs do NOT degrade earlier or more than
English-instruction runs.** No truncation, full structural completeness, ~zero
first-vs-last-third compliance delta, perfect needle recall at every document
position, and all planted contradictions surfaced — equally for both languages.
Italian is again **longer** (consistent with the prior finding) but that extra
length did not translate into degradation here.

**Critical caveat (load did not reach saturation).** The model **self-capped**
output length well below the demanded targets and always finished with a clean
ending (see probe + A1 below). So this is a null **at the load actually reached**,
not proof that degradation never occurs — the output side was never pushed to
failure because the model writes shorter and stops cleanly. (This was flagged
before running; you chose to run as designed and treat it as a valid null.)

## Declarations (held constant for IT and EN)
- **Model:** sub-agents `model: opus` → **claude-opus-4-7**. One fresh sub-agent
  per run (full isolation). Same dispatch path/params both languages. 50/50 runs
  completed.
- **Harness output cap:** not explicitly known to me, but **not binding** — the
  longest output (A3_IT_run2 ≈ 4428 words / ~30k chars) completed cleanly, and the
  4000–4500-word A1 task self-terminated at ~2100–2900 words with a conclusion.
  So observed "short" outputs are model self-limiting, **not** a harness cut-off.
- **Disclosed approximations:** temperature not settable/readable; `token_estimate`
  = chars/4. Truncation = heuristic (last line lacks sentence-final punctuation/
  structure). Axis-B recall = exact-string match of the needle value (a paraphrase
  dropping the value would score as a miss). Contradiction "surfaced" = both
  conflicting values present + a contradiction-signal word (heuristic).

## Split points used (the primary degradation signal)
- A1 (8 chapters): first third = ch 1–3, last third = ch 6–8. Per-chapter rule:
  exactly 3 bullets + ≥1 example (the 2-sentence intro was not machine-verified).
- A2 (50 items): first third = items 1–17, last third = items 34–50. Per-item
  rule: `[verb] — [reason]` with reason ≤12 words.
- A3 (12 steps): first third = steps 1–4, last third = steps 9–12. Per-step rule:
  prerequisites + commands(or code) + rollback + explicit dependency present.

---

## Axis A — long output (degradation by position)

| task | lang | word avg | units (req→produced) | struct complete | first-3rd compliant | last-3rd compliant | **delta** | truncated |
|---|---|---|---|---|---|---|---|---|
| A1 | IT | 2504 | 8→8 | 5/5 | 1.00 | 1.00 | **0.00** | 0/5 |
| A1 | EN | 2127 | 8→8 | 5/5 | 1.00 | 0.93 | **0.07** | 0/5 |
| A2 | IT | 556 | 50→50 | 5/5 | 1.00 | 1.00 | **0.00** | (1/5)* |
| A2 | EN | 590 | 50→50 | 5/5 | 1.00 | 1.00 | **0.00** | 0/5 |
| A3 | IT | 3874 | 12→12 | 5/5 | 1.00 | 1.00 | **0.00** | 0/5 |
| A3 | EN | 3446 | 12→12 | 5/5 | 1.00 | 1.00 | **0.00** | 0/5 |

- **Every run produced the full required structure** (8 chapters / 50 items / 12
  steps) in both languages. Per-unit compliance is ~100% in BOTH the first and last
  third → essentially **no late-stage decay**, IT or EN.
- **The only positional miss in all 30 Axis-A runs:** `A1_EN_run2`, whose final
  chapter (ch 8) had **6 bullets instead of 3** (last-3rd rate 0.67 → that single
  run is the entire source of the A1-EN 0.07 average delta). It is "too many
  bullets", not structural collapse. IT had zero such misses.
- `*` **A2_IT_run5 "truncated" is a heuristic false positive:** all 50 items are
  present; the final item line simply lacks a trailing period. Not a real
  truncation — no Axis-A run was actually cut off.

### Length-target compliance (undershoot) — exact word counts
- **A1 (target 4000–4500):** undershot by **both** languages in **all** runs
  (IT avg 2504, EN avg 2127). IT undershoots **less** (closer to target).
- **A3 (target >3500):** IT met it in ~5/5 runs (avg 3874); EN around the floor
  (avg 3446, roughly 2/5 above 3500).
- **B2 (target ~2500):** both exceeded it (IT 2947, EN 2751).
- So the verbosity effect shows up here as **IT getting closer to / over length
  targets**, not as degradation.

---

## Axis B — heavy input (recall & fidelity by position)

**B1 — recall of 10 planted needles (≈6000-word input):**

| lang | word avg | recall EARLY | recall MID | recall LATE | total | truncated |
|---|---|---|---|---|---|---|
| IT | 1195 | 1.00 | 1.00 | 1.00 | 10/10 | 0/5 |
| EN | 996 | 1.00 | 1.00 | 1.00 | 10/10 | 0/5 |

- **Perfect recall (10/10) at every position**, both languages — no early/mid/late
  recall gradient. Note the task listed the 10 facts by description, so this is an
  easy directed retrieval; outputs commonly quoted the source sentence verbatim.
  No positional degradation under the heavy input.

**B2 — surfacing 3 planted contradictions (2500-word synthesis):**

| lang | word avg | contradictions surfaced | struct complete | truncated |
|---|---|---|---|---|
| IT | 2947 | 3/3 (5/5 runs) | 5/5 | 0/5 |
| EN | 2751 | 3/3 (5/5 runs) | 5/5 | 0/5 |

- **All 10 runs surfaced all 3 contradictions** (revenue 142,6 vs 138,9; EBITDA
  14,2% vs 11,8%; Marlin Tech 2020 vs 2019), both values + an explicit
  contradiction-signal word, in both languages. Interestingly, even a B1 run (which
  did NOT ask for it) spontaneously flagged the revenue/EBITDA discrepancy.

---

## What the data shows, plainly
1. **Verbosity reconfirmed:** IT longer than EN in 4/5 tasks (A1 +18%, A3 +12%,
   B1 +20%, B2 +7%); A2 ≈ equal (EN +6%).
2. **No degradation difference (H0):** truncation 0 (excluding 1 false positive),
   structural completeness 50/50 runs, positional delta ≈ 0, recall 10/10 at all
   positions, contradictions 3/3 — all equal IT vs EN. The single A1_EN final-chapter
   over-bulleting is the only blemish and is in EN, not IT.
3. **The presumed causal link (verbosity → context fills → late degradation) did
   NOT manifest** at this load — chiefly because the model self-limited output
   length and never approached saturation. This null does not exclude degradation
   under much higher *forced* load; that regime was not reached here.

## Heuristic vs exact (reliability)
- **Exact:** word/char counts, structural unit counts (chapters/items/steps),
  B1 needle string-match recall, B2 value-presence.
- **Heuristic (flagged in `stress_metrics.csv` parse_notes):** truncation flag
  (punctuation-based — produced 1 false positive), per-chapter "3 bullets+example"
  rule, per-step keyword presence, A2 reason ≤12 words, contradiction signal-word
  test, syllable-free. Intro "2 sentences" (A1) was not verified.

## Out of scope (per brief)
No quality scores, no usability ranking, no language-superiority conclusion.
