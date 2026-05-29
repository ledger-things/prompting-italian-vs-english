# Migrazione infrastruttura da on-premise ad AWS con zero downtime

Di seguito il progetto suddiviso in milestone cronologiche con i relativi task. I task contrassegnati con **\*** sono bloccanti e fanno parte del **percorso critico** (critical path). Le durate sono stime realistiche basate su un team dedicato di medie dimensioni; vanno ricalibrate in base alla complessità reale dell'inventario applicativo.

---

## Milestone 1 — Discovery, assessment e progettazione (Settimane 1-5)

Obiettivo: conoscere a fondo lo stato attuale e definire l'architettura target.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 1.1 | **\*** Inventariare tutte le applicazioni, i server, i database, le dipendenze e i flussi di traffico on-premise | 2 settimane | — |
| 1.2 | Mappare le dipendenze tra servizi e classificare i carichi per criticità e tolleranza al downtime | 1 settimana | dopo 1.1 |
| 1.3 | **\*** Definire l'architettura target su AWS (VPC, subnet, account, networking ibrido, scelta servizi managed vs EC2) | 1,5 settimane | dopo 1.2 |
| 1.4 | Definire la strategia di migrazione per ogni applicazione (rehost / replatform / refactor — le "6 R") | 1 settimana | dopo 1.3 |
| 1.5 | **\*** Stimare costi (TCO), definire budget, KPI di zero downtime e criteri di rollback | 1 settimana | dopo 1.4 |

---

## Milestone 2 — Landing zone e fondamenta cloud (Settimane 6-10)

Obiettivo: predisporre l'ambiente AWS sicuro, governato e connesso all'on-premise.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 2.1 | **\*** Creare la landing zone AWS (organizzazione account, IAM, guardrail di sicurezza, logging, billing) | 1,5 settimane | dopo 1.3 |
| 2.2 | **\*** Stabilire la connettività ibrida sicura tra data center e AWS (Direct Connect e/o VPN site-to-site) | 1,5 settimane | dopo 2.1 |
| 2.3 | Implementare l'Infrastructure as Code (Terraform/CloudFormation) per ambienti riproducibili | 2 settimane | dopo 2.1 |
| 2.4 | Configurare networking, security group, DNS (Route 53) e gestione segreti/certificati | 1 settimana | dopo 2.2 |
| 2.5 | Predisporre monitoring, alerting e log centralizzati (CloudWatch e/o stack osservabilità) | 1 settimana | dopo 2.3 |

---

## Milestone 3 — Migrazione dati e pilot a basso rischio (Settimane 11-17)

Obiettivo: validare l'approccio su carichi non critici e impostare la replica continua dei dati.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 3.1 | **\*** Impostare la replica continua dei database verso AWS (es. AWS DMS in modalità CDC) | 2 settimane | dopo 2.4 |
| 3.2 | Migrare una o più applicazioni pilota non critiche (rehost via AWS MGN) | 2 settimane | dopo 2.5 |
| 3.3 | **\*** Eseguire test funzionali, di carico e di failover sul pilot e validare l'integrità dei dati | 1,5 settimane | dopo 3.1, 3.2 |
| 3.4 | Predisporre pipeline CI/CD e automazione dei deploy per gli ambienti cloud | 1,5 settimane | dopo 3.2 |
| 3.5 | **\*** Validare e documentare il runbook di cutover e la procedura di rollback sul pilot | 1 settimana | dopo 3.3 |

---

## Milestone 4 — Migrazione progressiva con zero downtime (Settimane 18-28)

Obiettivo: spostare i carichi di produzione senza interruzione, sfruttando deployment graduali.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 4.1 | **\*** Configurare il routing graduale del traffico (DNS pesato in Route 53 / load balancer / strategia blue-green o canary) | 1,5 settimane | dopo 3.5 |
| 4.2 | **\*** Migrare le applicazioni in ondate (wave) per criticità crescente, mantenendo l'ambiente ibrido attivo in parallelo | 5 settimane | dopo 4.1 |
| 4.3 | **\*** Eseguire il cutover dei database (sincronizzazione finale e switch del master) con finestra di replica a zero perdita | 2 settimane | dopo 4.2 |
| 4.4 | Monitorare in tempo reale metriche, errori e performance dopo ogni ondata; correggere e ottimizzare | in parallelo a 4.2 | dopo 4.2 (inizio) |
| 4.5 | **\*** Verificare i KPI di zero downtime e ottenere il sign-off di business per ogni ondata | 1,5 settimane | dopo 4.3 |

---

## Milestone 5 — Stabilizzazione, ottimizzazione e dismissione (Settimane 29-34)

Obiettivo: consolidare l'ambiente cloud, ottimizzare costi/performance e spegnere l'on-premise.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 5.1 | Ottimizzare costi e prestazioni (right-sizing, auto scaling, Savings Plan/Reserved Instances) | 2 settimane | dopo 4.5 |
| 5.2 | **\*** Validare la disaster recovery, i backup e il piano di business continuity in cloud | 1,5 settimane | dopo 4.5 |
| 5.3 | Formare i team operativi (run/ops) e trasferire le competenze sull'ambiente AWS | 1 settimana | dopo 5.1 |
| 5.4 | **\*** Decommissionare i server on-premise e chiudere la connettività ibrida dopo periodo di osservazione | 1 settimana | dopo 5.2 |
| 5.5 | Eseguire la retrospettiva del progetto e consolidare la documentazione finale | 1 settimana | dopo 5.3, 5.4 |

---

## Percorso critico (Critical Path)

La sequenza di task bloccanti che determina la durata minima del progetto è:

**1.1 → 1.3 → 1.5 → 2.1 → 2.2 → 3.1 → 3.3 → 3.5 → 4.1 → 4.2 → 4.3 → 4.5 → 5.2 → 5.4**

Durata complessiva stimata del percorso critico: **circa 30-34 settimane (~7,5-8,5 mesi)**.

### Note chiave per garantire lo zero downtime
- **Ambiente ibrido sempre attivo**: on-premise e AWS devono coesistere durante tutta la Milestone 4; nessun sistema viene spento prima della validazione completa (5.4).
- **Replica dati continua (CDC)**: il task 3.1 è il fattore abilitante più rischioso; un ritardo qui propaga su tutto il cutover.
- **Cutover reversibile**: ogni ondata (4.2) deve avere un runbook di rollback testato (3.5) prima di toccare la produzione.
- **Switch tramite traffico pesato**: il routing graduale (4.1) consente di spostare percentuali crescenti di utenti e tornare indietro istantaneamente in caso di anomalie.
