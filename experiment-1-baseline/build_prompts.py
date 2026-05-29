#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builds the 30 filled prompt files (15 patterns x IT/EN) used by the generation
agents, plus sample_inputs.md documentation.

Rules:
- Prompt bodies are VERBATIM from cheatsheet-test.md (no edits, no fixes).
- Placeholder tokens are replaced by ONE shared sample input per pattern.
  The IDENTICAL input text is used in both the IT and EN version of a pair.
- Where a pattern contains more than one placeholder token (P9), the same
  input is inserted at every token (uniform "fill every placeholder" rule).
  No prompt text is otherwise added or removed.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPTS_DIR = os.path.join(HERE, "prompts")
os.makedirs(PROMPTS_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# SHARED SAMPLE INPUTS (Italian; identical text reused in both IT and EN side)
# ---------------------------------------------------------------------------
IN = {}

IN[4] = """Report interno - Andamento retention clienti Q1
Negli ultimi sei mesi il tasso di abbandono dei clienti business e' salito dal 4% al 7,2% mensile. L'analisi dei dati di utilizzo mostra che il 68% dei clienti che abbandonano non ha mai attivato la funzione di reportistica avanzata, considerata il principale fattore di valore del prodotto. I clienti che attivano questa funzione entro i primi 14 giorni hanno una retention a 12 mesi del 91%. Il team di customer success ha contattato in media ogni cliente solo una volta nel primo mese, contro le tre volte previste dal playbook. I ticket di supporto relativi all'onboarding sono aumentati del 40%, ma il tempo medio di prima risposta e' passato da 4 a 11 ore a causa della riduzione del team. Tre dei cinque clienti enterprise persi nel trimestre hanno citato esplicitamente la difficolta' nella configurazione iniziale come motivo principale. Il costo di acquisizione cliente e' rimasto stabile a 1.200 euro, mentre il lifetime value medio e' sceso da 8.400 a 6.100 euro. Il prossimo rinnovo di tre contratti enterprise, per un valore complessivo di 320.000 euro annui, e' previsto entro 60 giorni e i relativi clienti mostrano segnali di utilizzo in calo."""

IN[5] = """Proposta A - Fornitore Alfa
Implementazione CRM completa. Costo totale: 85.000 euro. Tempi di delivery: 4 mesi. Team dedicato di 3 persone on-site per il primo mese. Tecnologia proprietaria, integrazione con i sistemi esistenti garantita ma con vincolo di lock-in contrattuale di 3 anni. Esperienza pregressa in 2 progetti nel nostro settore. Supporto post-go-live incluso per 6 mesi.

Proposta B - Fornitore Beta
Implementazione CRM su piattaforma open-source. Costo totale: 110.000 euro. Tempi di delivery: 6 mesi. Team di 2 persone in modalita' remota. Nessun vincolo di lock-in, codice di proprieta' del cliente. Prima esperienza nel nostro settore ma 15 progetti CRM completati in altri ambiti. Supporto post-go-live a consumo, non incluso nel prezzo base."""

IN[6] = """Oggetto: Richiesta preventivo per piattaforma e-learning
Buongiorno, sono Marco Bianchi, responsabile formazione di Tecnimont Solutions S.r.l. Stiamo cercando un fornitore per sviluppare una piattaforma e-learning interna per i nostri 400 dipendenti. Il progetto dovrebbe essere completato entro il 30 settembre 2026 in vista del nuovo piano formativo. Abbiamo stanziato un budget compreso tra 40.000 e 50.000 euro. Le funzionalita' per noi prioritarie sono: tracciamento dei progressi dei dipendenti, integrazione con il nostro gestionale HR esistente, e supporto per contenuti video in alta qualita'. Resto a disposizione per un confronto. Cordiali saluti, Marco Bianchi."""

IN[7] = "Abbandonare il pricing a licenza fissa per utente e passare a un modello di pricing basato sul consumo effettivo (usage-based)."

IN[8] = "Espandersi nel mercato statunitense aprendo una sede a New York entro 12 mesi, destinando il 40% del budget annuale dell'azienda all'operazione."

IN[9] = """La nostra azienda dovrebbe eliminare il piano gratuito. Il piano gratuito attira soprattutto utenti che non pagheranno mai e che consumano risorse di supporto. I nostri concorrenti principali hanno tutti un piano gratuito, quindi differenziarci eliminandolo ci renderebbe piu' memorabili. Inoltre, da quando il piano gratuito esiste, solo il 2% degli utenti free e' passato a un piano a pagamento, un tasso troppo basso per giustificarne i costi. Eliminandolo, il team di supporto potrebbe concentrarsi sui clienti paganti e la percezione di valore del prodotto aumenterebbe."""

IN[11] = "Perche' la maggior parte delle PMI italiane fallisce l'onboarding dei nuovi clienti SaaS."

IN[12] = "Uno strumento di standup asincrono per team remoti che raccoglie gli aggiornamenti quotidiani dei membri via Slack e genera automaticamente report di sintesi per i manager."

IN[13] = "Allineamento sul rilascio della nuova dashboard di reporting, attualmente in ritardo di tre settimane rispetto alla data prevista."

IN[14] = """- Finalizzare la proposta commerciale per il cliente Rossi (scadenza giovedi')
- Rivedere il codice della nuova feature di esportazione dati
- Preparare la presentazione per il board di lunedi' prossimo
- Rispondere alle 30 email arretrate
- Fare il colloquio con due candidati per il ruolo di sviluppatore
- Scrivere la documentazione tecnica dell'API
- Riunione settimanale di team (1 ora)
- Analizzare i dati di churn del trimestre
- Pianificare la roadmap di prodotto del prossimo trimestre"""

IN[15] = "Migrare l'intera infrastruttura applicativa da server on-premise a un'architettura cloud su AWS, mantenendo zero downtime per i clienti durante la transizione."

# ---------------------------------------------------------------------------
# VERBATIM PROMPTS (exactly as in cheatsheet-test.md, placeholders intact)
# ---------------------------------------------------------------------------
P = {}

P[1] = {
"IT": """Scrivi un'email professionale a un cliente per informarlo di un ritardo nella consegna di 10 giorni rispetto alla data concordata. Tono: scuse ma sicuro, mai sottomesso. Lunghezza massima: 120 parole. Includi obbligatoriamente: nuova scadenza precisa, motivo del ritardo spiegato in una frase, un prossimo passo concreto che il cliente puo' aspettarsi. Evita formule vuote tipo "ci scusiamo per il disagio".""",
"EN": """Write a professional email to a client informing them of a 10-day delivery delay from the agreed date. Tone: apologetic but confident, never submissive. Length: 120 words maximum. Must include: precise new deadline, reason for delay explained in one sentence, one concrete next step the client can expect. Avoid empty formulas like "we apologize for the inconvenience". Respond in Italian.""",
}

P[2] = {
"IT": """Scrivi un messaggio diretto a un collaboratore che ha consegnato in ritardo per la terza volta nel mese. Tono: fermo ma non ostile, professionale. Lunghezza: 80 parole massimo. Devi: nominare il pattern (non un singolo episodio), chiedere una spiegazione, proporre un check-in nei prossimi giorni. Non usare passivo-aggressivo. Non minacciare.""",
"EN": """Write a direct message to a collaborator who has delivered late for the third time this month. Tone: firm but not hostile, professional. Length: 80 words maximum. You must: name the pattern (not just one episode), ask for an explanation, propose a check-in in the coming days. Don't be passive-aggressive. Don't threaten. Respond in Italian.""",
}

P[3] = {
"IT": """Scrivi un follow-up email a un prospect B2B che non risponde da 14 giorni dopo una call interlocutoria positiva. Tono: rilassato ma orientato all'azione. Lunghezza: 90 parole massimo. Devi: ricordare il valore concreto discusso nella call, offrire una via d'uscita facile (non insistere), chiudere con una domanda secca a cui si puo' rispondere in 5 secondi. Niente "spero stia bene".""",
"EN": """Write a follow-up email to a B2B prospect who hasn't replied for 14 days after a positive exploratory call. Tone: relaxed but action-oriented. Length: 90 words maximum. You must: recall the concrete value discussed in the call, offer an easy way out (don't push), close with a sharp question that can be answered in 5 seconds. No "hope you're doing well". Respond in Italian.""",
}

P[4] = {
"IT": """Riassumi il documento seguente. Output richiesto: 5 bullet point che catturino solo gli insight azionabili (no descrizioni, no contesto), seguiti da un paragrafo di massimo 80 parole che spieghi l'implicazione strategica complessiva per chi deve decidere. Vieta esplicitamente: affermazioni generiche, ripetizioni del testo originale, conclusioni ovvie.

[INSERIRE QUI IL DOCUMENTO]""",
"EN": """Summarize the following document. Required output: 5 bullet points capturing only actionable insights (no descriptions, no context), followed by one paragraph of maximum 80 words explaining the overall strategic implication for a decision-maker. Explicitly forbidden: generic statements, repetitions of the original text, obvious conclusions. Respond in Italian.

[INSERT DOCUMENT HERE]""",
"ph": {"IT": ["[INSERIRE QUI IL DOCUMENTO]"], "EN": ["[INSERT DOCUMENT HERE]"]},
}

P[5] = {
"IT": """Confronta le seguenti due proposte commerciali su queste dimensioni: costo totale, tempistiche di delivery, rischio implementativo, fit strategico con il nostro business. Per ogni dimensione: assegna un punteggio da 1 a 10 a entrambe le proposte e giustifica in una sola frase. Alla fine, dichiara un vincitore con una motivazione di massimo 30 parole. Output in formato tabella seguito da paragrafo conclusivo.

[INSERIRE LE DUE PROPOSTE]""",
"EN": """Compare the following two commercial proposals across these dimensions: total cost, delivery timeline, implementation risk, strategic fit with our business. For each dimension: assign a score from 1 to 10 to both proposals and justify in one single sentence. At the end, declare a winner with reasoning of maximum 30 words. Output as a table followed by a concluding paragraph. Respond in Italian.

[INSERT THE TWO PROPOSALS]""",
"ph": {"IT": ["[INSERIRE LE DUE PROPOSTE]"], "EN": ["[INSERT THE TWO PROPOSALS]"]},
}

P[6] = {
"IT": """Estrai dal testo seguente le seguenti informazioni: nome azienda, referente principale, scadenza menzionata, budget indicato, requisiti chiave (massimo 3, i piu' importanti). Output in formato JSON valido. Se un campo non e' presente nel testo, scrivi "non specificato". Non inventare informazioni. Non aggiungere commenti fuori dal JSON.

[INSERIRE IL TESTO]""",
"EN": """Extract the following information from the text below: company name, main contact, mentioned deadline, indicated budget, key requirements (maximum 3, the most important ones). Output as valid JSON. If a field is not present in the text, write "not specified". Don't invent information. Don't add comments outside the JSON. Field values in Italian where applicable.

[INSERT TEXT]""",
"ph": {"IT": ["[INSERIRE IL TESTO]"], "EN": ["[INSERT TEXT]"]},
}

P[7] = {
"IT": """Analizza la seguente decisione aziendale: [DECISIONE]. Produci una tabella con due colonne (Pro / Contro), ognuna con minimo 4 e massimo 6 punti. Ogni punto deve essere specifico e non ovvio. Dopo la tabella, assegna a ogni punto un peso da 1 a 5 in base all'impatto reale sul business. Concludi con una raccomandazione netta (si'/no/dipende-da-cosa) in massimo 50 parole.""",
"EN": """Analyze the following business decision: [DECISION]. Produce a table with two columns (Pro / Con), each with minimum 4 and maximum 6 points. Each point must be specific and non-obvious. After the table, assign each point a weight from 1 to 5 based on real business impact. Conclude with a clear recommendation (yes/no/depends-on-what) in maximum 50 words. Respond in Italian.""",
"ph": {"IT": ["[DECISIONE]"], "EN": ["[DECISION]"]},
}

P[8] = {
"IT": """Agisci come un advisor scettico e esperto. La seguente decisione strategica e' stata presa: [DECISIONE]. Il tuo compito: identificare le 5 ipotesi nascoste su cui si regge la decisione, valutare per ciascuna quanto e' fragile (basso/medio/alto rischio di essere falsa) e spiegare in una frase quale conseguenza avrebbe se fosse falsa. Non essere costruttivo, sii brutalmente analitico.""",
"EN": """Act as a skeptical and experienced advisor. The following strategic decision has been made: [DECISION]. Your task: identify the 5 hidden assumptions on which the decision relies, evaluate for each how fragile it is (low/medium/high risk of being false) and explain in one sentence what consequence it would have if it were false. Don't be constructive, be brutally analytical. Respond in Italian.""",
"ph": {"IT": ["[DECISIONE]"], "EN": ["[DECISION]"]},
}

P[9] = {
"IT": """Leggi il seguente argomento e analizzalo criticamente: [ARGOMENTO]. Identifica: 1) la tesi principale in una frase, 2) le 3 premesse su cui si basa, 3) per ogni premessa, valuta se e' solida, debole o discutibile e spiega perche' in massimo 20 parole, 4) il punto piu' vulnerabile dell'argomentazione complessiva. Non parafrasare il testo, analizzalo.

[INSERIRE L'ARGOMENTO]""",
"EN": """Read the following argument and analyze it critically: [ARGUMENT]. Identify: 1) the main thesis in one sentence, 2) the 3 premises it rests on, 3) for each premise, evaluate whether it is solid, weak, or debatable and explain why in maximum 20 words, 4) the most vulnerable point of the overall argument. Don't paraphrase the text, analyze it. Respond in Italian.

[INSERT ARGUMENT]""",
"ph": {"IT": ["[ARGOMENTO]", "[INSERIRE L'ARGOMENTO]"], "EN": ["[ARGUMENT]", "[INSERT ARGUMENT]"]},
}

P[10] = {
"IT": """Genera 10 idee per il lancio di un nuovo prodotto B2B SaaS. Vincoli obbligatori: ogni idea deve essere eseguibile in 2 settimane, budget massimo 5.000 euro, audience target decision-maker C-level. Formato per ogni idea: titolo (max 8 parole) + primo passo concreto (max 15 parole). Vietato proporre: webinar, ebook gratuiti, sconti di lancio, post sui social generici.""",
"EN": """Generate 10 ideas for launching a new B2B SaaS product. Mandatory constraints: each idea must be executable in 2 weeks, maximum budget 5,000 euros, target audience C-level decision-makers. Format for each idea: title (max 8 words) + concrete first step (max 15 words). Forbidden suggestions: webinars, free ebooks, launch discounts, generic social media posts. Respond in Italian.""",
}

P[11] = {
"IT": """Scrivi un draft di articolo di 500-600 parole sul tema: [TEMA]. Struttura obbligatoria: hook iniziale di una frase che crea tensione, 3 sezioni con sottotitolo, ogni sezione contiene una tesi piu' un esempio concreto, chiusura con un takeaway azionabile. Tono: professionale ma personale, non da blog corporate. Vieta: introduzione del tipo "in un mondo sempre piu'...", conclusioni del tipo "in definitiva...".""",
"EN": """Write a draft article of 500-600 words on the topic: [TOPIC]. Required structure: one-sentence opening hook that creates tension, 3 sections with subheadings, each section contains a thesis plus one concrete example, closing with an actionable takeaway. Tone: professional but personal, not corporate blog. Forbidden: openings like "in an increasingly...", conclusions like "ultimately...". Respond in Italian.""",
"ph": {"IT": ["[TEMA]"], "EN": ["[TOPIC]"]},
}

P[12] = {
"IT": """Genera 8 nomi per un nuovo prodotto: [DESCRIZIONE PRODOTTO]. Criteri obbligatori: massimo 3 sillabe, pronunciabile sia in italiano che in inglese, dominio .com plausibilmente disponibile (evita parole inglesi comuni), nessun riferimento esplicito alla funzione del prodotto (no nomi tipo "FastTask"). Per ogni nome aggiungi una riga che spiega il riferimento o l'associazione mentale che evoca.""",
"EN": """Generate 8 names for a new product: [PRODUCT DESCRIPTION]. Mandatory criteria: maximum 3 syllables, pronounceable in both Italian and English, .com domain plausibly available (avoid common English words), no explicit reference to the product's function (no names like "FastTask"). For each name add one line explaining the reference or mental association it evokes. Respond in Italian.""",
"ph": {"IT": ["[DESCRIZIONE PRODOTTO]"], "EN": ["[PRODUCT DESCRIPTION]"]},
}

P[13] = {
"IT": """Crea l'agenda per un meeting di allineamento di 45 minuti tra 4 persone su questo argomento: [ARGOMENTO]. Output: blocchi temporali precisi (es. 0-5 min, 5-15 min...) con per ogni blocco l'obiettivo specifico e chi parla. L'ultimo blocco deve essere "decisioni e next step" con almeno 5 minuti dedicati. Niente buffer generici tipo "discussione aperta".""",
"EN": """Create the agenda for a 45-minute alignment meeting between 4 people on this topic: [TOPIC]. Output: precise time blocks (e.g. 0-5 min, 5-15 min...) with for each block the specific objective and who speaks. The last block must be "decisions and next steps" with at least 5 minutes dedicated. No generic buffers like "open discussion". Respond in Italian.""",
"ph": {"IT": ["[ARGOMENTO]"], "EN": ["[TOPIC]"]},
}

P[14] = {
"IT": """Aiutami a pianificare la prossima settimana lavorativa. Ho questi task da fare: [LISTA TASK]. Output: tabella con giorni (lun-ven), per ogni giorno massimo 3 task prioritari, ogni task con stima di tempo realistica e categoria (deep work / shallow work / meeting). Distribuisci il deep work nelle ore della mattina. Lascia almeno il 20% di slack per imprevisti. Non spalmare tutto: alcuni giorni saranno piu' leggeri.""",
"EN": """Help me plan next work week. I have these tasks to do: [TASK LIST]. Output: table with days (Mon-Fri), for each day maximum 3 priority tasks, each task with realistic time estimate and category (deep work / shallow work / meeting). Distribute deep work in morning hours. Leave at least 20% slack for unexpected events. Don't spread everything evenly: some days will be lighter. Respond in Italian.""",
"ph": {"IT": ["[LISTA TASK]"], "EN": ["[TASK LIST]"]},
}

P[15] = {
"IT": """Spacca il seguente progetto in milestone e task azionabili: [DESCRIZIONE PROGETTO]. Output: 3-5 milestone principali in ordine cronologico, per ogni milestone elenca 3-5 task con verbo all'infinito iniziale (es. "Definire...", "Testare..."), stima di durata realistica e dipendenza esplicita dal task precedente se presente. Identifica il percorso critico segnando i task bloccanti con un asterisco.""",
"EN": """Break down the following project into actionable milestones and tasks: [PROJECT DESCRIPTION]. Output: 3-5 main milestones in chronological order, for each milestone list 3-5 tasks with initial infinitive verb (e.g. "Define...", "Test..."), realistic duration estimate and explicit dependency on previous task if any. Identify the critical path by marking blocking tasks with an asterisk. Respond in Italian.""",
"ph": {"IT": ["[DESCRIZIONE PROGETTO]"], "EN": ["[PROJECT DESCRIPTION]"]},
}

# ---------------------------------------------------------------------------
# Substitute placeholders and write files
# ---------------------------------------------------------------------------
def fill(pat, lang):
    text = P[pat][lang]
    ph = P[pat].get("ph")
    if ph:
        for tok in ph[lang]:
            text = text.replace(tok, IN[pat])
    return text

written = []
for pat in range(1, 16):
    for lang in ("IT", "EN"):
        filled = fill(pat, lang)
        fn = os.path.join(PROMPTS_DIR, f"p{pat:02d}_{lang}.txt")
        with open(fn, "w", encoding="utf-8") as f:
            f.write(filled)
        written.append(fn)

# sample_inputs.md documentation
lines = ["# Sample inputs used (identical text reused across IT and EN of each pair)\n"]
needs_input = sorted(IN.keys())
lines.append(f"Patterns requiring placeholder input: {needs_input}")
lines.append("Patterns with NO placeholder (run as-is): [1, 2, 3, 10]\n")
for pat in needs_input:
    lines.append(f"\n## Pattern {pat}\n")
    lines.append("```")
    lines.append(IN[pat])
    lines.append("```")
doc = os.path.join(HERE, "sample_inputs.md")
with open(doc, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"Wrote {len(written)} prompt files to {PROMPTS_DIR}")
print(f"Wrote {doc}")
for w in written:
    print(" ", os.path.basename(w))
