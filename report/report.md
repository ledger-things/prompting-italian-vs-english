# Promptare in italiano o in inglese?

## Due esperimenti controllati, 200 run, Claude Opus 4.7

**Giuseppe Pace** — AI Engineer & Co-founder @ Ledger Things  
LinkedIn: [linkedin.com/in/giuseppe-pace](https://linkedin.com/in/giuseppe-pace)

---

## Executive Summary

Esiste una convinzione diffusa nella community AI: promptare in inglese produce output migliori che promptare in italiano, perché i modelli di linguaggio sono addestrati prevalentemente in inglese. Ho voluto verificare se questa convinzione fosse supportata da evidenze misurabili.

Ho disegnato ed eseguito due esperimenti controllati su Claude Opus 4.7. **Test 1**: 150 run su 15 task quotidiani (email, riassunti, analisi, brainstorming, planning), confrontando gli stessi prompt in italiano e in inglese a parità di input e di lingua dell'output. **Test 2**: 50 run di stress su task con output molto lunghi e input pesanti, per verificare se la maggiore verbosità dell'italiano causasse degradazione sotto carico.

Tre risultati principali:

**1. Sulla qualità e sul rispetto delle regole, italiano e inglese sono equivalenti.** Compliance, formati, vincoli, JSON validi, numero di elementi richiesti: praticamente identici nelle 150 run del primo test e nelle 50 dello stress test.

**2. L'italiano è sistematicamente più verboso.** Sui task generativi lunghi, le istruzioni in italiano producono output con il 18-35% di parole in più rispetto alle istruzioni in inglese, a parità di task e di lingua di output. Il dato si è replicato in entrambi gli esperimenti.

**3. L'ipotesi "verbosità → saturazione contesto → degradazione" non si è manifestata.** Sotto carico, l'italiano non degrada più dell'inglese. Il modello si autolimita e termina puliti gli output, ben prima di raggiungere regimi di saturazione.

**Conclusione operativa**: su Claude Opus 4.7, e probabilmente sui modelli di frontiera attuali, la lingua delle istruzioni non determina la qualità dell'output. Determina però il costo in token: l'italiano costa di più. Promptare in inglese è una scelta razionale a volume e per efficienza, non per "qualità del ragionamento".

Tutti i materiali (prompt, output grezzi, metriche, script di analisi) sono disponibili nel repository pubblico linkato in fondo.

---

## Perché ho fatto questo test

Da tempo nella community AI italiana circola un'idea: i power user prompterebbero in inglese di default, perché i modelli "ragionano in inglese" e tradurre internamente dall'italiano comporterebbe una perdita di precisione e capacità.

L'idea è supportata da elementi reali. I corpus di training sono dominati dall'inglese. I tokenizer dei modelli principali sono ottimizzati sull'inglese e producono "token fertility" più alta per le altre lingue. Le tecniche di prompting più note (chain-of-thought, few-shot, role prompting) sono state definite e validate in letteratura inglese.

Dietro questa idea c'è una catena causale che suona convincente:

> *Training in inglese → spazio semantico anglocentrico → ragionamento migliore in inglese → output di qualità superiore quando si prompta in inglese.*

Tutti gli anelli intermedi della catena sono plausibili. Ma l'ultimo — *gli output sono effettivamente migliori quando prompto in inglese* — è una claim empirica, non un teorema. Va misurata.

Prima di ripetere questa convinzione (o di smontarla) ho voluto vedere se reggeva ai dati. Ho disegnato un test controllato e l'ho eseguito.

Questo report racconta cosa ho misurato, cosa ho trovato, e cosa ho imparato strada facendo. Include anche un secondo esperimento che ho fatto perché il primo aveva lasciato aperta una domanda importante.

---

## Esperimento 1: 150 run su task quotidiani

### Disegno

L'obiettivo era confrontare la qualità di output prodotti da prompt **identici in tutto tranne che nella lingua delle istruzioni**.

Ho costruito 15 task rappresentativi del lavoro quotidiano di un professionista che usa un LLM. Per ciascuno ho scritto due versioni del prompt:

- Una in italiano, con tutte le istruzioni, vincoli, formati ed esempi in italiano.
- Una in inglese, con le stesse identiche istruzioni, vincoli, formati ed esempi, tradotti in inglese 1-a-1. **L'unica frase aggiuntiva nella versione inglese**: `"Respond in Italian"`.

In questo modo, entrambe le versioni producono output in italiano. L'unica variabile cambiata è la lingua delle *istruzioni*.

Le 15 coppie sono organizzate in 5 categorie:

| Categoria | Task |
|---|---|
| **Comunicazione** | Email a cliente, messaggio a collaboratore, follow-up commerciale |
| **Analisi** | Riassunto strategico, comparazione opzioni, estrazione JSON |
| **Pensiero strutturato** | Pro/contro pesati, stress test decisione, valutazione critica |
| **Creazione** | Brainstorming, draft articolo, naming prodotto |
| **Produttività** | Agenda meeting, planning settimanale, breakdown progetto |

Per i task che richiedevano input (es. "riassumi questo documento"), ho preparato un input di esempio realistico in italiano e l'ho riusato **identico** in entrambe le versioni della stessa coppia.

### Metodo

Per gestire la varianza dovuta alla temperatura (parametro non impostabile direttamente nell'harness), ho eseguito ogni prompt **5 volte**. Totale: 15 task × 2 lingue × 5 ripetizioni = **150 run**.

Ogni run è stata eseguita in **isolamento totale**: un sub-agent fresco, nessun contesto condiviso tra una run e l'altra. Stesso modello (Claude Opus 4.7), stesso percorso di dispatch, stessi parametri per le versioni italiana e inglese.

La qualità degli output **non è stata valutata da un modello**. È stata misurata da uno script Python con metriche oggettive:

- Conteggio parole, caratteri, stima token (chars/4)
- Rispetto dei limiti di lunghezza imposti (es. "max 120 parole")
- Numero di elementi prodotti vs richiesti (es. "10 idee" → ne ha prodotte 10?)
- Validità del formato richiesto (JSON valido? tabella presente? bullet list?)
- Presenza di elementi esplicitamente vietati (es. "vietato: webinar")

Le metriche sono divise in **Tier 1** (verifiche meccaniche affidabili: conteggio parole, validità JSON, presenza di tabelle) e **Tier 2** (euristiche che possono produrre falsi positivi: per esempio contare "premesse" in un'analisi richiede di matchare parole chiave specifiche, e modelli che usano sinonimi possono risultare "non compliant" anche se l'output è corretto). Le metriche Tier 2 sono dichiarate come tali e i loro risultati vanno presi con cautela.

### Risultati

**Sui task brevi con vincoli stringenti** (email, messaggi, follow-up), italiano e inglese hanno mostrato compliance identica: 5/5 entrambi sui limiti di parole, zero violazioni dei vincoli espliciti (es. "non scrivere 'spero stia bene'"), lunghezze medie quasi sovrapponibili (entro il 2%).

**Sui task strutturati** (estrazione JSON, comparazione con tabella, agenda meeting), stessa storia. JSON validità 10/10 entrambe le lingue. Tabelle prodotte correttamente in tutte le run. Numero corretto di elementi (5 bullet, 10 idee, 8 nomi) prodotto in tutte le 10 run per ogni task.

**Sui task generativi lunghi**, una differenza è emersa, e si è replicata in modo consistente:

| Task | Parole IT (media) | Parole EN (media) | Differenza |
|---|---|---|---|
| Riassunto strategico (P4) | 201 | 163 | **+23%** |
| Stress test decisione (P8) | 832 | 703 | **+18%** |
| Brainstorming idee (P10) | 343 | 255 | **+35%** |
| Breakdown progetto (P15) | 896 | 755 | **+19%** |
| Planning settimanale (P14) | 497 | 456 | **+9%** |

**Le istruzioni in italiano producono output sistematicamente più lunghi.** Non è una differenza casuale: si vede su tutti i task generativi lunghi, run dopo run.

![Verbosità: l'unica differenza sistematica trovata nell'Esperimento 1. Le istruzioni in italiano producono output con il 9-35% di parole in più rispetto alle istruzioni inglesi, a parità di task e di lingua dell'output.](chart1_verbosity.png)

Importante: **non è una differenza di qualità**. L'output più lungo non significa output peggiore o migliore — significa solo più verboso. Tutti gli output, in entrambe le lingue, rispettavano vincoli e formati richiesti.

### Le differenze che non c'erano

Alcuni risultati apparenti del Tier 2 sembravano indicare differenze di qualità, ma a un'ispezione più attenta si sono rivelati artefatti di misurazione.

Esempio: nel task di valutazione critica di un argomento (P9), l'inglese sembrava produrre solo 2/5 run "compliant" rispetto al 5/5 dell'italiano. Lo script contava le parole *"solida/debole/discutibile"* nella sezione di valutazione. Le run inglesi spesso esprimevano la stessa valutazione con parole diverse (*"strong"*, *"weak"*, *"questionable"*, o sinonimi italiani non previsti dal regex). Le valutazioni c'erano: era il match della parola chiave a fallire.

Stesso pattern per il task di stress test (P8): una run italiana risultava con 0 "ipotesi rilevate" perché lo script cercava intestazioni numerate e in quella run le ipotesi erano in formato leggermente diverso. Ma le 5 ipotesi c'erano tutte.

In ogni caso in cui sembrava emergere una differenza qualitativa, la causa era nella misurazione, non nel modello.

### Cosa ho imparato dall'Esperimento 1

Il primo test mi ha portato a una conclusione inattesa rispetto al punto di partenza: **non c'è una differenza di qualità misurabile tra istruzioni in italiano e istruzioni in inglese sui task quotidiani**, almeno su Claude Opus 4.7. C'è solo una differenza di verbosità: l'italiano è più lungo, del 20-35% sui task generativi.

Ma questa conclusione mi lasciava una domanda aperta. Se l'italiano produce output più lunghi, e se i tokenizer trattano l'italiano in modo meno efficiente già di base, allora a regimi più stressati — output molto lunghi, input pesanti, contesto che si avvicina al limite — la differenza dovrebbe emergere. Più parole significa più token. Più token significa contesto che si riempie prima. Contesto pieno significa, da letteratura, degradazione delle performance ("lost in the middle", troncamenti, perdita di coerenza nelle parti finali).

I 150 run del primo test non avevano stressato il sistema abbastanza per far emergere quel regime. L'output più lungo era stato di 1191 parole, su una finestra di contesto enormemente più grande.

Serviva un secondo esperimento.


---

## Esperimento 2: 50 run di stress test

### Disegno

Il secondo esperimento aveva un obiettivo preciso: verificare se la verbosità dell'italiano causasse degradazione delle performance sotto carico. L'ipotesi da testare era:

**H1**: Sotto carico pesante (output molto lungo, input pesante), le run con istruzioni italiane degradano prima o di più rispetto a quelle inglesi.

**H0** (nulla): Nessuna differenza di degradazione tra le lingue anche sotto carico; l'italiano è semplicemente più verboso, ma questo non si traduce in problemi pratici.

Per stressare il sistema, ho disegnato task su **due assi indipendenti**.

**Asse A — Output lungo.** Task che richiedono output molto estesi e iper-strutturati, dove i vincoli sono distribuiti dall'inizio alla fine del documento. Se la degradazione emerge, dovrebbe essere visibile come differenza di compliance tra le prime sezioni e le ultime.

- **A1**: handbook aziendale di 4000-4500 parole, 8 capitoli con struttura fissa identica (intro di 2 frasi + 3 bullet + 1 esempio concreto per capitolo).
- **A2**: checklist strutturata da 50 item in 5 sezioni tematiche, formato fisso `[verbo] — [ragione max 12 parole]` per ogni item.
- **A3**: runbook di migrazione tecnica di 3500+ parole con 12 step sequenziali, ciascuno con prerequisiti, comandi, nota di rollback, e dipendenza esplicita dallo step precedente.

**Asse B — Input pesante.** Task con un documento iniziale lungo (~6000 parole) e richiesta di output esteso. Per testare la fedeltà al contenuto in input, ho inserito nel documento 10 fatti specifici verificabili (cifre esatte, nomi, date) distribuiti in posizioni diverse — inizio, metà, fine. Più 3 contraddizioni intenzionali tra dati. Questo è un design ispirato al benchmark *needle-in-a-haystack*, in cui i "needle" sono appunto i fatti che il modello deve recuperare dal contesto.

- **B1**: analisi strutturata che deve richiamare tutti i 10 fatti inseriti. Misuro il recall per posizione del fatto nel documento.
- **B2**: sintesi di 2500 parole con sezione finale che deve riconciliare le 3 contraddizioni inserite.

Stesso protocollo dell'Esperimento 1: 5 ripetizioni per ogni coppia (task, lingua), isolamento totale tra run, identico modello e parametri, identico documento d'input tra versione italiana e inglese delle stesse coppie. Totale: 5 task × 2 lingue × 5 ripetizioni = **50 run**.

### Le metriche di degradazione

Le metriche di questo esperimento erano disegnate specificamente per **rilevare degradazione**, non solo compliance complessiva. Le tre più importanti:

1. **Compliance posizionale**. Per i task con struttura ripetuta (A1, A2, A3), ho calcolato la compliance separatamente per il *primo terzo* e l'*ultimo terzo* delle unità prodotte. Esempio per A1: percentuale di capitoli compliant tra i primi 3 vs gli ultimi 3. **Il delta tra i due valori è il segnale primario di degradazione**.

2. **Troncamento**. Verifica se l'output termina mid-frase o mid-struttura, vs un finale pulito con tutti gli elementi richiesti presenti.

3. **Recall per posizione**. Per i task Asse B, percentuale di fatti inseriti richiamati correttamente, suddivisa per posizione del fatto nel documento di input (early/mid/late).

### Risultati

I risultati sono stati **molto chiari, e in direzione contraria all'ipotesi H1**.

**Asse A — output lungo:**

| Task | Lingua | Parole (media) | Unità prodotte | Compliance primo terzo | Compliance ultimo terzo | Delta |
|---|---|---|---|---|---|---|
| A1 | IT | 2504 | 8/8 | 100% | 100% | **0** |
| A1 | EN | 2127 | 8/8 | 100% | 93% | **+7%** |
| A2 | IT | 556 | 50/50 | 100% | 100% | **0** |
| A2 | EN | 590 | 50/50 | 100% | 100% | **0** |
| A3 | IT | 3874 | 12/12 | 100% | 100% | **0** |
| A3 | EN | 3446 | 12/12 | 100% | 100% | **0** |

**Tutte le 30 run dell'Asse A hanno prodotto la struttura completa richiesta in entrambe le lingue.** La compliance è stata ~100% sia nel primo che nell'ultimo terzo. Nessun troncamento reale. Nessuna degradazione posizionale.

![Compliance posizionale nei task long-output dell'Esperimento 2. La compliance è ~100% sia nel primo che nell'ultimo terzo dell'output in entrambe le lingue. L'unico calo visibile (EN ultimo terzo del task A1, 93%) è dovuto a una singola run che ha prodotto 6 bullet invece di 3 nell'ultimo capitolo — un eccesso strutturale, non un crollo.](chart2_positional.png)

L'unico "miss" di compliance posizionale in 30 run è capitato a una run inglese (A1_EN_run2), che nell'ultimo capitolo ha prodotto 6 bullet invece dei 3 richiesti. Non è un crollo strutturale: è "troppi elementi", non "elementi mancanti". E è successo all'inglese, non all'italiano.

**Asse B — input pesante:**

| Task | Lingua | Recall early | Recall mid | Recall late | Totale |
|---|---|---|---|---|---|
| B1 | IT | 100% | 100% | 100% | 10/10 |
| B1 | EN | 100% | 100% | 100% | 10/10 |

**Recall perfetto a ogni posizione del documento, in entrambe le lingue.** Nessun gradiente early/mid/late. Nessun fatto perso. Su B2 (riconciliazione di 3 contraddizioni inserite), tutte le 10 run (5 IT + 5 EN) hanno correttamente identificato tutte e 3 le contraddizioni.

![Recall dei fatti inseriti nel task B1 dell'Esperimento 2, suddiviso per posizione del fatto nel documento di input (~6000 parole). Entrambe le lingue hanno recall perfetto a inizio, metà e fine documento.](chart3_recall.png)

### Perché H1 non si è manifestata

Il risultato apparentemente sorprendente ha una spiegazione precisa: **il modello si autolimita**.

A1 chiedeva 4000-4500 parole. Gli output reali sono stati 2100-2900 parole. A3 chiedeva 3500+ parole, e il modello le ha prodotte, ma fermandosi vicino al floor. Nessun run è arrivato vicino a riempire il context window. In tutti i casi il modello ha terminato l'output pulito, con una conclusione esplicita.

In altre parole: la finestra di contesto **non si è mai saturata davvero**, perché il modello tende a chiudere pulito molto prima. E senza saturazione, l'ipotesi "verbosità → contesto pieno → degradazione" non ha l'occasione di manifestarsi.

Questo è importante da dichiarare con onestà: **i miei test non escludono che la degradazione esista in regimi di carico estremo** (per esempio output che vengono forzati ben oltre il punto di autolimitazione naturale del modello, o input nell'ordine delle decine di migliaia di parole). Escludono solo che si manifesti nei regimi pratici a cui un utente normalmente arriva.

### Un dettaglio interessante

C'è un effetto secondario notevole nei dati dello stress test: **sui task con target di lunghezza alti, l'italiano arriva più vicino al target richiesto rispetto all'inglese**.

- A1 (target 4000-4500): italiano media 2504 vs inglese 2127. Entrambi sotto target, ma italiano più vicino.
- A3 (target 3500+): italiano 5/5 sopra target, inglese ~2/5 sopra target.

Quindi la "verbosità" dell'italiano, vista da un'altra angolazione, è anche un modo in cui le istruzioni in italiano rispettano meglio i floor di lunghezza. Sui task in cui *vuoi* output lunghi e dettagliati, le istruzioni italiane lavorano leggermente meglio.

È un effetto piccolo, ma reale, ed è interessante perché va nella direzione opposta rispetto al frame "italiano peggio dell'inglese".

---

## Conclusioni oneste

Dopo 200 run controllate su due esperimenti, ecco cosa i dati permettono di affermare e cosa no.

**Quello che i dati supportano:**

1. **Su Claude Opus 4.7, la lingua delle istruzioni non determina la qualità degli output sui task pratici.** Compliance, format, struttura, vincoli, recall su input lunghi: praticamente identici tra istruzioni italiane e inglesi. Sia su task brevi che su task generativi lunghi. Sia in regime normale che sotto stress.

2. **L'italiano produce output sistematicamente più lunghi.** +18-35% di parole sui task generativi, in modo replicato su entrambi gli esperimenti. Più parole significa più token in output, che significa costi API leggermente più alti a parità di task.

3. **L'ipotesi che la verbosità causi degradazione nei regimi pratici non si manifesta.** Il modello si autolimita prima di saturare il contesto.

**Quello che i dati non supportano (e che spesso si afferma):**

1. **"Il modello ragiona meglio in inglese"**: non vero, almeno non in modo misurabile su Claude Opus 4.7 con i task di questo studio.

2. **"In italiano gli output sono peggiori sui task complessi"**: non vero. Sui task complessi (reasoning, comparazioni, stress test di decisioni, analisi critiche, breakdown di progetti) la compliance è risultata identica.

3. **"Le tecniche di prompting funzionano peggio in italiano"**: non testato direttamente. I miei prompt usavano vincoli, formati strutturati, role assignment ed esempi — tutto in italiano e tutto rispettato.

**La conclusione operativa che mi sento di dare:**

Promptare in inglese rimane una scelta razionale, ma per **motivi economici, non qualitativi**. A volume — chiamate API ripetute, sistemi agentici, pipeline produttive — il -20% di token in output dell'inglese si traduce in costi più bassi e finestra di contesto utilizzata in modo più efficiente. Sui task one-shot, scrivete nella lingua in cui pensate meglio: il modello vi seguirà bene comunque.

---

## Limitazioni dichiarate

Onestà metodologica richiede che dichiari esplicitamente i limiti di questo studio. Sono diversi.

**1. Un solo modello.** Tutti i test sono stati eseguiti su Claude Opus 4.7. I risultati potrebbero non generalizzarsi a GPT, Gemini, Mistral, Llama, o ai modelli più piccoli (Haiku, Sonnet, Mini, ecc.). I modelli più piccoli, in particolare, potrebbero mostrare differenze IT/EN più marcate, perché hanno meno capacità di "compensare" il bias di training.

**2. Modelli open source o fine-tunati sull'italiano non sono stati testati.** Progetti come Minerva (Sapienza/CINECA) o LLaMAntino sono fuori dal perimetro di questo studio. Non posso dire nulla sul loro comportamento.

**3. Temperatura non controllata esplicitamente.** Nell'harness usato (Claude Code con sub-agent), la temperatura non era impostabile né leggibile direttamente. Le 5 ripetizioni per coppia servono a esporre la varianza, ma non sostituiscono un controllo esplicito del parametro. Le condizioni sono comunque state identiche tra versione italiana e inglese.

**4. Output tramite sub-agent, non chiamate API "pure".** Le run sono state eseguite all'interno di un wrapper Claude Code, non in sessioni di chat completamente pulite. Il wrapper era identico per le versioni italiana e inglese, quindi non può aver introdotto bias differenziali. Ma rimane una minore differenza dal contesto "sessione di chat utente".

**5. Numero di parole come proxy per i token.** Le stime di token sono basate su `chars/4`. Per confronti precisi servirebbe accesso ai conteggi esatti dell'API, non disponibili nel mio setup. La direzione del risultato (italiano produce più token) non cambia, ma i numeri precisi potrebbero variare del ±10-15%.

**6. La saturazione del contesto non è stata raggiunta.** Come dichiarato nei risultati dell'Esperimento 2, il modello si autolimita prima di entrare in regimi di saturazione vera. Questo studio non esclude che esistano regimi estremi (es. forzare output oltre i 10.000 parole, o input nell'ordine delle 50.000+ parole) in cui la differenza italiano/inglese diventi rilevante.

**7. Metriche oggettive, non soggettive.** Non ho valutato qualità soggettiva degli output (eleganza dello stile, persuasività, "naturalezza" del tono). Ho misurato compliance a regole esplicite. Una valutazione qualitativa cieca da parte di valutatori umani potrebbe far emergere differenze che le metriche non catturano.

**8. Task scelti dall'autore.** I 15 task sono rappresentativi del lavoro quotidiano di un professionista AI, ma sono una selezione personale. Task molto specialistici (matematica avanzata, programmazione complessa, traduzione letteraria, copywriting persuasivo) potrebbero comportarsi diversamente.

Queste limitazioni non invalidano i risultati nel loro perimetro, ma definiscono dove finisce ciò che lo studio può dire e dove iniziano l'inferenza e l'opinione.

---

## Appendice tecnica

### Setup di esecuzione

- **Modello**: `claude-opus-4-7` (risolto da `model: opus` nei sub-agent di Claude Code).
- **Harness**: Claude Code in modalità agentica con sub-agent dedicati. Un sub-agent fresco per ogni run, nessun contesto condiviso.
- **Isolamento**: 100% garantito. Ogni run riceve solo il prompt corrispondente, scritto su file, e produce output su file.
- **Ripetizioni**: 5 per coppia (task, lingua) in entrambi gli esperimenti.
- **Run totali**: 150 (Esperimento 1) + 50 (Esperimento 2) = 200.

### Metriche calcolate (script Python deterministico)

Esperimento 1 (`metrics.py`):
- `word_count`, `char_count`, `token_estimate` (chars/4)
- `length_compliance` (rispetto del limite di parole, con deviation)
- `item_count_compliance` (numero elementi prodotti vs richiesti)
- `format_compliance` (validità JSON, presenza tabella, struttura bullet)
- `forbidden_elements_present` (regex con awareness di disclaimer di esclusione)
- `parse_notes` (flag euristica vs esatta per ogni metrica)

Esperimento 2 (`stress_metrics.py`):
- Tutte le metriche di sopra, più:
- `truncated` (heuristic: l'output finisce con punteggiatura/struttura completa?)
- `first_third_rate` e `last_third_rate` (compliance posizionale)
- `degradation_delta` (= first_third - last_third)
- `recall_early`, `recall_mid`, `recall_late` (per task Asse B)
- `contradictions_surfaced` (binary, per B2)

### Cosa è esatto e cosa è euristico

**Esatto** (alta affidabilità):
- Conteggi parole e caratteri
- Validità JSON tramite parsing
- Presenza di tabelle/bullet
- Conteggi di unità chiaramente enumerate (capitoli, item numerati, step)
- Recall in B1 via string match esatto dei valori inseriti

**Euristico** (può produrre falsi positivi/negativi, dichiarato nelle `parse_notes`):
- Conteggio di "premesse" / "ipotesi" / "milestone" tramite match di parole chiave
- Stima sillabe in P12 (vowel-group counting)
- Rilevamento troncamento via punteggiatura finale
- Match di "signal word" per le contraddizioni in B2

In nessun caso le valutazioni qualitative ("è meglio?", "è più chiaro?") sono state delegate a un modello. Tutto è stato misurato meccanicamente, secondo regole definite a priori.

### Sample inputs

I 11 task del primo esperimento che richiedevano input placeholder hanno usato sample input realistici preparati a mano (documenti di business, proposte commerciali, RFP, descrizioni di progetti). Il documento di test per l'Asse B del secondo esperimento è un report fittizio di ~6000 parole in italiano, costruito appositamente con 10 fatti verificabili inseriti in posizioni note e 3 contraddizioni intenzionali. Tutti i sample input e il documento di test sono nel repository.

### Riproducibilità

L'intero studio è progettato per essere riprodotto. Il repository pubblico (link in fondo) contiene:

- I 15 prompt dell'Esperimento 1 (versione IT e EN per ognuno)
- I 5 prompt dell'Esperimento 2 (versione IT e EN per ognuno)
- I sample input usati
- Il documento di test per l'Asse B
- I 200 output grezzi
- Gli script di metrica
- I file CSV con tutte le metriche calcolate
- Le tabelle riassuntive

Per riprodurre lo studio basta clonare il repository, ottenere accesso a Claude Opus 4.7, ed eseguire i prompt nelle condizioni dichiarate. Eventuali risultati significativamente diversi sono benvenuti come contributi.

---

## Materiali e contatti

**Repository GitHub**: https://github.com/ledger-things/prompting-italian-vs-english

Il repository contiene tutti i materiali citati in questo report: prompt, sample input, output grezzi delle 200 run, script di analisi, metriche calcolate, summary tecnici. Tutto rilasciato con licenza permissiva per uso, modifica, e replica.

**Per discussioni, repliche, contestazioni dei risultati**: il modo migliore è aprire una issue sul repository, oppure scrivermi su LinkedIn.

**LinkedIn**: [linkedin.com/in/giuseppe-pace](https://linkedin.com/in/giuseppe-pace)

---

*Questo report è stato pubblicato il 29 maggio 2026. La metodologia, i dati e gli script sono open per consentire la replica indipendente. Se replicate i test e ottenete risultati diversi, fatemelo sapere — è esattamente questo il modo in cui questa conoscenza si raffina.*

*Giuseppe Pace — AI Engineer & Co-founder @ Ledger Things*
