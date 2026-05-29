# Migrazione infrastruttura on-premise → AWS (zero downtime)

Di seguito il progetto suddiviso in 5 milestone cronologiche. I task bloccanti sul **percorso critico** sono segnati con un **asterisco (\*)**. Le durate presuppongono un team dedicato di 4-6 persone (cloud engineer, SRE, DBA, sviluppatore senior, project lead).

---

## Milestone 1 — Assessment, governance e fondamenta AWS
**Durata complessiva stimata: ~4-5 settimane**

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 1.1 \* | **Inventariare** l'intero parco applicativo on-premise (servizi, DB, dipendenze, integrazioni, traffico, SLA, RTO/RPO) | 2 settimane | — (task iniziale) |
| 1.2 \* | **Classificare** ogni workload con strategia di migrazione (6R: rehost, replatform, refactor, repurchase, retire, retain) | 1 settimana | dipende da 1.1 |
| 1.3 | **Definire** la AWS Landing Zone (multi-account con AWS Organizations, Control Tower, struttura OU) | 1,5 settimane | dipende da 1.1 |
| 1.4 \* | **Configurare** networking di base e governance (VPC, subnet, IAM, policy di sicurezza, budget e tagging) | 1,5 settimane | dipende da 1.3 |
| 1.5 | **Stabilire** i criteri di successo, le metriche di zero-downtime e il piano di rollback | 0,5 settimane | dipende da 1.2 |

---

## Milestone 2 — Connettività ibrida e piattaforma di base
**Durata complessiva stimata: ~4 settimane**

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 2.1 \* | **Implementare** la connettività ibrida sicura on-prem ↔ AWS (Direct Connect o Site-to-Site VPN, con ridondanza) | 2 settimane | dipende da 1.4 |
| 2.2 \* | **Predisporre** l'Infrastructure as Code (Terraform/CloudFormation) e le pipeline CI/CD per ambienti riproducibili | 2 settimane | dipende da 1.4 |
| 2.3 | **Configurare** osservabilità centralizzata (CloudWatch, logging, tracing, alerting) su entrambi gli ambienti | 1,5 settimane | dipende da 2.2 |
| 2.4 | **Realizzare** la gestione di segreti e configurazioni (Secrets Manager / Parameter Store, KMS) | 1 settimana | dipende da 2.2 |
| 2.5 | **Validare** la connettività ibrida con test di latenza, throughput e failover | 0,5 settimane | dipende da 2.1 |

---

## Milestone 3 — Migrazione dati e replica continua
**Durata complessiva stimata: ~5-6 settimane**

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 3.1 \* | **Progettare** lo schema dati target su AWS (RDS/Aurora, DynamoDB, ecc.) e la strategia di replica | 1,5 settimane | dipende da 2.1 |
| 3.2 \* | **Impostare** la replica continua dei database con AWS DMS in modalità CDC (Change Data Capture) | 2 settimane | dipende da 3.1 |
| 3.3 | **Migrare** dati statici e oggetti (file, asset, backup) verso S3 / EFS con DataSync | 1,5 settimane | dipende da 2.1 |
| 3.4 \* | **Verificare** l'integrità e la consistenza dei dati replicati (checksum, reconciliation, lag di replica) | 1 settimana | dipende da 3.2 |
| 3.5 | **Eseguire** prove di sincronizzazione bidirezionale e misurare il replication lag in condizioni di carico | 1 settimana | dipende da 3.4 |

---

## Milestone 4 — Deploy applicativo, test e cutover graduale
**Durata complessiva stimata: ~6 settimane**

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 4.1 \* | **Distribuire** le applicazioni sull'ambiente AWS target (EC2/ECS/EKS/Lambda secondo la classificazione 6R) | 2,5 settimane | dipende da 2.2 e 3.2 |
| 4.2 \* | **Testare** funzionalità, performance, sicurezza e disaster recovery in ambiente AWS isolato | 2 settimane | dipende da 4.1 |
| 4.3 \* | **Configurare** il routing di cutover graduale (Route 53 weighted/latency, blue-green o canary deployment) | 1 settimana | dipende da 4.2 |
| 4.4 \* | **Spostare** progressivamente il traffico produttivo (es. 5% → 25% → 50% → 100%) con monitoraggio costante | 1,5 settimane | dipende da 4.3 e 3.4 |
| 4.5 | **Eseguire** test di rollback reale durante il cutover parziale per validare la reversibilità | 0,5 settimane | dipende da 4.3 |

---

## Milestone 5 — Stabilizzazione, decommissioning e ottimizzazione
**Durata complessiva stimata: ~4 settimane**

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 5.1 \* | **Promuovere** AWS come ambiente primario e completare lo switch del 100% del traffico | 0,5 settimane | dipende da 4.4 |
| 5.2 | **Monitorare** stabilità, SLA e comportamento applicativo in produzione (periodo di hypercare) | 2 settimane | dipende da 5.1 |
| 5.3 | **Disattivare** la replica DMS e decommissionare i server on-premise in modo controllato | 1 settimana | dipende da 5.2 |
| 5.4 | **Ottimizzare** costi e performance (right-sizing, autoscaling, Savings Plans, Reserved Instances) | 1,5 settimane | dipende da 5.2 |
| 5.5 | **Documentare** runbook operativi, architettura finale e formare i team interni | 1 settimana | dipende da 5.2 |

---

## Percorso critico (riepilogo)

Il percorso critico — la catena di task bloccanti che determina la durata minima del progetto — è il seguente:

**1.1 \* → 1.2 \* → 1.4 \* → 2.1 \* → 3.1 \* → 3.2 \* → 3.4 \* → 4.4 \***

con il ramo parallelo **2.2 \* → 4.1 \* → 4.2 \* → 4.3 \* → 4.4 \*** che converge sul cutover, fino a **5.1 \***.

In sintesi i punti di blocco da presidiare con priorità assoluta sono:

1. **Assessment e classificazione iniziale** (1.1, 1.2): senza dati corretti tutto il resto rischia di essere mal dimensionato.
2. **Connettività ibrida** (2.1): abilita sia la replica dati sia il cutover graduale.
3. **Replica dati continua e verifica integrità** (3.1, 3.2, 3.4): è la chiave per garantire lo **zero downtime**; il traffico può essere spostato solo a dati allineati.
4. **Deploy + test + routing di cutover** (4.1, 4.2, 4.3): pipeline parallela che deve essere pronta prima dello switch del traffico.
5. **Cutover graduale del traffico** (4.4): il momento più delicato, da eseguire in modalità canary/blue-green con rollback sempre disponibile.

---

### Durata totale stimata
**~23-26 settimane (circa 5,5-6 mesi)**, considerando le sovrapposizioni tra rami paralleli (es. preparazione applicativa di M2/M4 in parallelo alla migrazione dati di M3).

### Note chiave per garantire lo zero downtime
- **Mai un "big bang"**: la transizione avviene sempre con doppio ambiente attivo e spostamento incrementale del traffico.
- **Replica CDC sempre attiva** fino al cutover completo, per minimizzare il replication lag e consentire un fallback istantaneo.
- **Rollback testato realmente** (task 4.5) e non solo documentato.
- **Hypercare** (5.2) prima di qualsiasi decommissioning: i server on-premise restano accesi finché AWS non è dimostrabilmente stabile.
- **Feature flag / sessioni sticky** per evitare interruzioni utente durante lo shift del traffico.
