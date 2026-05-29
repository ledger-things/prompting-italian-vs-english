# Piano di Migrazione: da Server On-Premise a Architettura Cloud AWS (Zero Downtime)

Di seguito la scomposizione del progetto in milestone e task attuabili, in ordine cronologico. I task sul **percorso critico** (bloccanti) sono contrassegnati con un asterisco (`*`).

---

## Milestone 1 — Assessment e Pianificazione
*Durata complessiva stimata: ~3-4 settimane*

| # | Task | Durata stimata | Dipendenza |
|---|------|----------------|------------|
| 1.1 | **Inventariare* l'intero parco applicativo, infrastrutturale e dei dati (applicazioni, database, servizi, dipendenze, flussi di rete) | 5-7 giorni | — |
| 1.2 | **Analizzare* le interdipendenze tra i sistemi e classificare i carichi di lavoro per criticità e strategia di migrazione (6R: Rehost, Replatform, Refactor, ecc.) | 4-5 giorni | Dipende da 1.1* |
| 1.3 | Definire i requisiti di SLA, RPO/RTO e i criteri di "zero downtime" per ciascuna applicazione | 3 giorni | Dipende da 1.2 |
| 1.4 | **Stimare* i costi cloud (TCO) e ottenere l'approvazione di budget e stakeholder | 4 giorni | Dipende da 1.2* |
| 1.5 | Definire le metriche di successo e il piano di rollback ad alto livello | 2 giorni | Dipende da 1.3 |

---

## Milestone 2 — Progettazione dell'Architettura e Landing Zone AWS
*Durata complessiva stimata: ~4-5 settimane*

| # | Task | Durata stimata | Dipendenza |
|---|------|----------------|------------|
| 2.1 | **Progettare* l'architettura target su AWS (VPC, subnet, availability zone, account multipli, networking ibrido) | 7-8 giorni | Dipende da 1.2 e 1.3* |
| 2.2 | **Implementare* la Landing Zone AWS (AWS Organizations, IAM, Control Tower, baseline di sicurezza e compliance) | 6-8 giorni | Dipende da 2.1* |
| 2.3 | **Configurare* la connettività ibrida on-premise ⟷ AWS (Direct Connect o Site-to-Site VPN) per la sincronizzazione e il traffico parallelo | 5-7 giorni | Dipende da 2.2* |
| 2.4 | Codificare l'infrastruttura come codice (Terraform/CloudFormation) e impostare le pipeline CI/CD | 6-7 giorni | Dipende da 2.2 |
| 2.5 | Configurare osservabilità, logging e alerting (CloudWatch, X-Ray, dashboard) | 4 giorni | Dipende da 2.2 |

---

## Milestone 3 — Migrazione Pilota e Validazione
*Durata complessiva stimata: ~3-4 settimane*

| # | Task | Durata stimata | Dipendenza |
|---|------|----------------|------------|
| 3.1 | **Selezionare* e migrare un'applicazione pilota a basso rischio (proof of concept) | 5-7 giorni | Dipende da 2.3 e 2.4* |
| 3.2 | **Impostare* la replica dati in tempo reale verso AWS (AWS DMS / replica nativa del DB) per il sistema pilota | 4-5 giorni | Dipende da 3.1* |
| 3.3 | **Eseguire* test funzionali, di carico, di failover e di sicurezza sul pilota | 5-6 giorni | Dipende da 3.2* |
| 3.4 | Validare la procedura di cutover e di rollback sul pilota | 3 giorni | Dipende da 3.3 |
| 3.5 | Documentare lezioni apprese, runbook e affinare i piani di migrazione | 3 giorni | Dipende da 3.4 |

---

## Milestone 4 — Migrazione Massiva con Strategia Zero Downtime
*Durata complessiva stimata: ~8-12 settimane (a ondate)*

| # | Task | Durata stimata | Dipendenza |
|---|------|----------------|------------|
| 4.1 | **Migrare* le applicazioni a ondate, mantenendo la replica dati continua e ambienti in esecuzione parallela on-premise/AWS | 6-10 settimane (incrementale) | Dipende da 3.4 e 3.5* |
| 4.2 | **Eseguire* il cutover del traffico in modalità progressiva (DNS weighted routing / blue-green / canary) per ogni applicazione | 1-2 giorni per ondata | Dipende da 4.1* |
| 4.3 | **Monitorare* in tempo reale prestazioni, errori e SLA durante e dopo ogni cutover | Continuo durante M4 | Dipende da 4.2* |
| 4.4 | Tenere pronto e testato il rollback immediato per ogni ondata fino al periodo di stabilizzazione | Continuo durante M4 | Dipende da 4.2 |
| 4.5 | Sincronizzare i dati finali e disattivare la scrittura verso l'on-premise una volta validata l'ondata | 1 giorno per ondata | Dipende da 4.3 |

---

## Milestone 5 — Stabilizzazione, Ottimizzazione e Decommissioning
*Durata complessiva stimata: ~3-4 settimane*

| # | Task | Durata stimata | Dipendenza |
|---|------|----------------|------------|
| 5.1 | **Verificare* la piena operatività post-migrazione e la chiusura degli SLA/zero-downtime per tutte le applicazioni | 5 giorni | Dipende da 4.3 e 4.5* |
| 5.2 | Ottimizzare costi e prestazioni (right-sizing, auto-scaling, Reserved Instances/Savings Plans) | 5-7 giorni | Dipende da 5.1 |
| 5.3 | Raffinare hardening di sicurezza, backup, disaster recovery e compliance in produzione | 5 giorni | Dipende da 5.1 |
| 5.4 | **Decommissionare* l'infrastruttura on-premise dopo il periodo di hypercare/grace period | 4-5 giorni | Dipende da 5.1* |
| 5.5 | Formare i team operativi e consegnare documentazione finale, runbook e handover | 4 giorni | Dipende da 5.2 e 5.3 |

---

## Percorso Critico (task bloccanti)

Il percorso critico attraversa i task contrassegnati con asterisco e rappresenta la sequenza che determina la durata minima del progetto:

**1.1\*** → **1.2\*** → **2.1\*** → **2.2\*** → **2.3\*** → **3.1\*** → **3.2\*** → **3.3\*** → **4.1\*** → **4.2\*** → **4.3\*** → **5.1\*** → **5.4\***

(Il task **1.4\*** è bloccante in parallelo perché senza approvazione del budget non si avvia la fase di implementazione.)

**Durata totale stimata del progetto: ~22-30 settimane (circa 5,5-7,5 mesi)**, fortemente dipendente dal numero di applicazioni e dalla complessità dei dati.

### Fattori chiave per garantire lo Zero Downtime
- **Esecuzione parallela** degli ambienti on-premise e AWS durante la transizione (task 4.1).
- **Replica dati continua** (CDC) per minimizzare la finestra di sincronizzazione (task 3.2, 4.5).
- **Cutover progressivo** del traffico tramite DNS weighted/blue-green/canary, mai un "big bang" (task 4.2).
- **Rollback sempre pronto e testato** ad ogni ondata (task 3.4, 4.4).
- **Monitoraggio in tempo reale** degli SLA per intervenire prima che l'utente percepisca degrado (task 4.3, 5.1).
