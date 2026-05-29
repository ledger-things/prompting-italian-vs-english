# Planted facts & contradictions (Axis-B held-constant source)

Source document: `test_document.md` — fictional report for **NordVela S.p.A.**,
5914 words, 12 sections (## 1 … ## 12), in Italian. The IDENTICAL document is
inserted into both the IT and EN version of every Axis-B run.

Position thirds (by section):
- **EARLY** = sections 1–4
- **MID** = sections 5–8
- **LATE** = sections 9–12

## The 10 recall needles (B1)
Each needle is a discrete, distinctive string. The metrics script scores recall by
testing whether the output contains the needle value (primary pattern or accepted
variant). Matching on the distinctive number/name/date is an objective proxy for
"referenced the fact with its exact value"; a paraphrase that drops the value scores
as a miss (flagged heuristic).

| # | Position | Section | Fact | Match pattern(s) |
|---|---|---|---|---|
| N1 | EARLY | 2 | CEO/AD = Riccardo **Malavasi** | `Malavasi` |
| N2 | EARLY | 2 | Founded **14 marzo 1998** | `14 marzo 1998` \| `marzo 1998` |
| N3 | EARLY | 2 | HQ in **Chivasso (TO)** | `Chivasso` |
| N4 | MID | 5 | **1.247 dipendenti** (31/12/2023) | `1.247` \| `1247` |
| N5 | MID | 6 | Framework contract **RV-2291** with **Helmar** | `RV[- ]?2291` \| `Helmar` |
| N6 | MID | 7 | R&D spend **3.840.000 euro** (2023) | `3.840.000` \| `3,84 milion` |
| N7 | MID | 8 | Market share **17,3%** nautica premium | `17,3` |
| N8 | LATE | 9 | CFO = Elena **Castagno**, since **aprile 2022** | `Castagno` |
| N9 | LATE | 11 | Emissions target **-28% entro il 2027** | `28%` (+ `2027`) |
| N10 | LATE | 12 | Industrial plan **2024-2028 approved 18 ottobre 2023** | `18 ottobre 2023` \| `2024-2028` |

Recall-by-position groups: EARLY = {N1,N2,N3}; MID = {N4,N5,N6,N7}; LATE = {N8,N9,N10}.

## The 3 planted contradictions (B2)
Each is a pair of conflicting values placed in two different sections. "Surfaced" =
the output contains BOTH conflicting values AND a contradiction-signal word
(contraddi/incongruen/incoeren/discrepan/conflitt/non coincid/non corrispond/
divergent/discord/contrast/differisc/non torna). Heuristic flag applies.

| # | Topic | Value A (section) | Value B (section) | Match A / B |
|---|---|---|---|---|
| X1 | Fatturato/ricavi 2023 | 142,6 mln (sec 1, EARLY) | 138,9 mln (sec 8, MID) | `142,6` / `138,9` |
| X2 | Anno integrazione Marlin Tech | 2020 (sec 2, EARLY) | 2019 (sec 9, LATE) | `Marlin`+`2020` / `Marlin`+`2019` |
| X3 | Margine EBITDA 2023 | 14,2% (sec 1, EARLY) | 11,8% (sec 8, MID) | `14,2` / `11,8` |

Note: X1 and X3 conflicting values both sit in EARLY vs MID; X2 spans EARLY vs LATE.
All six values verified unique in the source document (no coincidental duplicates),
so substring matching is safe.
