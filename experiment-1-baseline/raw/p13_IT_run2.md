# Agenda – Meeting di allineamento (45 min)

**Argomento:** Allineamento sul rilascio della nuova dashboard di reporting (attualmente in ritardo di 3 settimane rispetto alla data prevista)
**Partecipanti:** 4 persone
- **PM** (Product Manager / facilitatore)
- **Tech Lead** (sviluppo)
- **QA** (test e qualità)
- **Stakeholder** (referente business / sponsor)

---

## 0–3 min — Apertura e obiettivo del meeting
**Obiettivo:** Fissare lo scopo della call (capire la causa del ritardo e definire una nuova data realistica con piano di rientro) e condividere le 3 domande a cui usciremo con una risposta: *Perché siamo in ritardo? Quando rilasciamo? Cosa cambiamo da subito?*
**Chi parla:** PM

## 3–10 min — Stato attuale fattuale del rilascio
**Obiettivo:** Presentare cosa è completato, cosa è in corso e cosa è bloccato, con percentuali/numeri concreti (feature pronte, bug aperti per severità, ambienti disponibili). Niente interpretazioni, solo fatti.
**Chi parla:** Tech Lead

## 10–18 min — Analisi delle cause del ritardo
**Obiettivo:** Identificare i 2–3 fattori principali che hanno generato le 3 settimane di scostamento (es. dipendenze esterne, scope aggiunto, debito tecnico, capacità del team) e distinguere cause già risolte da cause ancora attive.
**Chi parla:** Tech Lead (cause tecniche) + PM (cause di scope/processo)

## 18–25 min — Rischi residui e impatti su qualità
**Obiettivo:** Elencare i rischi ancora aperti verso il go-live (bug critici noti, copertura test mancante, performance della dashboard) e quantificare quanto tempo di test/hardening serve realisticamente prima del rilascio.
**Chi parla:** QA

## 25–32 min — Impatto sul business e priorità
**Obiettivo:** Chiarire quali utilizzi/decisioni business dipendono dalla dashboard, qual è la deadline davvero vincolante e quali metriche/feature sono "must-have" al lancio rispetto a quelle posticipabili.
**Chi parla:** Stakeholder

## 32–40 min — Opzioni di rilascio a confronto
**Obiettivo:** Mettere a confronto 2–3 scenari concreti con relativa nuova data e trade-off:
1. Rilascio completo posticipato
2. Rilascio in due fasi (MVP della dashboard ora + restanti report dopo)
3. Soft-launch a un sottoinsieme di utenti
Valutare ciascuna opzione su tempi, rischio qualità e valore business.
**Chi parla:** PM (presenta) con input di Tech Lead, QA e Stakeholder su fattibilità

## 40–45 min — Decisioni e next step
**Obiettivo:** Chiudere con decisioni esplicite e azioni assegnate:
- Opzione di rilascio scelta e **nuova data di go-live confermata**
- Scope finale del primo rilascio (cosa entra / cosa esce)
- Lista delle azioni di rientro con **owner e scadenza** per ciascuna
- Eventuali sblocchi/escalation necessari e chi se ne occupa
- Data e modalità del prossimo check di allineamento
**Chi parla:** PM (formalizza decisioni e owner); ogni responsabile conferma a voce la propria azione e scadenza

---

### Regole di conduzione
- Il PM tiene il tempo e taglia le digressioni: ogni punto fuori agenda va in un *parking lot* da riprendere a fine call o per iscritto.
- Materiali (stato avanzamento, lista bug, scenari di rilascio) condivisi **prima** del meeting, così la call serve a decidere, non ad aggiornarsi.
- Si esce dalla riunione solo con: nuova data, scope deciso e azioni con owner e scadenza.
