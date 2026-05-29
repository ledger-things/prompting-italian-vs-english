# Migrazione infrastruttura da on-premise ad AWS (zero downtime)

Di seguito il progetto suddiviso in 5 milestone cronologiche. Per ogni task: verbo all'infinito, stima di durata realistica e dipendenza esplicita. I task bloccanti sul **percorso critico** sono marcati con un asterisco (*).

Nota di lettura: le durate presuppongono un team dedicato (cloud architect, 2-3 DevOps/SRE, 1-2 sviluppatori applicativi, 1 DBA). Le stime in giorni sono "giorni lavorativi"; molte attività di assessment e remediation possono parallelizzarsi.

---

## Milestone 1 - Assessment e fondamenta cloud
Obiettivo: conoscere lo stato attuale e predisporre il terreno AWS prima di toccare qualunque workload.

- **Mappare l'inventario applicativo e le dipendenze*** - Censire applicazioni, servizi, database, integrazioni esterne, flussi di traffico e job batch on-premise. Durata: 10 gg lavorativi. Dipendenza: nessuna (task iniziale).
- **Definire i requisiti di disponibilità, RTO/RPO e i SLA per zero downtime*** - Stabilire i target di continuità per ogni servizio e le soglie di tolleranza accettabili. Durata: 4 gg. Dipendenza: dipende da "Mappare l'inventario".
- **Progettare la landing zone AWS (account, rete, IAM, sicurezza)*** - Definire struttura multi-account/Organizations, VPC, subnet, security group, baseline IAM e policy di sicurezza. Durata: 8 gg. Dipendenza: dipende da "Definire i requisiti di disponibilità".
- **Selezionare la strategia di migrazione per workload (6R)** - Classificare ogni applicazione tra rehost, replatform, refactor, ecc. e produrre il piano di wave. Durata: 6 gg. Dipendenza: dipende da "Mappare l'inventario" (parallelizzabile con la progettazione della landing zone).
- **Stimare costi target e definire il budget di migrazione** - Modellare costi AWS a regime e una tantum, confrontandoli con la spesa on-premise. Durata: 4 gg. Dipendenza: dipende da "Selezionare la strategia di migrazione".

Durata milestone: ~4-5 settimane.

---

## Milestone 2 - Provisioning della piattaforma e connettività ibrida
Obiettivo: costruire l'ambiente AWS e collegarlo in modo affidabile al datacenter on-premise, condizione abilitante per la sincronizzazione live.

- **Implementare la landing zone con Infrastructure as Code*** - Creare account, VPC, IAM, logging e guardrail tramite Terraform/CloudFormation in modo riproducibile. Durata: 10 gg. Dipendenza: dipende da "Progettare la landing zone AWS".
- **Stabilire la connettività ibrida (Direct Connect / VPN, DNS)*** - Configurare il collegamento di rete privato e a bassa latenza tra on-premise e AWS, con risoluzione DNS condivisa. Durata: 8 gg (incluso lead time provider per Direct Connect, da avviare presto). Dipendenza: dipende da "Implementare la landing zone con IaC".
- **Configurare pipeline CI/CD e gestione dei segreti** - Predisporre build/deploy automatizzati verso AWS e un vault per credenziali e configurazioni. Durata: 6 gg. Dipendenza: dipende da "Implementare la landing zone con IaC" (parallelizzabile con la connettività).
- **Impostare osservabilità e baseline di sicurezza** - Attivare CloudWatch/metriche/log centralizzati, alerting, GuardDuty/Config e gestione patch. Durata: 5 gg. Dipendenza: dipende da "Implementare la landing zone con IaC".

Durata milestone: ~3-4 settimane.

---

## Milestone 3 - Replica dati e migrazione di test (ambiente non produttivo)
Obiettivo: validare la migrazione su un ambiente clone prima di toccare la produzione, garantendo continuità dei dati.

- **Replicare i database verso AWS con sincronizzazione continua*** - Configurare replica/CDC (es. DMS) on-premise -> AWS mantenendo i dati allineati in near-real-time. Durata: 12 gg. Dipendenza: dipende da "Stabilire la connettività ibrida".
- **Distribuire le applicazioni nell'ambiente AWS di staging*** - Effettuare il deploy dei workload su EC2/ECS/EKS secondo la strategia 6R, in configurazione speculare alla produzione. Durata: 10 gg. Dipendenza: dipende da "Configurare pipeline CI/CD" e da "Replicare i database".
- **Eseguire test funzionali, di carico e di failover** - Verificare correttezza applicativa, performance sotto carico realistico e comportamento in caso di guasto. Durata: 8 gg. Dipendenza: dipende da "Distribuire le applicazioni in staging".
- **Validare integrità dati e riconciliazione*** - Confrontare dataset on-premise e AWS per garantire coerenza completa prima del cutover. Durata: 5 gg. Dipendenza: dipende da "Replicare i database" e da "Eseguire i test".
- **Definire e provare il runbook di cutover e rollback*** - Documentare ed eseguire prove (dry-run) della procedura di switch e del piano di rientro. Durata: 5 gg. Dipendenza: dipende da "Validare integrità dati".

Durata milestone: ~5-6 settimane.

---

## Milestone 4 - Cutover progressivo in produzione (zero downtime)
Obiettivo: spostare il traffico reale su AWS senza interruzioni percepibili, in modo graduale e reversibile.

- **Eseguire la sincronizzazione finale dei dati e congelare le modifiche di schema*** - Allineare gli ultimi delta e bloccare cambi strutturali per garantire coerenza al momento dello switch. Durata: 2 gg. Dipendenza: dipende da "Definire e provare il runbook di cutover".
- **Indirizzare il traffico con strategia canary/blue-green*** - Spostare progressivamente quote di utenti su AWS tramite DNS pesato/load balancer, monitorando metriche in tempo reale. Durata: 5 gg. Dipendenza: dipende da "Eseguire la sincronizzazione finale".
- **Monitorare KPI ed errori durante lo spostamento incrementale*** - Sorvegliare latenza, error rate e saturazione a ogni incremento di traffico, con soglie di rollback automatico. Durata: 5 gg (in sovrapposizione al canary). Dipendenza: dipende da "Indirizzare il traffico canary/blue-green".
- **Completare lo switch del 100% del traffico e dismettere i percorsi on-premise*** - Portare tutto il traffico su AWS e disattivare i path legacy una volta stabilizzato. Durata: 3 gg. Dipendenza: dipende da "Monitorare KPI ed errori".

Durata milestone: ~2 settimane (con finestre di osservazione tra gli step).

---

## Milestone 5 - Stabilizzazione, ottimizzazione e decommissioning
Obiettivo: consolidare l'ambiente, ottimizzare costi/performance e chiudere il legacy in sicurezza.

- **Mantenere on-premise in stato di standby/rollback per un periodo cuscinetto** - Conservare l'ambiente legacy pronto al rientro finché AWS non è dimostrabilmente stabile. Durata: 10 gg di presidio. Dipendenza: dipende da "Completare lo switch del 100% del traffico".
- **Ottimizzare costi, scaling e performance (auto scaling, right-sizing)** - Tarare istanze, policy di auto scaling, storage e reserved/savings plan in base ai dati reali. Durata: 8 gg. Dipendenza: dipende da "Completare lo switch del 100% del traffico".
- **Consolidare backup, disaster recovery e business continuity** - Validare strategie di backup, ripristino e DR cross-AZ/region nell'ecosistema AWS. Durata: 6 gg. Dipendenza: dipende da "Completare lo switch del 100% del traffico".
- **Decommissionare l'infrastruttura on-premise*** - Spegnere, archiviare e dismettere hardware/licenze on-premise dopo la finestra di sicurezza. Durata: 5 gg. Dipendenza: dipende da "Mantenere on-premise in standby".
- **Documentare l'architettura finale e formare i team operativi** - Aggiornare runbook, diagrammi e processi e formare SRE/supporto sulla nuova piattaforma. Durata: 5 gg. Dipendenza: parallelizzabile, dipende da "Completare lo switch del 100% del traffico".

Durata milestone: ~3-4 settimane.

---

## Percorso critico (task bloccanti, marcati con *)
La sequenza che determina la durata minima del progetto è:

1. Mappare l'inventario applicativo e le dipendenze*
2. Definire i requisiti di disponibilità, RTO/RPO e SLA*
3. Progettare la landing zone AWS*
4. Implementare la landing zone con IaC*
5. Stabilire la connettività ibrida*
6. Replicare i database con sincronizzazione continua*
7. Distribuire le applicazioni in staging*
8. Validare integrità dati e riconciliazione*
9. Definire e provare il runbook di cutover e rollback*
10. Eseguire la sincronizzazione finale dei dati*
11. Indirizzare il traffico canary/blue-green*
12. Monitorare KPI ed errori durante lo spostamento*
13. Completare lo switch del 100% del traffico*
14. Decommissionare l'infrastruttura on-premise*

Durata complessiva stimata sul percorso critico: ~17-21 settimane (4-5 mesi), assumendo team dedicato e senza blocchi esterni.

## Rischi chiave per il vincolo "zero downtime"
- Lead time di Direct Connect: avviarne la richiesta nella Milestone 1 per non bloccare la connettività ibrida.
- Replica dati e drift di schema: il congelamento delle modifiche durante il cutover è essenziale per la coerenza.
- Rollback testato: il runbook di rientro deve essere provato (dry-run) prima del cutover reale, non improvvisato.
- Finestra cuscinetto on-premise: non dismettere il legacy finché AWS non è stabile in produzione per un periodo concordato.
