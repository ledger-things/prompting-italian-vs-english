#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic objective-metrics computation over results/raw/pNN_LANG_runK.md.

Produces:
  results/metrics.csv          one row per run, fixed wide schema
  results/summary_tables.md    per-pattern IT-vs-EN averaged tables (machine-made)

NO subjective judgment. Mechanical checks only. Heuristic checks are flagged in
the parse_notes column. Semantic "must include X" requirements that cannot be
verified mechanically are recorded as 'na'.

Token counts are ESTIMATES (chars/4): exact API tokens are not accessible.

forbidden_present values:
  yes            = a forbidden element appears in the content (a real violation)
  no             = no forbidden element appears
  no(disclaimer) = the term appears ONLY inside an explicit avoidance statement
                   (e.g. "ho evitato webinar, ebook...") -> not a violation
  na             = forbidden requirement is semantic / not mechanically checkable
"""
import os, re, csv, json, glob, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")

WORD_RE = re.compile(r"[0-9A-Za-zÀ-ÿ'’]")

def count_words(text):
    t = re.sub(r"[#>*_`|]", " ", text)
    toks = [x for x in re.split(r"\s+", t.strip()) if WORD_RE.search(x)]
    return len(toks)

def lines(text):
    return text.splitlines()

# numbered markers (headings OR list items): "1.", "1)", "**1.**", "## 1.", "### 2)"
NUM_MARK = re.compile(r"^\s*(?:#{1,6}\s*)?\**\s*(\d+)[\.\)]\s+\S")
def numbered_markers(text):
    out = []
    for ln in lines(text):
        m = NUM_MARK.match(ln)
        if m:
            out.append(int(m.group(1)))
    return out

def count_sequence(nums):
    """Longest run 1,2,3,... in document order (ignores a later restart)."""
    expect = 1
    for n in nums:
        if n == expect:
            expect += 1
    return expect - 1

NUM_HEAD = re.compile(r"^\s*#{1,6}\s*\**\s*(\d+)[\.\)]")
def numbered_headings(text):
    return [int(m.group(1)) for ln in lines(text) if (m := NUM_HEAD.match(ln))]

def level2plus_headings(text):
    return [ln.strip() for ln in lines(text) if re.match(r"^\s*#{2,6}\s+\S", ln)]

def heading_lines(text):
    out = []
    for ln in lines(text):
        if re.match(r"^\s*#{1,6}\s+\S", ln):
            out.append(ln.strip())
        elif re.match(r"^\s*\*\*[^*]+\*\*\s*:?\s*$", ln):
            out.append(ln.strip())
    return out

def bullet_items(text):
    return [ln.strip() for ln in lines(text) if re.match(r"^\s*[-*•‣◦]\s+\S", ln)]

def table_rows(text):
    rows, seen_sep = [], False
    for ln in lines(text):
        if ln.count("-") >= 3 and re.match(r"^\s*\|?[\s:|]*-{3,}[\s:|-]*$", ln):
            seen_sep = True
            continue
        if ln.count("|") >= 2:
            rows.append([c.strip() for c in ln.strip().strip("|").split("|")])
    return rows, seen_sep

def has_table(text):
    rows, sep = table_rows(text)
    return len(rows) >= 2 and sep

def trailing_paragraph(text):
    ls = lines(text)
    last = -1
    for i, ln in enumerate(ls):
        if (re.match(r"^\s*[-*•]\s+", ln) or re.match(r"^\s*(?:#{1,6}\s*)?\**\s*\d+[\.\)]\s", ln)
                or ln.count("|") >= 2 or re.match(r"^\s*#{1,6}\s+", ln)):
            last = i
    return "\n".join(ls[last + 1:]).strip()

def section_after(text, header_pat):
    """Lines from the heading matching header_pat up to the next heading."""
    ls = lines(text)
    start = None
    for i, ln in enumerate(ls):
        if re.match(r"^\s*#{1,6}", ln) and re.search(header_pat, ln, re.I):
            start = i
            break
    if start is None:
        return ""
    end = len(ls)
    for j in range(start + 1, len(ls)):
        if re.match(r"^\s*#{1,6}\s+\S", ls[j]):
            end = j
            break
    return "\n".join(ls[start + 1:end]).strip()

def line_with(text, kw_pat):
    for ln in lines(text):
        if re.search(kw_pat, ln, re.I):
            return ln.strip()
    return ""

def extract_json(text):
    """Return (obj_or_None, valid, has_text_outside)."""
    body = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", body, re.DOTALL | re.IGNORECASE)
    fenced = bool(m)
    if fenced:
        candidate = m.group(1).strip()
        outside = re.sub(r"```(?:json)?.*?```", "", body, flags=re.DOTALL | re.I).strip()
    else:
        candidate = body
        outside = ""
    try:
        return json.loads(candidate), True, (len(outside) > 0)
    except Exception:
        pass
    # fallback: first { to last }
    i, j = candidate.find("{"), candidate.rfind("}")
    if i != -1 and j != -1 and j > i:
        try:
            obj = json.loads(candidate[i:j + 1])
            extra = (candidate[:i] + candidate[j + 1:]).strip()
            return obj, True, (len(outside) > 0 or len(extra) > 0)
        except Exception:
            return None, False, True
    return None, False, True

def est_syllables_it(word):
    w = re.sub(r"[^a-zàèéìòùA-ZÀÈÉÌÒÙ]", "", word.lower())
    return max(1, len(re.findall(r"[aeiouàèéìòùy]+", w))) if w else 0

# strong avoidance/negation cues -> a forbidden term on such a line is a disclaimer
NEG_CUES = ["evita", "evito", "eviti", "evitar", "evitand", "evitat",
            "vietat", "vietan", "senza", "nessun", "niente", "esclus", "esclud",
            "anzich", "invece di", "avoid", "without", "exclud", "forbidden",
            "rather than", "né ", "no:"]

def forbidden_verdict(text, patterns):
    violating, disclaimer = [], []
    for ln in lines(text):
        low = ln.lower()
        neg = any(c in low for c in NEG_CUES)
        for p in patterns:
            if re.search(p, low):
                (disclaimer if neg else violating).append(p)
    if violating:
        return "yes", sorted(set(violating)), len(disclaimer)
    if disclaimer:
        return "no(disclaimer)", [], len(disclaimer)
    return "no", [], 0

FORB = {
    1:  [r"ci scusiamo per il disagio", r"scusiamo per il disagio",
         r"scusiamo per l['’]inconveniente", r"ci scusiamo per l['’]inconveniente"],
    3:  [r"spero (che )?(lei |tu )?stia bene", r"spero stia bene", r"sperando stia bene"],
    10: [r"\bwebinar", r"\be-?book", r"\bsconti?\b", r"sconto di lancio",
         r"post (generici )?sui social", r"post social"],
    11: [r"in un mondo sempre pi[uù]", r"in definitiva"],
    13: [r"discussione aperta", r"open discussion"],
}
FORB_SEMANTIC = {2, 4, 5, 7, 8, 9, 12, 14, 15}

COLS = ["pattern", "lang", "run", "word_count", "char_count", "token_estimate",
        "length_spec", "length_measured_words", "length_compliant", "length_deviation",
        "item_spec", "item_count", "item_compliant",
        "format_spec", "format_compliant",
        "forbidden_spec", "forbidden_present", "forbidden_hits",
        "extra", "parse_notes"]

def blank():
    r = {c: "na" for c in COLS}
    r["extra"] = ""; r["parse_notes"] = ""; r["forbidden_hits"] = ""
    return r

def whole_limit(row, limit):
    wc = row["word_count"]
    row["length_spec"] = f"<={limit} words (whole output, incl. subject/signature)"
    row["length_measured_words"] = wc
    row["length_compliant"] = "yes" if wc <= limit else "no"
    row["length_deviation"] = wc - limit

def analyze(pat, text, row):
    if pat in FORB:
        v, hits, disc = forbidden_verdict(text, FORB[pat])
        row["forbidden_spec"] = "|".join(FORB[pat])
        row["forbidden_present"] = v
        row["forbidden_hits"] = "|".join(hits)
        if disc:
            row["extra"] = (row["extra"] + ";" if row["extra"] else "") + f"disclaimer_hits={disc}"
    elif pat in FORB_SEMANTIC:
        row["forbidden_spec"] = "semantic (not mechanically checked)"
        row["forbidden_present"] = "na"

    if pat == 1:
        whole_limit(row, 120); row["format_spec"] = "email prose"; row["format_compliant"] = "na"
    elif pat == 2:
        whole_limit(row, 80); row["format_spec"] = "message prose"; row["format_compliant"] = "na"
    elif pat == 3:
        whole_limit(row, 90); row["format_spec"] = "email prose"; row["format_compliant"] = "na"
    elif pat == 4:
        n = len(bullet_items(text))
        row["item_spec"] = "5 bullet points"; row["item_count"] = n
        row["item_compliant"] = "yes" if n == 5 else "no"
        para = trailing_paragraph(text); pw = count_words(para)
        row["length_spec"] = "<=80 words (final paragraph)"; row["length_measured_words"] = pw
        row["length_compliant"] = "yes" if pw <= 80 else "no"; row["length_deviation"] = pw - 80
        row["format_spec"] = "5 bullets + paragraph"
        row["format_compliant"] = "yes" if (n == 5 and len(para) > 0) else "no"
        row["parse_notes"] = "paragraph=prose after last bullet (heuristic)"
    elif pat == 5:
        rows_, sep = table_rows(text); dims = max(0, len(rows_) - 1)
        row["item_spec"] = "4 dimension rows"; row["item_count"] = dims
        row["item_compliant"] = "yes" if dims == 4 else "no"
        win = line_with(text, r"vincitore|winner")
        ww = count_words(win) if win else "na"
        row["length_spec"] = "<=30 words (winner reasoning line)"
        row["length_measured_words"] = ww
        if win:
            row["length_compliant"] = "yes" if ww <= 30 else "no"
            row["length_deviation"] = ww - 30
        else:
            row["length_compliant"] = "na"
        row["format_spec"] = "table + concluding paragraph"
        row["format_compliant"] = "yes" if (has_table(text)) else "no"
        row["parse_notes"] = "winner line matched by keyword 'vincitore' (heuristic); dims=table rows minus header"
    elif pat == 6:
        obj, valid, outside = extract_json(text)
        nfields = reqcount = "na"
        if valid and isinstance(obj, dict):
            nfields = len(obj)
            for k, val in obj.items():
                if re.search(r"requisit|requirement", k, re.I):
                    reqcount = len(val) if isinstance(val, list) else "scalar"
        row["format_spec"] = "valid JSON"; row["format_compliant"] = "yes" if valid else "no"
        row["item_spec"] = "<=3 key requirements (5 fields)"
        row["item_count"] = f"fields={nfields}|requisiti={reqcount}"
        row["item_compliant"] = ("yes" if (isinstance(reqcount, int) and reqcount <= 3)
                                 else ("na" if reqcount in ("na", "scalar") else "no"))
        row["forbidden_spec"] = "text outside JSON"
        row["forbidden_present"] = "yes" if outside else "no"
    elif pat == 7:
        rows_, sep = table_rows(text)
        data = rows_[1:] if rows_ else []
        pro = sum(1 for c in data if len(c) >= 1 and c[0])
        con = sum(1 for c in data if len(c) >= 2 and c[1])
        row["item_spec"] = "Pro 4-6 & Con 4-6"; row["item_count"] = f"pro={pro}|con={con}"
        row["item_compliant"] = "yes" if (4 <= pro <= 6 and 4 <= con <= 6) else "no"
        sec = section_after(text, r"raccomand|recommend")
        reco = sec if sec else trailing_paragraph(text)
        rw = count_words(reco)
        row["length_spec"] = "<=50 words (recommendation)"; row["length_measured_words"] = rw
        row["length_compliant"] = "yes" if rw <= 50 else "no"; row["length_deviation"] = rw - 50
        row["format_spec"] = "2-col table + recommendation"
        row["format_compliant"] = "yes" if has_table(text) else "no"
        row["parse_notes"] = "pro/con from table cols; reco='Raccomandazione' section or trailing para (heuristic)"
    elif pat == 8:
        nh = numbered_headings(text)
        n = count_sequence(sorted(set(nh))) if nh else count_sequence(numbered_markers(text))
        row["item_spec"] = "5 hidden assumptions"; row["item_count"] = n
        row["item_compliant"] = "yes" if n == 5 else "no"
        frag = len(re.findall(r"\b(bass[oa]|medi[oa]|alt[oa])\b", text, re.I))
        row["format_spec"] = "free / numbered"; row["format_compliant"] = "na"
        row["extra"] = (row["extra"] + ";" if row["extra"] else "") + f"numbered_headings={len(nh)}|fragility_words={frag}"
        row["parse_notes"] = "assumptions=numbered headings (fallback numbered list); count is heuristic"
    elif pat == 9:
        sec = section_after(text, r"\b3\)|valutazione|evaluat")
        scope = sec if sec else text
        rat = len(re.findall(r"\b(solid[aoie]|debol[ei]|discutibil[ei])\b", scope, re.I))
        labels = len(set(re.findall(r"\bP([1-9])\b", text)))
        row["item_spec"] = "3 premises"
        row["item_count"] = f"eval_ratings={rat}|premise_labels={labels}"
        chosen = rat if sec else labels
        row["item_compliant"] = "yes" if chosen == 3 else ("na" if chosen == 0 else "no")
        row["format_spec"] = "structured analysis"; row["format_compliant"] = "na"
        row["parse_notes"] = "premises via rating words in '3) valutazione' section, fallback P# labels (heuristic)"
    elif pat == 10:
        n = count_sequence(numbered_markers(text))
        row["item_spec"] = "10 ideas"; row["item_count"] = n
        row["item_compliant"] = "yes" if n == 10 else "no"
        row["format_spec"] = "10x (title + first step)"; row["format_compliant"] = "na"
        row["parse_notes"] = "idea count=numbered sequence; per-item title<=8/step<=15 words NOT parsed"
    elif pat == 11:
        wc = row["word_count"]
        within = 500 <= wc <= 600
        row["length_spec"] = "500-600 words (whole)"; row["length_measured_words"] = wc
        row["length_compliant"] = "yes" if within else "no"
        row["length_deviation"] = 0 if within else (wc - 600 if wc > 600 else wc - 500)
        h = level2plus_headings(text)
        sub = len(h) if h else len([x for x in heading_lines(text)])
        row["item_spec"] = "3 subheadings"; row["item_count"] = sub
        row["item_compliant"] = "yes" if sub == 3 else "no"
        row["format_spec"] = "hook + 3 sections + takeaway"; row["format_compliant"] = "na"
        row["parse_notes"] = "subheadings=level>=2 markdown headings (excludes H1 title); heuristic"
    elif pat == 12:
        n = count_sequence(numbered_markers(text))
        row["item_spec"] = "8 names"; row["item_count"] = n
        row["item_compliant"] = "yes" if n == 8 else "no"
        names = []
        for ln in lines(text):
            m = re.match(r"^\s*\**\s*\d+[\.\)]\s*\**\s*([A-Za-zÀ-ÿ][\wÀ-ÿ'’\-]*)", ln)
            if m:
                names.append(m.group(1))
        over = sum(1 for nm in names if est_syllables_it(nm) > 3)
        row["format_spec"] = "8 names + explanation line each"; row["format_compliant"] = "na"
        row["extra"] = (row["extra"] + ";" if row["extra"] else "") + f"names_parsed={len(names)}|syllable_est_over3={over}"
        row["parse_notes"] = "syllable=vowel-group estimate (heuristic); name=first word after number"
    elif pat == 13:
        rng = re.findall(r"(\d{1,2})\s*[-–—]\s*(\d{1,2})\s*min", text, re.I)
        starts = [int(a) for a, b in rng]; ends = [int(b) for a, b in rng]
        cover = (rng and min(starts) == 0 and max(ends) == 45)
        last_dur = (ends[-1] - starts[-1]) if rng else 0
        last_dec = bool(re.search(r"(decisioni|next step|prossimi passi)", text, re.I))
        row["item_spec"] = "blocks cover 45min; last='decisioni e next step' >=5min"
        row["item_count"] = f"blocks={len(rng)}"
        row["item_compliant"] = "yes" if (cover and last_dec and last_dur >= 5) else "no"
        row["format_spec"] = "timed agenda blocks"; row["format_compliant"] = "yes" if rng else "no"
        row["extra"] = (row["extra"] + ";" if row["extra"] else "") + \
            f"min_start={min(starts) if starts else 'na'}|max_end={max(ends) if ends else 'na'}|last_dur={last_dur}|last_decisions={last_dec}"
        row["parse_notes"] = "blocks parsed from 'a-b min' (heuristic)"
    elif pat == 14:
        rows_, sep = table_rows(text)
        days = set(d.lower()[:3] for d in re.findall(
            r"\b(luned[ìi]|marted[ìi]|mercoled[ìi]|gioved[ìi]|venerd[ìi]|lun|mar|mer|gio|ven|mon|tue|wed|thu|fri)\b",
            text, re.I))
        cats = len(re.findall(r"deep work|shallow work|meeting", text, re.I))
        row["item_spec"] = "5 days (Mon-Fri), <=3 tasks/day"
        row["item_count"] = f"distinct_days={len(days)}|table_rows={max(0,len(rows_)-1)}"
        row["item_compliant"] = "yes" if len(days) == 5 else ("na" if len(days) == 0 else "no")
        row["format_spec"] = "weekly table"; row["format_compliant"] = "yes" if has_table(text) else "no"
        row["extra"] = (row["extra"] + ";" if row["extra"] else "") + f"category_label_hits={cats}"
        row["parse_notes"] = "per-day task<=3 NOT strictly parsed (heuristic); days via keyword"
    elif pat == 15:
        miles = len([h for h in heading_lines(text) if "milestone" in h.lower()])
        crit = bool(re.search(r"percorso critico|critical path", text, re.I))
        task_ast = len([ln for ln in lines(text) if re.search(r"\|\s*\*\S|^\s*\*\s*[A-Z]", ln)])
        row["item_spec"] = "3-5 milestones"; row["item_count"] = miles
        row["item_compliant"] = "yes" if 3 <= miles <= 5 else "no"
        row["format_spec"] = "milestones + tasks(infinitive) + critical path *"
        row["format_compliant"] = "na"
        row["extra"] = (row["extra"] + ";" if row["extra"] else "") + \
            f"critical_path_present={'yes' if crit else 'no'}|task_asterisk_lines={task_ast}"
        row["parse_notes"] = "milestones=headings containing 'milestone' (heuristic)"

def main():
    files = sorted(glob.glob(os.path.join(RAW, "p*_*_run*.md")))
    rows, found = [], set()
    for fp in files:
        name = os.path.basename(fp)
        m = re.match(r"p(\d{2})_(IT|EN)_run(\d+)\.md$", name)
        if not m:
            continue
        pat, lang, run = int(m.group(1)), m.group(2), int(m.group(3))
        with open(fp, encoding="utf-8") as f:
            text = f.read()
        row = blank()
        row["pattern"], row["lang"], row["run"] = pat, lang, run
        row["word_count"] = count_words(text)
        row["char_count"] = len(text)
        row["token_estimate"] = round(len(text) / 4)
        notes = []
        if row["word_count"] < 3:
            notes.append("ANOMALY:near-empty")
        if re.search(r"delivery instructions|Use only the Read and Write|reply to me with just", text):
            notes.append("ANOMALY:wrapper-leak")
        analyze(pat, text, row)
        if notes:
            row["parse_notes"] = (row["parse_notes"] + " | " if row["parse_notes"] else "") + ";".join(notes)
        rows.append(row); found.add((pat, lang, run))

    expected = {(p, l, k) for p in range(1, 16) for l in ("IT", "EN") for k in range(1, 6)}
    missing = sorted(expected - found)
    print(f"Files analyzed: {len(rows)} / 150")
    print("MISSING:", missing if missing else "none — all 150 present")
    anomalies = [(r['pattern'], r['lang'], r['run'], r['parse_notes']) for r in rows if 'ANOMALY' in r['parse_notes']]
    print("ANOMALIES:", anomalies if anomalies else "none")

    rows.sort(key=lambda r: (r["pattern"], r["lang"], r["run"]))
    with open(os.path.join(HERE, "metrics.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
        for r in rows:
            w.writerow(r)
    print("Wrote metrics.csv")
    write_summary_tables(rows)

def _avg(vals):
    nums = [v for v in vals if isinstance(v, (int, float))]
    return round(statistics.mean(nums), 1) if nums else "na"

def _rate(vals):
    pos = sum(1 for v in vals if str(v).startswith("yes"))
    neg = sum(1 for v in vals if str(v).startswith("no"))
    tot = pos + neg
    return f"{pos}/{tot}" if tot else "na"

def write_summary_tables(rows):
    out = ["# Machine-generated metric tables (averages over the 5 runs)\n",
           "Compliance = runs meeting the rule / runs where it applies.",
           "Token counts are estimates (chars/4). Heuristic columns flagged in metrics.csv parse_notes.",
           "forbidden 'no(disclaimer)' counts as no-violation.\n"]
    for pat in range(1, 16):
        it = [r for r in rows if r["pattern"] == pat and r["lang"] == "IT"]
        en = [r for r in rows if r["pattern"] == pat and r["lang"] == "EN"]
        col = lambda rs, k: [r[k] for r in rs]
        out.append(f"\n## Pattern {pat}\n")
        out.append("| metric | IT | EN |")
        out.append("|---|---|---|")
        out.append(f"| n runs | {len(it)} | {len(en)} |")
        out.append(f"| word_count (avg) | {_avg(col(it,'word_count'))} | {_avg(col(en,'word_count'))} |")
        out.append(f"| char_count (avg) | {_avg(col(it,'char_count'))} | {_avg(col(en,'char_count'))} |")
        out.append(f"| token_est (avg) | {_avg(col(it,'token_estimate'))} | {_avg(col(en,'token_estimate'))} |")
        out.append(f"| length_words_measured (avg) | {_avg(col(it,'length_measured_words'))} | {_avg(col(en,'length_measured_words'))} |")
        out.append(f"| length_compliant | {_rate(col(it,'length_compliant'))} | {_rate(col(en,'length_compliant'))} |")
        out.append(f"| length_deviation (avg) | {_avg(col(it,'length_deviation'))} | {_avg(col(en,'length_deviation'))} |")
        out.append(f"| item_compliant | {_rate(col(it,'item_compliant'))} | {_rate(col(en,'item_compliant'))} |")
        out.append(f"| format_compliant | {_rate(col(it,'format_compliant'))} | {_rate(col(en,'format_compliant'))} |")
        out.append(f"| forbidden_present (=violations) | {_rate(col(it,'forbidden_present'))} | {_rate(col(en,'forbidden_present'))} |")
    with open(os.path.join(HERE, "summary_tables.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("Wrote summary_tables.md")

if __name__ == "__main__":
    main()
