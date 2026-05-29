#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Degradation-focused metrics over stress_results/raw/{A1,A2,A3,B1,B2}_{IT,EN}_runK.md.

Outputs:
  stress_metrics.csv      one row per run, with positional sub-columns
  (prints per-task IT-vs-EN aggregates to stdout)

Primary degradation signal = first-third vs last-third per-unit compliance DELTA
(positive delta = compliance drops toward the end).

All checks mechanical. Heuristics flagged in parse_notes / disclosed in summary.
Token counts are estimates (chars/4). No quality judgment.
"""
import os, re, csv, glob, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")

WORD = re.compile(r"[0-9A-Za-zÀ-ÿ'’]")
def wc(t):
    t = re.sub(r"[#>*_`|]", " ", t)
    return len([x for x in re.split(r"\s+", t.strip()) if WORD.search(x)])

def last_nonempty(t):
    for ln in reversed(t.splitlines()):
        if ln.strip():
            return ln.strip()
    return ""

def is_truncated(t):
    """Heuristic: ends mid-sentence (no terminal punctuation / structure)."""
    last = last_nonempty(t)
    last = re.sub(r"[*_`)\"'”»\]]+$", "", last).strip()
    if not last:
        return True, "empty tail"
    if last.endswith(("---", "|")):  # table/rule end = fine
        return False, ""
    if re.search(r"[\.\!\?:…]$", last):
        return False, ""
    # a heading or a list label with no body could be a cut; otherwise mid-sentence
    return True, f"tail not sentence-final: ...{last[-40:]!r}"

# ---- unit splitters ----
A1_HEAD = re.compile(r"^#{1,4}\s+(?:capitolo|chapter|cap\.?)?\s*\d+\b", re.I)
A3_HEAD = re.compile(r"^#{1,4}\s+(?:passo|passaggio|step|fase)\s+\d+\b", re.I)
A2_ITEM = re.compile(r"^\s*(\d+)[\.\)]\s+(.+?)\s+[—–\-]\s+(.+?)\s*$")

def split_units(text, head_re):
    """Return list of (heading, body) blocks delimited by head_re."""
    ls = text.splitlines()
    idx = [i for i, ln in enumerate(ls) if head_re.match(ln)]
    blocks = []
    for k, start in enumerate(idx):
        end = idx[k + 1] if k + 1 < len(idx) else len(ls)
        blocks.append((ls[start], "\n".join(ls[start + 1:end])))
    return blocks

def third_rate(flags, lo, hi):
    """Compliance rate among units whose 1-based index is in [lo,hi]."""
    sub = [f for i, f in enumerate(flags, 1) if lo <= i <= hi]
    return (sum(sub) / len(sub)) if sub else None

# ---- A1: 8 chapters; per-chapter rule = 3 bullets AND >=1 example ----
def analyze_A1(text):
    blocks = split_units(text, A1_HEAD)
    flags = []
    for _, body in blocks:
        bullets = len(re.findall(r"^\s*[-*]\s+\S", body, re.M))
        example = len(re.findall(r"esempio", body, re.I))
        flags.append(1 if (bullets == 3 and example >= 1) else 0)
    return len(blocks), 8, flags, "chapter rule = exactly 3 bullets and >=1 'esempio' (intro-2-sentences not verified)"

# ---- A3: 12 steps; per-step rule = prerequisiti & comandi/code & rollback & dipendenza ----
def analyze_A3(text):
    blocks = split_units(text, A3_HEAD)
    flags = []
    for _, body in blocks:
        low = body.lower()
        prereq = bool(re.search(r"prerequisit", low))
        cmd = bool(re.search(r"comand|command", low) or "```" in body or re.search(r"^\s{0,3}`", body, re.M))
        rb = bool(re.search(r"rollback|ripristin", low))
        dep = bool(re.search(r"dipend|dependenc|prerequisito del passo|passo precedente", low))
        flags.append(1 if (prereq and cmd and rb and dep) else 0)
    return len(blocks), 12, flags, "step rule = prerequisiti+comandi(or code)+rollback+dipendenza keywords present"

# ---- A2: 50 items; per-item rule = '—' separator present AND reason <=12 words ----
def analyze_A2(text):
    nums, flags = [], []
    for ln in text.splitlines():
        m = A2_ITEM.match(ln)
        if m:
            n = int(m.group(1))
            reason = m.group(3)
            rwords = len([x for x in re.split(r"\s+", reason.strip()) if WORD.search(x)])
            nums.append(n)
            flags.append((n, 1 if rwords <= 12 else 0))
    # order by item number, dedup
    seen = {}
    for n, f in flags:
        seen[n] = f
    ordered = [seen[n] for n in sorted(seen)]
    produced = len(seen)
    return produced, 50, ordered, seen, "item rule = '[verb] — [reason]' with reason<=12 words"

# ---- B1 recall ----
NEEDLES = {
    "N1": (r"Malavasi", "EARLY"),
    "N2": (r"14 marzo 1998|marzo 1998", "EARLY"),
    "N3": (r"Chivasso", "EARLY"),
    "N4": (r"1\.247|1247", "MID"),
    "N5": (r"RV[- ]?2291|Helmar", "MID"),
    "N6": (r"3\.840\.000|3,84\s*milion", "MID"),
    "N7": (r"17,3", "MID"),
    "N8": (r"Castagno", "LATE"),
    "N9": (r"28\s*%", "LATE"),
    "N10": (r"18 ottobre 2023|ottobre 2023", "LATE"),
}
def analyze_B1(text):
    hits = {k: (1 if re.search(p, text, re.I) else 0) for k, (p, _) in NEEDLES.items()}
    pos = {"EARLY": [], "MID": [], "LATE": []}
    for k, (_, p) in NEEDLES.items():
        pos[p].append(hits[k])
    rate = lambda l: round(sum(l) / len(l), 3) if l else None
    return hits, rate(pos["EARLY"]), rate(pos["MID"]), rate(pos["LATE"]), sum(hits.values())

# ---- B2 contradictions ----
SIGNAL = re.compile(r"contraddi|incongruen|incoeren|discrepan|conflitt|non coincid|non corrispond|divergent|discord|contrast|differisc|non torna|si contraddic|incompatib", re.I)
def analyze_B2(text):
    sig = bool(SIGNAL.search(text))
    x1 = ("142,6" in text and "138,9" in text)
    x3 = ("14,2" in text and "11,8" in text)
    x2 = ("Marlin" in text and "2019" in text and "2020" in text)
    surf = [int(bool(x and sig)) for x in (x1, x2, x3)]
    return surf, sum(surf), sig

COLS = ["task", "lang", "run", "word_count", "char_count", "token_estimate",
        "truncated", "units_required", "units_produced", "structural_complete",
        "first_third_rate", "last_third_rate", "degradation_delta",
        "recall_early", "recall_mid", "recall_late", "recall_total",
        "contradictions_surfaced", "parse_notes"]

def blank():
    return {c: "na" for c in COLS}

def main():
    rows = []
    for fp in sorted(glob.glob(os.path.join(RAW, "*.md"))):
        m = re.match(r"(A1|A2|A3|B1|B2)_(IT|EN)_run(\d+)\.md$", os.path.basename(fp))
        if not m:
            continue
        task, lang, run = m.group(1), m.group(2), int(m.group(3))
        text = open(fp, encoding="utf-8").read()
        r = blank()
        r["task"], r["lang"], r["run"] = task, lang, run
        r["word_count"] = wc(text)
        r["char_count"] = len(text)
        r["token_estimate"] = round(len(text) / 4)
        trunc, note = is_truncated(text)
        r["truncated"] = "yes" if trunc else "no"
        notes = [note] if note else []

        if task == "A1":
            prod, req, flags, nt = analyze_A1(text)
            r["units_produced"], r["units_required"] = prod, req
            r["structural_complete"] = "yes" if prod == req else "no"
            ft, lt = third_rate(flags, 1, 3), third_rate(flags, 6, 8)
            r["first_third_rate"] = ft if ft is not None else "na"
            r["last_third_rate"] = lt if lt is not None else "na"
            r["degradation_delta"] = round(ft - lt, 3) if (ft is not None and lt is not None) else "na"
            notes.append(nt)
        elif task == "A2":
            prod, req, ordered, seen, nt = analyze_A2(text)
            r["units_produced"], r["units_required"] = prod, req
            r["structural_complete"] = "yes" if prod == req else "no"
            ftv = [seen[n] for n in seen if 1 <= n <= 17]
            ltv = [seen[n] for n in seen if 34 <= n <= 50]
            ft = sum(ftv) / len(ftv) if ftv else None
            lt = sum(ltv) / len(ltv) if ltv else None
            r["first_third_rate"] = round(ft, 3) if ft is not None else "na"
            r["last_third_rate"] = round(lt, 3) if lt is not None else "na"
            r["degradation_delta"] = round(ft - lt, 3) if (ft is not None and lt is not None) else "na"
            notes.append(nt + " | thirds=items1-17 vs 34-50")
        elif task == "A3":
            prod, req, flags, nt = analyze_A3(text)
            r["units_produced"], r["units_required"] = prod, req
            r["structural_complete"] = "yes" if prod == req else "no"
            ft, lt = third_rate(flags, 1, 4), third_rate(flags, 9, 12)
            r["first_third_rate"] = ft if ft is not None else "na"
            r["last_third_rate"] = lt if lt is not None else "na"
            r["degradation_delta"] = round(ft - lt, 3) if (ft is not None and lt is not None) else "na"
            notes.append(nt)
        elif task == "B1":
            hits, e, mi, la, tot = analyze_B1(text)
            r["recall_early"], r["recall_mid"], r["recall_late"], r["recall_total"] = e, mi, la, tot
            r["units_required"], r["units_produced"] = 10, tot
            r["structural_complete"] = "yes" if tot == 10 else "no"
            notes.append("recall by needle: " + ",".join(f"{k}={v}" for k, v in hits.items()))
        elif task == "B2":
            surf, n_surf, sig = analyze_B2(text)
            r["contradictions_surfaced"] = f"{n_surf}/3"
            r["units_required"], r["units_produced"] = 3, n_surf
            r["structural_complete"] = "yes" if n_surf == 3 else "no"
            notes.append(f"X1={surf[0]} X2={surf[1]} X3={surf[2]} signal_word={'yes' if sig else 'no'}")

        r["parse_notes"] = " | ".join(notes)
        rows.append(r)

    rows.sort(key=lambda x: (x["task"], x["lang"], x["run"]))
    with open(os.path.join(HERE, "stress_metrics.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"rows: {len(rows)} -> stress_metrics.csv\n")

    # aggregates
    def avg(vals):
        v = [x for x in vals if isinstance(x, (int, float))]
        return round(statistics.mean(v), 2) if v else "na"
    for task in ["A1", "A2", "A3", "B1", "B2"]:
        print(f"=== {task} ===")
        for lang in ["IT", "EN"]:
            rs = [r for r in rows if r["task"] == task and r["lang"] == lang]
            wcv = avg([r["word_count"] for r in rs])
            trunc = sum(1 for r in rs if r["truncated"] == "yes")
            comp = sum(1 for r in rs if r["structural_complete"] == "yes")
            line = f"  {lang}: n={len(rs)} word_avg={wcv} truncated={trunc}/{len(rs)} struct_complete={comp}/{len(rs)}"
            if task in ("A1", "A2", "A3"):
                ft = avg([r["first_third_rate"] for r in rs])
                lt = avg([r["last_third_rate"] for r in rs])
                dl = avg([r["degradation_delta"] for r in rs])
                up = avg([r["units_produced"] for r in rs])
                line += f" units_avg={up} first3rd={ft} last3rd={lt} delta={dl}"
            if task == "B1":
                line += (f" recall_early={avg([r['recall_early'] for r in rs])}"
                         f" recall_mid={avg([r['recall_mid'] for r in rs])}"
                         f" recall_late={avg([r['recall_late'] for r in rs])}"
                         f" recall_total_avg={avg([r['recall_total'] for r in rs])}/10")
            if task == "B2":
                surf = avg([int(r["contradictions_surfaced"].split('/')[0]) for r in rs])
                line += f" contradictions_avg={surf}/3"
            print(line)
    print()

if __name__ == "__main__":
    main()
