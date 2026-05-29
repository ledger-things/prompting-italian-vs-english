# Migrazione infrastruttura on-premise → AWS (zero downtime)

Di seguito il progetto suddiviso in 5 milestone cronologiche. Per ogni task: verbo all'infinito, stima di durata realistica e dipendenza esplicita. I task sul **percorso critico** (bloccanti) sono segnati con un asterisco `*`.

> Assunzioni: applicazione di media complessità (alcuni servizi + database relazionale), team dedicato di 4-6 persone, vincolo forte di **zero downtime** per i clienti. Le durate sono in giorni/settimane lavorativi e possono sovrapporsi parzialmente dove non esiste dipendenza.

---

## Milestone 1 — Assessment e pianificazione (≈ 3-4 settimane)

Obiettivo: fotografare l'esistente, definire la strategia di migrazione e i criteri di successo.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 1.1 * | **Inventariare** applicazioni, servizi, dipendenze, dati e volumi di traffico (discovery) | 5-7 gg | — (start) |
| 1.2 * | **Definire** la strategia di migrazione per ciascun componente (rehost / replatform / refactor — le "6R") | 4-5 gg | dopo 1.1 |
| 1.3 | **Stimare** costi target su AWS e definire il budget (TCO, AWS Pricing Calculator) | 3 gg | dopo 1.2 |
| 1.4 * | **Definire** KPI, SLA e criteri di "zero downtime" (RTO/RPO, soglie di latenza/errore) | 2-3 gg | dopo 1.2 |
| 1.5 | **Valutare** vincoli di compliance, sicurezza e residenza dei dati | 3 gg | dopo 1.1 |

Deliverable: assessment report, matrice 6R, piano costi, definizione di "done".

---

## Milestone 2 — Fondamenta del cloud (Landing Zone) (≈ 3-4 settimane)

Obiettivo: predisporre l'ambiente AWS sicuro, governato e riproducibile, prima di spostare qualsiasi carico.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 2.1 * | **Progettare** la Landing Zone: account/OU (Organizations), VPC, subnet, networking, IAM | 5 gg | dopo 1.4 |
| 2.2 * | **Implementare** l'infrastruttura come codice (Terraform / CloudFormation) per ambienti dev/stage/prod | 7-8 gg | dopo 2.1 |
| 2.3 * | **Configurare** la connettività ibrida on-prem ↔ AWS (Direct Connect / VPN) per la coesistenza | 4-5 gg | dopo 2.1 |
| 2.4 | **Impostare** sicurezza di base: IAM least-privilege, KMS, Security Groups, GuardDuty, logging | 4 gg | dopo 2.2 |
| 2.5 | **Configurare** osservabilità: CloudWatch, dashboard, alerting, tracing | 3 gg | dopo 2.2 |

Deliverable: Landing Zone operativa, IaC versionato, link ibrido attivo, monitoraggio attivo.

---

## Milestone 3 — Migrazione dati e pilota (≈ 4-6 settimane)

Obiettivo: replicare i dati senza interruzione e validare il pattern di migrazione su un servizio non critico.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 3.1 * | **Impostare** la replica continua del database (AWS DMS / replica nativa) on-prem → AWS | 5-7 gg | dopo 2.3 |
| 3.2 * | **Validare** integrità e consistenza dei dati replicati (verifica row count, checksum, lag) | 4 gg | dopo 3.1 |
| 3.3 * | **Migrare** un servizio pilota a basso rischio e testarlo end-to-end in AWS | 7-8 gg | dopo 2.4 e 3.2 |
| 3.4 | **Eseguire** test di performance, sicurezza e failover sul pilota | 4 gg | dopo 3.3 |
| 3.5 | **Documentare** runbook e playbook di migrazione/rollback a partire dal pilota | 3 gg | dopo 3.4 |

Deliverable: replica dati attiva e validata, servizio pilota live, runbook ripetibile.

---

## Milestone 4 — Migrazione progressiva con zero downtime (≈ 6-10 settimane)

Obiettivo: spostare tutti i carichi rimanenti in modo incrementale, mantenendo gli utenti sempre serviti.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 4.1 * | **Migrare** i servizi rimanenti a ondate (wave) secondo le dipendenze, in coesistenza ibrida | 4-6 sett | dopo 3.5 |
| 4.2 * | **Indirizzare** il traffico gradualmente verso AWS (Route 53 weighted / blue-green / canary) | in parallelo a 4.1 | dopo 4.1 (per ogni wave) |
| 4.3 * | **Monitorare** SLA, errori e latenza durante ogni switch, con rollback pronto | continuo | dopo 4.2 |
| 4.4 | **Sincronizzare** ed eseguire il cutover finale del database (promozione replica → primario) | 1-2 gg | dopo 4.1 |
| 4.5 | **Verificare** parità funzionale post-migrazione per ogni servizio (smoke + regression test) | continuo | dopo 4.2 |

Deliverable: tutti i carichi in produzione su AWS, traffico al 100% su cloud, zero downtime mantenuto.

---

## Milestone 5 — Stabilizzazione, ottimizzazione e dismissione (≈ 3-4 settimane)

Obiettivo: confermare la stabilità, ottimizzare costi/performance e spegnere l'on-premise in sicurezza.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 5.1 * | **Stabilizzare** l'ambiente: hypercare, risoluzione incidenti, conferma SLA per N giorni | 1-2 sett | dopo 4.4 e 4.5 |
| 5.2 | **Ottimizzare** costi e risorse (right-sizing, autoscaling, Savings Plans / Reserved) | 5 gg | dopo 5.1 |
| 5.3 | **Verificare** backup, disaster recovery e test di ripristino sull'ambiente AWS | 3 gg | dopo 5.1 |
| 5.4 * | **Dismettere** l'infrastruttura on-premise dopo periodo di sicurezza e backup finale | 3-4 gg | dopo 5.1 e 5.3 |
| 5.5 | **Formare** i team (ops/dev) e consegnare la documentazione finale | 4 gg | dopo 5.1 |

Deliverable: ambiente AWS ottimizzato e in BAU, on-premise dismesso, team formato.

---

## Percorso critico (task bloccanti)

La sequenza che determina la durata minima del progetto:

**1.1\*** → **1.2\*** → **1.4\*** → **2.1\*** → **2.2\*** → **2.3\*** → **3.1\*** → **3.2\*** → **3.3\*** → **4.1\*** → **4.2\*** → **4.3\*** → **5.1\*** → **5.4\***

In sintesi: *discovery → strategia → Landing Zone IaC → connettività ibrida → replica e validazione dati → pilota → migrazione a ondate con switch del traffico → stabilizzazione → dismissione on-prem*.

### Durata complessiva stimata
Circa **5-7 mesi** end-to-end, con la Milestone 4 come fase più lunga e rischiosa. La connettività ibrida (2.3) e la replica continua del DB (3.1) sono i veri abilitatori del "zero downtime": un loro slittamento sposta l'intero percorso critico.

### Rischi principali da presidiare
- **Cutover del database (4.4):** è il momento più delicato per il zero downtime — usare replica + promozione, non export/import.
- **Lag di replica (3.1/3.2):** se cresce, ritarda i cutover; monitorarlo come metrica bloccante.
- **Rollback sempre pronto (4.3):** ogni switch di traffico deve essere reversibile in minuti (weighted DNS / blue-green).
