# Migrazione Infrastruttura Applicativa: On-Premise → AWS (Zero Downtime)

Di seguito la scomposizione del progetto in milestone e task operativi, in ordine cronologico. I task contrassegnati con asterisco (*) appartengono al **percorso critico**: un ritardo su di essi sposta direttamente la data di completamento del progetto.

---

## Milestone 1 — Assessment e Pianificazione (Discovery)
*Durata stimata: ~4 settimane*

Obiettivo: conoscere a fondo lo stato attuale e definire la strategia di migrazione prima di toccare qualsiasi sistema.

- **Definire** l'inventario completo di applicazioni, server, database e dipendenze on-premise. — *2 settimane* — Nessuna dipendenza. **\***
- **Analizzare** i pattern di traffico, i carichi e i requisiti di performance/SLA di ciascun servizio. — *1 settimana* — Dipende da "Definire l'inventario".
- **Selezionare** la strategia di migrazione per ogni applicazione (rehost, replatform, refactor — le "6 R"). — *1 settimana* — Dipende da "Analizzare i pattern di traffico". **\***
- **Stimare** i costi AWS e definire il business case (TCO, budget, dimensionamento risorse). — *3 giorni* — Dipende da "Selezionare la strategia di migrazione".
- **Identificare** i requisiti di compliance, sicurezza e data residency. — *4 giorni* — In parallelo con "Definire l'inventario".

---

## Milestone 2 — Setup della Landing Zone AWS
*Durata stimata: ~3 settimane*

Obiettivo: costruire le fondamenta cloud (rete, identità, sicurezza) su cui poggeranno tutti i workload.

- **Configurare** l'organizzazione AWS, gli account multipli e le policy di governance (AWS Organizations, SCP). — *1 settimana* — Dipende da Milestone 1 completata. **\***
- **Progettare** e implementare la topologia di rete (VPC, subnet, routing, peering/Transit Gateway). — *1,5 settimane* — Dipende da "Configurare l'organizzazione AWS". **\***
- **Stabilire** la connettività ibrida tra on-premise e AWS (VPN o Direct Connect). — *2 settimane (incl. lead time provider)* — Dipende da "Progettare la topologia di rete". **\***
- **Implementare** il modello IAM, la gestione segreti e i controlli di sicurezza baseline (KMS, Security Hub, GuardDuty). — *1 settimana* — In parallelo con la connettività ibrida.
- **Configurare** logging, monitoring e alerting centralizzati (CloudWatch, CloudTrail). — *4 giorni* — Dipende da "Configurare l'organizzazione AWS".

---

## Milestone 3 — Preparazione e Replica Dati
*Durata stimata: ~4 settimane*

Obiettivo: portare i dati nel cloud e mantenerli sincronizzati, prerequisito chiave per lo zero downtime.

- **Preparare** gli ambienti target AWS (compute, storage, servizi gestiti come RDS/EKS/S3). — *2 settimane* — Dipende da Milestone 2. **\***
- **Impostare** la replica continua dei database verso AWS (es. AWS DMS / DataSync in modalità ongoing replication). — *1,5 settimane* — Dipende da "Preparare gli ambienti target" e dalla connettività ibrida. **\***
- **Validare** l'integrità e la coerenza dei dati replicati tra source e target. — *1 settimana* — Dipende da "Impostare la replica continua". **\***
- **Migrare** gli artefatti applicativi e configurare le pipeline CI/CD verso AWS. — *1 settimana* — In parallelo con la replica dati.
- **Testare** il failover e la latenza di replica per garantire un cutover sicuro. — *4 giorni* — Dipende da "Validare l'integrità dei dati".

---

## Milestone 4 — Migrazione, Test e Cutover Zero-Downtime
*Durata stimata: ~5 settimane*

Obiettivo: spostare il traffico produttivo su AWS in modo graduale e reversibile, senza interruzioni per i clienti.

- **Distribuire** le applicazioni nell'ambiente AWS in parallelo all'on-premise (architettura "live-live"). — *1,5 settimane* — Dipende da Milestone 3. **\***
- **Eseguire** test end-to-end, di carico, di sicurezza e UAT sull'ambiente AWS. — *1,5 settimane* — Dipende da "Distribuire le applicazioni". **\***
- **Configurare** il routing graduale del traffico (DNS weighted routing / blue-green / canary con Route 53). — *3 giorni* — Dipende da "Eseguire i test end-to-end". **\***
- **Eseguire** il cutover progressivo spostando il traffico da on-premise a AWS, con piano di rollback pronto. — *1 settimana* — Dipende da "Configurare il routing graduale". **\***
- **Monitorare** post-cutover stabilità, performance e costi, mantenendo l'on-premise come fallback temporaneo. — *5 giorni* — Dipende da "Eseguire il cutover progressivo". **\***

---

## Milestone 5 — Ottimizzazione e Decommissioning
*Durata stimata: ~3 settimane*

Obiettivo: consolidare la migrazione, ottimizzare e dismettere in sicurezza l'infrastruttura legacy.

- **Ottimizzare** costi e performance (right-sizing, auto-scaling, Savings Plans/Reserved Instances). — *1 settimana* — Dipende da Milestone 4.
- **Implementare** strategia di backup, disaster recovery e business continuity su AWS. — *1 settimana* — In parallelo con l'ottimizzazione.
- **Aggiornare** la documentazione e formare i team operativi (runbook, ownership, on-call). — *1 settimana* — Dipende da "Ottimizzare costi e performance".
- **Decommissionare** i server on-premise dopo il periodo di stabilizzazione concordato. — *3 giorni* — Dipende da "Monitorare post-cutover" e dalla conferma di stabilità. **\***
- **Condurre** una retrospettiva di progetto e formalizzare la chiusura. — *2 giorni* — Dipende da "Decommissionare i server on-premise".

---

## Percorso Critico (riepilogo)

Il percorso critico attraversa la catena di dipendenze che determina la durata minima del progetto:

1. Definire l'inventario completo →
2. Selezionare la strategia di migrazione →
3. Configurare l'organizzazione AWS →
4. Progettare la topologia di rete →
5. Stabilire la connettività ibrida →
6. Preparare gli ambienti target →
7. Impostare la replica continua dei dati →
8. Validare l'integrità dei dati →
9. Distribuire le applicazioni in parallelo →
10. Eseguire i test end-to-end →
11. Configurare il routing graduale →
12. Eseguire il cutover progressivo →
13. Monitorare post-cutover →
14. Decommissionare i server on-premise.

**Durata complessiva stimata: ~19 settimane (≈ 4,5 mesi)**, assumendo l'esecuzione in parallelo dei task non critici.

---

### Note chiave per lo Zero Downtime
- La **connettività ibrida** ha un lead time esterno (provider Direct Connect): avviarne la richiesta il prima possibile riduce il rischio sul percorso critico.
- Lo zero downtime si ottiene grazie alla combinazione di **replica continua dei dati** + **architettura live-live** + **cutover progressivo basato su DNS/canary**, mai con un "big bang".
- Mantenere l'on-premise come **fallback** fino alla stabilizzazione è ciò che rende reversibile il cutover; il decommissioning va eseguito solo dopo la conferma definitiva.
