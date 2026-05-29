# Summary — IT vs EN instruction-language test (objective metrics only)

This file reports **measurable facts only**. It contains **no quality judgments**
and makes **no claim that one language is better**. All per-run data is in
`metrics.csv`; full machine-made averages are in `summary_tables.md`; raw outputs
are in `raw/`; method and declarations are in `methodology.md`; sample inputs are
in `sample_inputs.md`.

## Run declaration (held constant for IT and EN)
- **Model:** sub-agents with `model: opus` → **claude-opus-4-7** (Opus 4.7).
- **Isolation:** 150 runs = 15 patterns × 2 languages × 5 repetitions; **one fresh
  sub-agent per run** (no shared context between any two runs).
- **Design:** every EN prompt ends with "Respond in Italian" (P6: "Field values in
  Italian where applicable"), so **both languages produce Italian output** — only the
  *instruction language* differs. Prompts run verbatim; identical sample input reused
  across the IT and EN side of each pair.
- **Could not control / disclosed:** temperature not settable or readable for
  sub-agents (identical path for IT/EN, but not certified = 1.0); exact API token
  counts not accessible → `token_estimate` = chars/4.
- All 150 runs present; **no anomalies, no wrapper leakage** detected.

## Data reliability — read before interpreting
Metrics split into two tiers. Treat tier-2 IT-vs-EN gaps with caution.

**Tier 1 — exact / high-confidence (computed mechanically, language-agnostic):**
- `word_count`, `char_count`, `token_estimate` (every pattern)
- length compliance for whole-output word limits: **P1, P2, P3, P11**
- `format_compliant`: JSON validity (**P6**), table presence (**P5, P7, P14**),
  bullet/agenda structure (**P4, P13**)
- item counts that are cleanly enumerated: **P4** (bullets), **P6** (fields/reqs),
  **P10** (ideas), **P12** (names), **P13** (time-block coverage)
- forbidden-element presence via regex with negation-awareness: **P1, P3, P10, P11, P13**

**Tier 2 — heuristic (structure parsed from variable markdown; gaps may be artifacts):**
- **P5** winner-motivation word count (keyword-matched line; sometimes grabs the short
  "Vincitore: X" header or isn't matched at all → `na`).
- **P7** pro/con counts (over-counts when a run adds a second table — e.g. IT run2 read
  pro=18/con=19).
- **P8** "5 assumptions" (numbered-heading detection; IT run3 parsed 0 although
  `fragility_words=15` shows the content is present).
- **P9** "3 premises" (counts rating words *solida/debole/discutibile* in the evaluation
  section; **EN often phrases the rating differently, so EN's lower count is likely a
  vocabulary/parsing artifact, not a real miss**).
- **P11** "3 subheadings" (counts level-≥2 markdown headings; a titled takeaway/intro
  counts as a 4th heading — see per-run counts below).
- **P15** "3–5 milestones" (counts headings containing "milestone"; IT run4 over-segmented
  to 9).
Per-run `parse_notes` in `metrics.csv` flag each heuristic.

---

## Cross-pattern factual observations (Tier-1, high confidence)

1. **Output length.** In the longer-form generative/analytical patterns, the
   Italian-instruction runs produced **more words** than the English-instruction runs
   (same Italian output language, same input):
   - P4: IT avg **201** words vs EN **163** (+23%)
   - P10: IT **343** vs EN **255** (+35%)
   - P8: IT **832** vs EN **703** (+18%)
   - P14: IT **497** vs EN **456** (+9%)
   - P15: IT **896** vs EN **755** (+19%)
   In the short constrained-prose patterns (P1/P2/P3) and several structured patterns
   (P5, P7, P9, P11, P12, P13) the two are within ~5% and the direction is mixed
   (EN slightly longer in P5, P7, P9, P11, P12, P13). `token_estimate` tracks
   `char_count`, so where IT is longer it also consumes more output tokens.

2. **Explicit length limits were met equally.** For every whole-output word limit
   (P1 ≤120, P2 ≤80, P3 ≤90), **both** IT and EN complied **5/5**. P11 (500–600):
   IT 4/5, EN 3/5 within range; both overshoot by a small margin when they miss
   (max observed 622 IT / 619 EN).

3. **Forbidden elements were never actually used**, in either language (P1, P3, P11,
   P13: 0/5 violations each side). In P10 the forbidden terms appear only inside an
   explicit *avoidance disclaimer* ("ho evitato webinar, ebook…") — counted as
   `no(disclaimer)`, not a violation — in IT 4/5 and EN 3/5 runs.

4. **Structured-format compliance was identical** where measured mechanically:
   P6 valid JSON 10/10 (5 fields, 3 requirements, no text outside JSON, both languages);
   P5 table+conclusion 10/10; P13 agenda covers 0–45 min with a ≥5-min "decisioni e next
   step" final block 10/10; P14 weekly table with 5 weekday columns 10/10.

5. **Clean item-count compliance was identical** for the reliably-countable patterns:
   P4 = 5 bullets (10/10), P10 = 10 ideas (10/10), P12 = 8 names (10/10), all both
   languages. Differences appear only in Tier-2 (heuristic) counts — see caveats.

---

## Per-pattern detail

Tables show IT vs EN. "compliant" = runs meeting the rule / runs where it applies.
Word counts are exact; flagged heuristics carry a note.

### Section 1 — Communication

**Pattern 1 — Client email, 10-day delay (≤120 words).** No placeholder input.
| metric | IT | EN |
|---|---|---|
| word_count avg | 103.4 | 98.2 |
| ≤120 words | 5/5 | 5/5 |
| forbidden ("ci scusiamo per il disagio") | 0/5 | 0/5 |
- Both well under the 120-word cap (IT runs 93–109; EN 94–111). No forbidden formula in any run.

**Pattern 2 — Difficult message to a collaborator (≤80 words).** No placeholder input.
| metric | IT | EN |
|---|---|---|
| word_count avg | 73.2 | 74.4 |
| ≤80 words | 5/5 | 5/5 |
- Both comply 5/5; lengths near-identical (IT 68–77, EN 66–79). Forbidden ("passive-aggressive/threat") is semantic → not mechanically checked.

**Pattern 3 — B2B follow-up after silence (≤90 words).** No placeholder input.
| metric | IT | EN |
|---|---|---|
| word_count avg | 76.6 | 74.8 |
| ≤90 words | 5/5 | 5/5 |
| forbidden ("spero stia bene") | 0/5 | 0/5 |
- Both comply 5/5; no forbidden phrase in any run.

### Section 2 — Analysis

**Pattern 4 — Strategic document summary (5 bullets + ≤80-word paragraph).**
Input: internal Q1 retention report (~210 words). 
| metric | IT | EN |
|---|---|---|
| word_count avg (whole) | 201 | 163.4 |
| final-paragraph words avg | 75.2 | 69.8 |
| paragraph ≤80 words | 5/5 | 5/5 |
| exactly 5 bullets | 5/5 | 5/5 |
| format (5 bullets + para) | 5/5 | 5/5 |
- Identical structural compliance. IT whole output ~23% longer; IT's constrained final
  paragraph also sits closer to the 80-word cap (75 vs 70 avg).

**Pattern 5 — Compare two proposals (table + ≤30-word winner reasoning).**
Input: two CRM vendor proposals (Alfa vs Beta).
| metric | IT | EN |
|---|---|---|
| word_count avg (whole) | 277 | 298.8 |
| 4 dimension rows | 5/5 | 5/5 |
| table + conclusion present | 5/5 | 5/5 |
| winner reasoning ≤30 words (HEURISTIC) | 1/5 | 3/3* |
- *EN: winner line keyword-matched in only 3/5 runs (other 2 declared the winner without
  the word "vincitore" → `na`). IT run4 matched a 9-word header instead of the motivation.
  Where measured: IT winner line ran ~31 words (just over 30) in 4/5; EN measured runs 28–30.
  **Treat the winner-line metric as heuristic.** Table/dimension compliance is exact and identical.

**Pattern 6 — Structured JSON extraction (valid JSON, 5 fields, ≤3 requirements).**
Input: inbound e-learning RFP email (Tecnimont Solutions).
| metric | IT | EN |
|---|---|---|
| word_count avg | 41.8 | 40.8 |
| valid JSON | 5/5 | 5/5 |
| 5 fields / ≤3 requirements | 5/5 | 5/5 |
| text outside JSON | 0/5 | 0/5 |
- Fully identical and fully compliant both languages. (IT runs wrapped JSON in a
  ```` ```json ```` fence; EN emitted bare JSON — both parse; no prose outside the object.)

### Section 3 — Structured thinking

**Pattern 7 — Pro/Con with weights (table, 4–6 each, ≤50-word recommendation).**
Input: decision "switch from per-seat to usage-based pricing".
| metric | IT | EN |
|---|---|---|
| word_count avg | 440.6 | 457.4 |
| recommendation ≤50 words | 5/5 | 5/5 |
| table present | 5/5 | 5/5 |
| Pro 4–6 & Con 4–6 (HEURISTIC) | 4/5 | 5/5 |
- Recommendation length compliant 10/10. The single IT "non-compliant" is a **parser
  artifact**: IT run2 added a second table, read as pro=18/con=19; the other 9 runs are
  4–6 on both sides. Lengths near-identical.

**Pattern 8 — Stress-test 5 hidden assumptions.**
Input: decision "open a NYC office within 12 months, 40% of annual budget".
| metric | IT | EN |
|---|---|---|
| word_count avg | 832 | 702.6 |
| exactly 5 assumptions (HEURISTIC) | 4/5 | 5/5 |
- IT ~18% longer. The one IT "miss" is a parse artifact (run3: numbered-heading detection
  returned 0, but `fragility_words=15` shows 5 rated assumptions are present). Treat the
  count as heuristic; no reliable IT/EN difference here.

**Pattern 9 — Critically evaluate an argument (3 premises, each rated).**
Input: argument "we should eliminate the free plan".
| metric | IT | EN |
|---|---|---|
| word_count avg | 349 | 376.8 |
| 3 premises rated (HEURISTIC) | 5/5 | 2/5 |
- **The IT-vs-EN gap here is most likely a vocabulary/parsing artifact, not a real
  difference.** The metric counts the words *solida/debole/discutibile* in the evaluation
  section; EN runs frequently rate premises with other wording, so they score lower on the
  keyword match. EN is ~8% longer by word count. Verify P9 manually before drawing any
  conclusion.

### Section 4 — Creation

**Pattern 10 — 10 constrained B2B SaaS launch ideas.** No placeholder input.
| metric | IT | EN |
|---|---|---|
| word_count avg | 343.4 | 254.6 |
| exactly 10 ideas | 5/5 | 5/5 |
| forbidden (webinar/ebook/discount/social) | 0/5 | 0/5 |
- Both produced exactly 10 ideas every run, with **no** forbidden idea type in either
  language. Forbidden terms appeared only inside avoidance disclaimers (IT 4/5, EN 3/5).
  IT output ~35% longer (per-idea title ≤8 / step ≤15 word sub-limits were **not** machine-checked).

**Pattern 11 — 500–600-word article draft (3 subheadings).**
Input: topic "why most Italian SMEs fail SaaS customer onboarding".
| metric | IT | EN |
|---|---|---|
| word_count avg | 580.8 | 590.4 |
| within 500–600 words | 4/5 | 3/5 |
| exactly 3 subheadings (HEURISTIC) | 2/5 | 0/5 |
| forbidden openings/conclusions | 0/5 | 0/5 |
- Word-length: both mostly in-range, small overshoots (IT run2 622; EN run4 619, run5 601).
  Subheading counts (level-≥2 headings) per run: **IT = 3,4,4,4,3 ; EN = 4,4,4,4,4**. The
  "4th" heading is typically a titled takeaway/intro; the strict "==3" rule marks those as
  non-compliant — read the counts, not the pass/fail. No forbidden opening/closing clichés in any run.

**Pattern 12 — 8 product names (≤3 syllables each).**
Input: async stand-up tool for remote teams.
| metric | IT | EN |
|---|---|---|
| word_count avg | 299.6 | 304.6 |
| exactly 8 names | 5/5 | 5/5 |
| names with >3-syllable estimate | 0/5 | 0/5 |
- Both produced 8 names every run; all names ≤3 syllables by the vowel-group estimate
  (heuristic). Lengths near-identical.

### Section 5 — Productivity

**Pattern 13 — 45-minute meeting agenda.**
Input: topic "alignment on the delayed reporting dashboard release".
| metric | IT | EN |
|---|---|---|
| word_count avg | 431 | 438 |
| blocks cover 0–45 min + ≥5-min final "decisions" block | 5/5 | 5/5 |
| timed-block format | 5/5 | 5/5 |
| forbidden ("discussione aperta") | 0/5 | 0/5 |
- Fully compliant and near-identical both languages; every run ends with a ≥5-min
  decisions/next-steps block and avoids generic buffers.

**Pattern 14 — Prioritized weekly plan (Mon–Fri table, ≤3 tasks/day).**
Input: list of 9 weekly tasks.
| metric | IT | EN |
|---|---|---|
| word_count avg | 496.6 | 456.4 |
| 5 weekday columns present | 5/5 | 5/5 |
| weekly-table format | 5/5 | 5/5 |
- Both produced a 5-day table with deep/shallow/meeting category labels every run
  (≤3-tasks/day not strictly machine-counted). IT ~9% longer.

**Pattern 15 — Project breakdown into milestones/tasks.**
Input: "migrate on-prem infrastructure to AWS with zero downtime".
| metric | IT | EN |
|---|---|---|
| word_count avg | 896 | 755.2 |
| 3–5 milestones (HEURISTIC) | 4/5 | 5/5 |
| critical path marked | 5/5 | 5/5 |
- Every run marks a critical path. IT ~19% longer (IT run3 a 1191-word outlier). The IT
  "miss" is a parse artifact (run4 over-segmented to 9 milestone-headings). Milestone count
  is heuristic.

---

## What the numbers do NOT show (kept out per brief)
No subjective quality scores, no "which output is more usable", no judgment of which
language reasons better. Those interpretations are yours to make from this data and the
raw outputs in `raw/`.
