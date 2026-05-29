# Migrazione Infrastruttura On-Premise → Cloud AWS (Zero Downtime)

Di seguito il progetto suddiviso in milestone cronologiche e task operativi. I task contrassegnati con **\*** appartengono al **percorso critico**: un loro ritardo fa slittare l'intero progetto.

---

## Milestone 1 — Assessment & Pianificazione
*Obiettivo: conoscere lo stato attuale, definire la strategia di migrazione e i criteri di successo.*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 1.1 | **Inventariare** tutte le applicazioni, server, database e flussi dati on-premise (CMDB, mappa delle dipendenze). **\*** | 2 settimane | — |
| 1.2 | **Definire** i requisiti non funzionali: RTO/RPO, SLA "zero downtime", vincoli di compliance e sicurezza. **\*** | 1 settimana | dopo 1.1 |
| 1.3 | **Classificare** ogni workload secondo le "6R" (Rehost, Replatform, Refactor, Repurchase, Retire, Retain). **\*** | 1 settimana | dopo 1.2 |
| 1.4 | **Stimare** i costi cloud (AWS Pricing/TCO) e ottenere l'approvazione di budget e business case. | 1 settimana | dopo 1.3 |
| 1.5 | **Redigere** il piano di migrazione complessivo con wave, ruoli (RACI) e criteri di rollback. **\*** | 1 settimana | dopo 1.3 |

**Durata milestone:** ~5 settimane

---

## Milestone 2 — Fondamenta AWS (Landing Zone)
*Obiettivo: costruire l'ambiente cloud sicuro, governato e connesso prima di spostare qualsiasi carico.*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 2.1 | **Configurare** la Landing Zone: AWS Organizations, account multi-ambiente, IAM, SSO, guardrail (SCP). **\*** | 2 settimane | dopo 1.5 |
| 2.2 | **Progettare** e implementare il networking: VPC, subnet, routing, security group, DNS (Route 53). **\*** | 2 settimane | dopo 2.1 |
| 2.3 | **Stabilire** la connettività ibrida on-prem ↔ AWS (Direct Connect o Site-to-Site VPN) per la migrazione live. **\*** | 2 settimane | dopo 2.2 |
| 2.4 | **Implementare** monitoraggio, logging e allarmi (CloudWatch, CloudTrail) e baseline di sicurezza. | 1 settimana | dopo 2.1 |
| 2.5 | **Codificare** l'infrastruttura come IaC (Terraform/CloudFormation) e la pipeline CI/CD. | 2 settimane | dopo 2.2 |

**Durata milestone:** ~4-5 settimane

---

## Milestone 3 — Migrazione Dati & Replica Continua
*Obiettivo: portare i dati nel cloud mantenendo le due copie sincronizzate, condizione abilitante per lo zero downtime.*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 3.1 | **Predisporre** i target dati su AWS (RDS/Aurora, S3, storage) coerenti con la classificazione. **\*** | 1 settimana | dopo 2.3 |
| 3.2 | **Configurare** la replica continua dei database (AWS DMS / replica nativa) con CDC on-prem → cloud. **\*** | 2 settimane | dopo 3.1 |
| 3.3 | **Validare** integrità e consistenza dei dati replicati (reconciliation, checksum). **\*** | 1 settimana | dopo 3.2 |
| 3.4 | **Sincronizzare** asset statici e file (S3 DataSync) e definire la strategia di backup. | 1 settimana | dopo 3.1 |
| 3.5 | **Misurare** il lag di replica e ottimizzarlo per garantire la finestra di cutover. **\*** | continuo (1 sett.) | dopo 3.2 |

**Durata milestone:** ~4 settimane (replica attiva fino al cutover)

---

## Milestone 4 — Deploy Applicativo, Test & Collaudo
*Obiettivo: avere lo stack applicativo funzionante e validato nel cloud, in parallelo all'on-premise.*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 4.1 | **Distribuire** le applicazioni su AWS (EC2/ECS/EKS/Lambda) secondo la strategia 6R. **\*** | 3 settimane | dopo 2.5 e 3.1 |
| 4.2 | **Eseguire** test funzionali, di integrazione e di sicurezza nell'ambiente cloud. **\*** | 2 settimane | dopo 4.1 |
| 4.3 | **Effettuare** load/performance test e tuning dell'auto-scaling per reggere il traffico di produzione. **\*** | 1 settimana | dopo 4.2 |
| 4.4 | **Predisporre** il bilanciamento (ALB/NLB) e il meccanismo di switch del traffico (DNS weighted / blue-green). **\*** | 1 settimana | dopo 4.3 |
| 4.5 | **Condurre** un test end-to-end di cutover e di rollback in ambiente di staging (dry-run). **\*** | 1 settimana | dopo 4.4 e 3.3 |

**Durata milestone:** ~5-6 settimane

---

## Milestone 5 — Cutover Zero-Downtime & Stabilizzazione
*Obiettivo: spostare il traffico produttivo senza interruzioni, verificare e dismettere l'on-premise.*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 5.1 | **Pianificare** la finestra di cutover, comunicare a stakeholder/clienti e congelare i change (change freeze). **\*** | 3 giorni | dopo 4.5 |
| 5.2 | **Spostare** progressivamente il traffico su AWS (canary / weighted DNS / blue-green) monitorando i KPI. **\*** | 2-3 giorni | dopo 5.1 e 3.5 |
| 5.3 | **Verificare** in produzione integrità dati, latenza ed errori; tenere pronto il rollback istantaneo. **\*** | 3 giorni | dopo 5.2 |
| 5.4 | **Promuovere** AWS a sistema primario e disattivare la replica inversa una volta confermata la stabilità. | 2 giorni | dopo 5.3 |
| 5.5 | **Dismettere** l'infrastruttura on-premise, ottimizzare i costi cloud e consegnare runbook/documentazione (handover). | 1-2 settimane | dopo 5.4 |

**Durata milestone:** ~2-3 settimane

---

## Percorso Critico (Critical Path)

La sequenza bloccante che determina la durata minima del progetto è:

**1.1 → 1.2 → 1.3 → 1.5 → 2.1 → 2.2 → 2.3 → 3.1 → 3.2 → 3.3 → 4.1 → 4.2 → 4.3 → 4.4 → 4.5 → 5.1 → 5.2 → 5.3**

(con il task continuo **3.5** sul lag di replica come vincolo abilitante per il cutover 5.2).

**Durata complessiva stimata del percorso critico: ~5-6 mesi**, a seconda della complessità degli applicativi e dei volumi di dati.

---

## Note chiave per lo "zero downtime"
- La **connettività ibrida (2.3)** e la **replica continua (3.2-3.5)** sono i due pilastri che permettono di mantenere on-prem e cloud allineati durante tutta la transizione.
- Il **cutover (5.2)** deve usare tecniche di switch graduale (DNS weighted / blue-green / canary) con **rollback sempre pronto** fino alla conferma di stabilità (5.3).
- Il **change freeze (5.1)** evita modifiche concorrenti che romperebbero la sincronizzazione durante la finestra critica.
- Le stime di durata sono indicative e vanno calibrate su numero di workload, dimensione dei DB e disponibilità del team.
