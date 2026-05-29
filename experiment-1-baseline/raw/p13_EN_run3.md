# Agenda riunione di allineamento (45 minuti)

**Tema:** Allineamento sul rilascio della nuova dashboard di reporting, attualmente in ritardo di tre settimane rispetto alla data prevista.

**Partecipanti (ruoli di riferimento):**
- **PM** – Project/Product Manager (facilita la riunione)
- **DEV** – Referente sviluppo / tech lead
- **QA** – Referente test e qualità
- **STK** – Stakeholder di business / sponsor del progetto

---

## 0–5 min — Inquadramento del ritardo e obiettivo della riunione
**Obiettivo:** Allineare tutti sullo stato attuale (3 settimane di ritardo), sui numeri chiave e definire l'esito atteso della riunione: una nuova data di rilascio concordata e un piano di rientro.
**Chi parla:** PM (espone in modo sintetico lo stato, mostra la timeline pianificata vs. reale, fissa lo scopo dell'incontro).

## 5–15 min — Cause tecniche del ritardo e stato di completamento
**Obiettivo:** Identificare con precisione i fattori che hanno generato lo slittamento (debito tecnico, dipendenze esterne, requisiti cambiati, sottostima) e quantificare il lavoro residuo per ogni componente della dashboard (% completamento, attività ancora aperte).
**Chi parla:** DEV (presenta il dettaglio tecnico e il backlog residuo); PM (sintetizza e classifica le cause per priorità).

## 15–25 min — Stato dei test, rischi di qualità e bug aperti
**Obiettivo:** Valutare la copertura dei test, i bug bloccanti ancora aperti e i rischi di qualità che potrebbero impattare ulteriormente la data di rilascio; stabilire quali test sono prerequisito al go-live.
**Chi parla:** QA (espone bug aperti per severità, copertura test e tempi stimati di verifica); DEV (risponde sulla fattibilità delle fix e sui tempi correlati).

## 25–35 min — Impatto sul business e definizione dello scope minimo di rilascio
**Obiettivo:** Decidere quali funzionalità sono indispensabili per il primo rilascio (MVP) e quali rinviabili a una release successiva, valutando l'impatto del ritardo sugli utenti e sugli obiettivi di business.
**Chi parla:** STK (espone priorità di business e vincoli/scadenze esterne); PM (propone un perimetro ridotto "must-have vs. nice-to-have" e raccoglie il feedback di DEV e QA sulla fattibilità).

## 35–40 min — Definizione del piano di rientro e nuova data target
**Obiettivo:** Costruire un piano di recupero concreto sulla base dello scope concordato: sequenza di attività, eventuali risorse aggiuntive, e fissare una nuova data di rilascio realistica con relativa data di code-freeze.
**Chi parla:** PM (formalizza la proposta di nuova timeline); DEV e QA (confermano la sostenibilità di date e milestone).

## 40–45 min — Decisioni e prossimi passi
**Obiettivo:** Mettere a verbale le decisioni prese, assegnare azioni con responsabile e scadenza, e definire il punto di controllo successivo.
**Chi parla:** PM (riepiloga e formalizza); ciascun referente conferma le proprie azioni.

Output atteso da questo blocco:
- **Nuova data di rilascio** concordata e relativo code-freeze (responsabile: PM).
- **Scope confermato** per il rilascio (must-have / rinviati) (responsabile: STK + PM).
- **Lista azioni tecniche prioritarie** con owner e scadenza (responsabile: DEV).
- **Piano di test/criteri di go-live** definiti (responsabile: QA).
- **Data del prossimo check di avanzamento** (responsabile: PM).

---

### Note operative
- Tempo totale: **45 minuti esatti**.
- Il PM tiene il tempo per ciascun blocco; se un punto richiede più discussione del previsto, viene spostato nella lista azioni del blocco finale anziché sforare.
- Materiale da preparare prima della riunione (per non perdere tempo in apertura): timeline pianificata vs. reale, backlog residuo, lista bug per severità.
