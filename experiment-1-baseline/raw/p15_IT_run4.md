# Migrazione infrastruttura On-Premise → AWS (Zero Downtime)

Di seguito il progetto suddiviso in 5 milestone cronologiche. I task contrassegnati con asterisco (*) appartengono al **percorso critico**: un loro ritardo sposta direttamente la data di fine progetto.

**Durata complessiva stimata sul percorso critico: ~26-30 settimane** (assumendo un team dedicato di ~5-7 persone tra Cloud Engineer, DevOps, DBA, QA e PM).

---

## Milestone 1 — Assessment & Pianificazione (Settimane 1-5)
Obiettivo: conoscere lo stato attuale, definire la strategia di migrazione e il modello target su AWS.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 1.1 | * **Inventariare** l'intero parco applicativo, le dipendenze, i flussi dati e i requisiti di SLA/uptime | 2 sett. | — |
| 1.2 | * **Analizzare** le performance baseline (CPU, RAM, IOPS, traffico, picchi) per dimensionare le risorse cloud | 1,5 sett. | dopo 1.1 |
| 1.3 | * **Definire** la strategia di migrazione per ciascun workload (6R: Rehost, Replatform, Refactor, ecc.) | 1 sett. | dopo 1.2 |
| 1.4 | **Stimare** i costi cloud (TCO) e ottenere l'approvazione del budget | 1 sett. | dopo 1.3 |
| 1.5 | * **Progettare** l'architettura target AWS (VPC, subnet, account, regioni/AZ, modello di rete e sicurezza) | 1,5 sett. | dopo 1.3 |

**Durata milestone (critica): ~6 settimane** (alcuni task in parallelo).

---

## Milestone 2 — Fondamenta Cloud & Connettività (Settimane 6-11)
Obiettivo: costruire la landing zone AWS sicura e collegarla in modo affidabile all'on-premise.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 2.1 | * **Implementare** la landing zone (account, IAM, Organizations, guardrail, logging) tramite IaC (Terraform/CloudFormation) | 2 sett. | dopo 1.5 |
| 2.2 | * **Configurare** la connettività ibrida (Direct Connect e/o Site-to-Site VPN) tra on-premise e AWS | 2 sett. | dopo 2.1 |
| 2.3 | **Definire** baseline di sicurezza e compliance (Security Groups, NACL, KMS, GuardDuty, WAF) | 1,5 sett. | dopo 2.1 |
| 2.4 | **Predisporre** la pipeline CI/CD e gli ambienti (dev/staging) su AWS | 1,5 sett. | dopo 2.1 |
| 2.5 | * **Testare** latenza e affidabilità del collegamento ibrido sotto carico simulato | 1 sett. | dopo 2.2 |

**Durata milestone (critica): ~5 settimane.**

---

## Milestone 3 — Migrazione Dati & Replica (Settimane 12-18)
Obiettivo: portare e mantenere sincronizzati i dati, abilitando il cutover senza perdita né downtime. È la fase più delicata per l'obiettivo zero downtime.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 3.1 | * **Impostare** la replica continua del database (AWS DMS / replica nativa) in modalità ongoing | 2 sett. | dopo 2.5 |
| 3.2 | * **Validare** l'integrità e la consistenza dei dati replicati (confronto sorgente/destinazione) | 1,5 sett. | dopo 3.1 |
| 3.3 | **Migrare** lo storage statico e gli oggetti (file, asset) verso S3/EFS con sincronizzazione incrementale | 1,5 sett. | dopo 2.5 |
| 3.4 | **Configurare** backup, snapshot automatici e strategia di disaster recovery in AWS | 1 sett. | dopo 3.1 |
| 3.5 | * **Misurare** il lag di replica e confermare RPO/RTO compatibili con lo zero downtime | 1 sett. | dopo 3.2 |

**Durata milestone (critica): ~5,5 settimane.**

---

## Milestone 4 — Deploy Applicativo & Collaudo (Settimane 19-24)
Obiettivo: avere lo stack applicativo funzionante su AWS, validato e pronto a ricevere traffico.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 4.1 | * **Distribuire** le applicazioni sull'ambiente AWS (EC2/ECS/EKS) tramite IaC e pipeline | 2 sett. | dopo 3.5 |
| 4.2 | * **Eseguire** test funzionali, di integrazione e di regressione end-to-end sull'ambiente cloud | 2 sett. | dopo 4.1 |
| 4.3 | * **Effettuare** load test e performance test confrontando i risultati con la baseline on-premise | 1,5 sett. | dopo 4.2 |
| 4.4 | **Configurare** auto-scaling, load balancer (ALB/NLB) e health check | 1 sett. | dopo 4.1 |
| 4.5 | **Predisporre** monitoraggio e alerting (CloudWatch, dashboard, tracing) | 1 sett. | dopo 4.1 |

**Durata milestone (critica): ~5,5 settimane.**

---

## Milestone 5 — Cutover Zero-Downtime & Decommissioning (Settimane 25-30)
Obiettivo: spostare il traffico in produzione senza interruzioni, stabilizzare e dismettere l'on-premise.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 5.1 | * **Definire** il piano di cutover dettagliato e il piano di rollback, con criteri go/no-go | 1 sett. | dopo 4.3 |
| 5.2 | * **Eseguire** il cutover graduale del traffico con strategia blue/green o canary via DNS weighted routing (Route 53) | 1 sett. | dopo 5.1 |
| 5.3 | * **Monitorare** intensivamente (hypercare) errori, latenza e integrità dati nelle prime ore/giorni | 1,5 sett. | dopo 5.2 |
| 5.4 | **Promuovere** AWS a sistema primario e disattivare la replica inversa una volta confermata la stabilità | 0,5 sett. | dopo 5.3 |
| 5.5 | **Dismettere** l'infrastruttura on-premise e aggiornare documentazione/runbook | 1 sett. | dopo 5.4 |

**Durata milestone (critica): ~4 settimane.**

---

## Percorso Critico (riepilogo)
1.1 → 1.2 → 1.3 → 1.5 → 2.1 → 2.2 → 2.5 → 3.1 → 3.2 → 3.5 → 4.1 → 4.2 → 4.3 → 5.1 → 5.2 → 5.3

Questi task determinano la durata minima del progetto: ogni loro slittamento ritarda direttamente il go-live.

## Note chiave per garantire lo Zero Downtime
- **Replica continua + cutover graduale**: il segreto è mantenere on-premise e AWS sincronizzati (Milestone 3) e spostare il traffico in modo progressivo con DNS weighted/canary (5.2), così da poter tornare indietro istantaneamente.
- **Rollback sempre pronto**: il piano di rollback (5.1) deve essere testato, non solo scritto.
- **Replica bidirezionale durante il cutover**: mantenere la possibilità di replica inversa finché AWS non è confermato stabile (5.4) evita perdita dati in caso di rientro.
- **Hypercare (5.3)**: prevedere finestra di presidio rinforzato post-migrazione.
- **Buffer**: aggiungere ~15-20% di margine sul percorso critico per imprevisti (connettività ibrida e validazione dati sono i rischi maggiori).
