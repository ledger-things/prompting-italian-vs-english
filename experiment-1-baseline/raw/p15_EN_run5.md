# Migrazione infrastruttura da on-premise a AWS con zero downtime

Di seguito la suddivisione del progetto in milestone e task. I task contrassegnati con asterisco (*) appartengono al **percorso critico**: un loro ritardo posticipa l'intero progetto.

---

## Milestone 1 — Assessment e progettazione dell'architettura target
*Durata complessiva stimata: ~4-5 settimane*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 1.1 | **Inventariare** l'intero parco applicativo, i server, i database, le integrazioni e le dipendenze on-premise (*) | 2 settimane | — |
| 1.2 | **Definire** i requisiti non funzionali: SLA, RTO/RPO, prestazioni, sicurezza e compliance | 1 settimana | dopo 1.1 |
| 1.3 | **Progettare** l'architettura target su AWS (VPC, subnet, account, networking, scelta dei servizi) (*) | 2 settimane | dopo 1.1, 1.2 |
| 1.4 | **Stimare** i costi cloud (TCO) e definire il modello di governance/FinOps | 1 settimana | dopo 1.3 |
| 1.5 | **Selezionare** la strategia di migrazione per ciascun workload (rehost, replatform, refactor) (*) | 1 settimana | dopo 1.3 |

---

## Milestone 2 — Predisposizione della landing zone e fondamenta cloud
*Durata complessiva stimata: ~4 settimane*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 2.1 | **Configurare** la landing zone AWS: account, IAM, Organizations, policy di sicurezza (*) | 2 settimane | dopo 1.3 |
| 2.2 | **Implementare** il networking ibrido tra on-premise e AWS (VPN/Direct Connect) (*) | 2 settimane | dopo 2.1 |
| 2.3 | **Definire** l'Infrastructure as Code (Terraform/CloudFormation) per ambienti riproducibili | 2 settimane | dopo 2.1 |
| 2.4 | **Impostare** logging, monitoring e alerting (CloudWatch, CloudTrail, dashboard) | 1 settimana | dopo 2.1 |
| 2.5 | **Configurare** la pipeline CI/CD per il deployment sul cloud | 1,5 settimane | dopo 2.3 |

---

## Milestone 3 — Migrazione dati e replica continua
*Durata complessiva stimata: ~5-6 settimane*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 3.1 | **Predisporre** i database target su AWS (RDS/Aurora) e gli schemi | 2 settimane | dopo 2.2, 2.3 |
| 3.2 | **Attivare** la replica continua dei dati on-premise verso AWS (es. AWS DMS in modalità CDC) (*) | 3 settimane | dopo 3.1 |
| 3.3 | **Migrare** i dati statici e gli oggetti su S3 (file, backup, asset) | 1,5 settimane | dopo 2.2 |
| 3.4 | **Verificare** integrità, coerenza e completezza dei dati replicati (*) | 1,5 settimane | dopo 3.2 |
| 3.5 | **Validare** prestazioni e tuning dei database in cloud | 1 settimana | dopo 3.4 |

---

## Milestone 4 — Deploy applicativo, test e strategia di cutover zero-downtime
*Durata complessiva stimata: ~5-6 settimane*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 4.1 | **Distribuire** le applicazioni nell'ambiente AWS in parallelo all'on-premise | 2,5 settimane | dopo 3.1, 2.5 |
| 4.2 | **Eseguire** test funzionali, di integrazione, di carico e di sicurezza in cloud (*) | 2 settimane | dopo 4.1, 3.4 |
| 4.3 | **Progettare** la strategia di cutover zero-downtime (blue/green o canary con routing DNS/Route 53) (*) | 1,5 settimane | dopo 4.2 |
| 4.4 | **Definire** e provare il piano di rollback e i criteri di go/no-go | 1 settimana | dopo 4.3 |
| 4.5 | **Effettuare** un dry-run completo del cutover in ambiente di staging (*) | 1 settimana | dopo 4.3, 4.4 |

---

## Milestone 5 — Cutover in produzione, hyper-care e dismissione on-premise
*Durata complessiva stimata: ~4-5 settimane*

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 5.1 | **Eseguire** il switch del traffico verso AWS in modo progressivo (canary/blue-green), mantenendo la replica attiva (*) | 1 settimana | dopo 4.5, 3.5 |
| 5.2 | **Monitorare** in tempo reale prestazioni, errori ed esperienza utente durante e dopo il cutover (*) | 1,5 settimane | dopo 5.1 |
| 5.3 | **Stabilizzare** l'ambiente in fase di hyper-care e risolvere le anomalie | 2 settimane | dopo 5.2 |
| 5.4 | **Ottimizzare** costi, scalabilità e configurazioni post-migrazione | 1,5 settimane | dopo 5.3 |
| 5.5 | **Dismettere** l'infrastruttura on-premise dopo il periodo di validazione e archiviare i backup | 1 settimana | dopo 5.3 |

---

## Percorso critico (catena dei task bloccanti)

1.1* → 1.3* → 1.5* / 2.1* → 2.2* → 3.2* → 3.4* → 4.2* → 4.3* → 4.5* → 5.1* → 5.2*

**Durata stimata del percorso critico: ~22-26 settimane (circa 5-6 mesi).**

### Note chiave per garantire lo zero downtime
- La **replica continua dei dati** (3.2) deve restare attiva fino al completamento del cutover, così l'ambiente cloud è sempre allineato.
- Il **cutover progressivo** (blue/green o canary, 5.1) tramite Route 53 consente di spostare il traffico gradualmente e di tornare indietro istantaneamente in caso di problemi.
- Il **piano di rollback** (4.4) e il **dry-run** (4.5) sono prerequisiti irrinunciabili prima di toccare la produzione.
- La **dismissione on-premise** (5.5) avviene solo dopo un periodo di hyper-care superato con successo, per non eliminare il fallback troppo presto.
