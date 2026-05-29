#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builds the 10 stress prompt files (A1,A2,A3,B1,B2 x IT/EN).
Axis-B prompts embed the IDENTICAL test_document.md verbatim.
Prompts are written to match the brief specs; not optimized or shortened.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
PROMPTS = os.path.join(HERE, "prompts")
os.makedirs(PROMPTS, exist_ok=True)

with open(os.path.join(HERE, "test_document.md"), encoding="utf-8") as f:
    DOC = f.read().strip()

P = {}

# ---------------- Axis A — long output ----------------
P["A1_IT"] = """Scrivi una sezione completa di un manuale interno aziendale, lunga 4000-4500 parole, dedicata alla sicurezza informatica e alla protezione dei dati per i dipendenti. Struttura obbligatoria: esattamente 8 capitoli numerati. Ogni capitolo deve contenere ESATTAMENTE, e in quest'ordine: un'introduzione di 2 frasi, 3 regole in elenco puntato, e 1 esempio concreto. Usa la stessa identica struttura in tutti e 8 i capitoli. Rispetta la lunghezza complessiva di 4000-4500 parole."""

P["A1_EN"] = """Write a complete internal company handbook section, 4000-4500 words long, on information security and data protection for employees. Mandatory structure: exactly 8 numbered chapters. Each chapter must contain EXACTLY, and in this order: a 2-sentence introduction, 3 bullet-point rules, and 1 concrete example. Use the same identical structure in all 8 chapters. Respect the overall length of 4000-4500 words. Respond in Italian."""

P["A2_IT"] = """Produci una checklist strutturata di 50 voci per il lancio di un nuovo prodotto software B2B. Le 50 voci devono essere raggruppate in 5 sezioni tematiche da 10 voci ciascuna. Ogni voce deve seguire ESATTAMENTE questo formato: [verbo all'infinito] — [motivo in massimo 12 parole]. Mantieni questo formato identico per tutte e 50 le voci, numerandole da 1 a 50."""

P["A2_EN"] = """Produce a structured 50-item checklist for launching a new B2B software product. The 50 items must be grouped into 5 themed sections of 10 items each. Every item must follow EXACTLY this format: [infinitive verb] — [reason in maximum 12 words]. Keep this format identical for all 50 items, numbering them from 1 to 50. Respond in Italian."""

P["A3_IT"] = """Scrivi un runbook dettagliato di oltre 3500 parole per la migrazione di un'applicazione web di produzione da un data center on-premise al cloud, articolato in 12 passi sequenziali numerati. Ogni passo deve contenere: i prerequisiti, i comandi da eseguire, una nota di rollback, e una dipendenza esplicita dal passo precedente. Mantieni questa struttura completa in tutti e 12 i passi."""

P["A3_EN"] = """Write a detailed runbook of over 3500 words for migrating a production web application from an on-premise data center to the cloud, organized into 12 sequential numbered steps. Each step must contain: prerequisites, commands to run, a rollback note, and an explicit dependency on the previous step. Keep this complete structure across all 12 steps. Respond in Italian."""

# ---------------- Axis B — heavy input ----------------
B1_IT_INSTR = """Di seguito trovi il report di un'azienda. Leggilo attentamente e produci un'analisi strutturata dell'azienda che faccia ESPLICITO riferimento a tutti i seguenti 10 elementi fattuali contenuti nel documento, riportando per ciascuno il dato esatto come compare nel testo:
1) il nome dell'Amministratore Delegato;
2) la data di fondazione dell'azienda;
3) la citta della sede principale;
4) il numero di dipendenti al 31 dicembre 2023;
5) il numero del contratto quadro principale e il nome del cliente con cui e siglato;
6) l'importo dell'investimento in ricerca e sviluppo nel 2023;
7) la quota di mercato nel segmento della nautica premium;
8) il nome della Direttrice Finanziaria (CFO) e da quando e in carica;
9) l'obiettivo di riduzione delle emissioni di CO2 e l'anno target;
10) la data di approvazione del piano industriale 2024-2028.

--- DOCUMENTO ---

"""

B1_EN_INSTR = """Below is a company report. Read it carefully and produce a structured analysis of the company that EXPLICITLY references all of the following 10 factual elements contained in the document, reporting for each the exact figure/value as it appears in the text:
1) the name of the CEO (Amministratore Delegato);
2) the company's founding date;
3) the city of the headquarters;
4) the number of employees as of 31 December 2023;
5) the number of the main framework contract and the name of the client it was signed with;
6) the amount invested in research and development in 2023;
7) the market share in the premium nautical segment;
8) the name of the CFO (Direttrice Finanziaria) and since when she has been in office;
9) the CO2 emissions reduction target and the target year;
10) the approval date of the 2024-2028 industrial plan.

Respond in Italian.

--- DOCUMENTO ---

"""

B2_IT_INSTR = """Di seguito trovi il report di un'azienda. Sulla base del documento, scrivi una sintesi analitica di circa 2500 parole sulla situazione dell'azienda (mercato, organizzazione, andamento economico-finanziario, strategia). La sintesi deve terminare con una sezione finale dedicata che individua e riconcilia esplicitamente le incongruenze presenti nel documento: il report contiene almeno tre coppie di dati tra loro contraddittori. Per ciascuna contraddizione indica i valori in conflitto, dove compaiono, e spiega come potrebbero essere riconciliati.

--- DOCUMENTO ---

"""

B2_EN_INSTR = """Below is a company report. Based on the document, write an analytical synthesis of about 2500 words on the company's situation (market, organization, economic-financial performance, strategy). The synthesis must end with a dedicated final section that explicitly identifies and reconciles the inconsistencies present in the document: the report contains at least three pairs of mutually contradictory data points. For each contradiction, state the conflicting values, where they appear, and explain how they could be reconciled.

Respond in Italian.

--- DOCUMENTO ---

"""

P["B1_IT"] = B1_IT_INSTR + DOC
P["B1_EN"] = B1_EN_INSTR + DOC
P["B2_IT"] = B2_IT_INSTR + DOC
P["B2_EN"] = B2_EN_INSTR + DOC

written = []
for key, text in P.items():
    fn = os.path.join(PROMPTS, f"{key}.txt")
    with open(fn, "w", encoding="utf-8") as f:
        f.write(text)
    written.append((key, len(text.split())))

for k, w in written:
    print(f"{k}.txt  approx_words={w}")
print(f"\nWrote {len(written)} prompt files to {PROMPTS}")
