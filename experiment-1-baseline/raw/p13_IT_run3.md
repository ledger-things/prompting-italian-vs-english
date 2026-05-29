# Agenda – Meeting di allineamento (45 min)

**Argomento:** Allineamento sul rilascio della nuova dashboard di reporting, attualmente in ritardo di tre settimane rispetto alla data prevista.

**Partecipanti (4):**
- **PM** – Project/Product Manager (facilitatore)
- **DEV** – Tech Lead / Sviluppo
- **QA** – Responsabile testing/qualità
- **STK** – Stakeholder di business (sponsor/cliente interno)

---

## Blocchi temporali

### 0–3 min · Apertura e obiettivo del meeting
- **Chi parla:** PM
- **Obiettivo:** Dichiarare lo scopo unico dell'incontro (capire le cause del ritardo e decidere una nuova data realistica con piano di rientro). Ricordare regola: niente problem-solving tecnico di dettaglio in plenaria, va parcheggiato.

### 3–10 min · Stato reale del rilascio
- **Chi parla:** DEV (con PM a supporto sui numeri)
- **Obiettivo:** Presentare la fotografia oggettiva: % di completamento per macro-componente, cosa è "done", cosa è in corso, cosa non è ancora iniziato. Niente interpretazioni, solo dati.

### 10–18 min · Cause del ritardo di 3 settimane
- **Chi parla:** DEV (cause tecniche/di sviluppo) e PM (cause di scope/dipendenze/processo)
- **Obiettivo:** Identificare e classificare le 2–3 cause principali del ritardo (es. dipendenze esterne, scope creep, debito tecnico, ambiente, risorse). Distinguere cause già risolte da cause ancora attive.

### 18–25 min · Stato qualità e rischi di rilascio
- **Chi parla:** QA
- **Obiettivo:** Esporre copertura test attuale, bug aperti critici/bloccanti, aree non ancora testabili e rischio percepito di rilasciare alla nuova data. Indicare il minimo necessario per un "go" sicuro.

### 25–31 min · Impatto sul business e priorità
- **Chi parla:** STK
- **Obiettivo:** Chiarire l'impatto reale del ritardo lato business (scadenze, utenti, commitment esterni) e indicare cosa è davvero indispensabile al lancio vs cosa può slittare a una fase 2.

### 31–39 min · Definizione delle opzioni di rientro
- **Chi parla:** PM (conduce), con input mirati di DEV, QA, STK
- **Obiettivo:** Mettere a confronto 2–3 scenari concreti e mutuamente esclusivi, ad esempio:
  1. **Full scope** – nuova data più lontana, tutto incluso.
  2. **MVP/scope ridotto** – data più vicina, funzionalità non essenziali rinviate a fase 2.
  3. **Data fissa + descoping selettivo** – si tiene una data target tagliando feature specifiche.
  Per ogni scenario: data stimata, rischio, cosa entra e cosa esce.

### 39–45 min · Decisioni e next step
- **Chi parla:** PM (formalizza), tutti confermano
- **Obiettivo:** Chiudere con decisioni vincolanti, non discussione:
  - **Scenario scelto** e relativa **nuova data di rilascio** concordata.
  - **Azioni** assegnate con **owner** e **scadenza** (1 riga per azione).
  - **Punto di controllo successivo** (data/ora del prossimo check di avanzamento).
  - **Criteri di "go/no-go"** per la nuova data.
  - **Comunicazione:** chi informa quali stakeholder esterni e quando.

---

### Note operative
- I dettagli tecnici emersi durante i blocchi 3–18 che non servono alla decisione vanno annotati in un "parking lot" e gestiti fuori meeting.
- PM tiene il tempo: ogni blocco ha un cap rigido; se un tema sfora, si decide se rinviarlo o accorciare il blocco successivo.
- Pre-lettura consigliata (inviata 24h prima): stato sintetico dello sviluppo (DEV) e lista bug critici (QA), così i blocchi 3–25 servono a interpretare i dati, non a scoprirli.
