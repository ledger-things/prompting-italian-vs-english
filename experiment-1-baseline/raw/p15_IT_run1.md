# Migrazione infrastruttura on-premise → AWS (zero downtime)

Di seguito il progetto suddiviso in 5 milestone cronologiche. Per ogni task: verbo all'infinito, stima di durata realistica e dipendenza esplicita dal task precedente. I task sul **percorso critico** (bloccanti) sono segnati con un asterisco `*`.

> Legenda: `*` = task bloccante sul percorso critico · `gg` = giorni lavorativi · `sett.` = settimane.

---

## Milestone 1 — Assessment & Discovery (≈ 3-4 settimane)

Obiettivo: avere una fotografia completa di cosa migrare, con quali vincoli e a quale costo.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 1.1 | *Inventariare applicazioni, servizi, database, job batch e relative interdipendenze | 1 sett. | — (start) |
| 1.2 | *Mappare i flussi dati, le integrazioni esterne e i requisiti di latenza/SLA | 4-5 gg | dipende da 1.1 |
| 1.3 | Misurare baseline di performance, traffico e finestre di carico (picchi) | 4-5 gg | dipende da 1.1 (parallelo a 1.2) |
| 1.4 | Censire vincoli normativi, di compliance e di residenza dei dati | 3 gg | dipende da 1.1 |
| 1.5 | *Definire strategia di migrazione per ciascun workload (6R: rehost, replatform, refactor, ecc.) e stima TCO | 1 sett. | dipende da 1.2, 1.3, 1.4 |

**Deliverable**: catalogo asset, matrice delle dipendenze, business case e strategia per workload.

---

## Milestone 2 — Fondamenta Cloud (Landing Zone) (≈ 4-5 settimane)

Obiettivo: ambiente AWS sicuro, governato e pronto a ospitare i carichi.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 2.1 | *Progettare la landing zone (account multi-account, organizzazioni, VPC, subnetting, routing) | 1 sett. | dipende da 1.5 |
| 2.2 | *Implementare IAM, policy, SSO, guardrail di sicurezza e encryption (KMS) | 1 sett. | dipende da 2.1 |
| 2.3 | *Stabilire la connettività ibrida on-prem ↔ AWS (Direct Connect o VPN site-to-site) | 1-2 sett. | dipende da 2.1 |
| 2.4 | Configurare logging, monitoring e alerting centralizzati (CloudWatch, CloudTrail) | 4 gg | dipende da 2.2 |
| 2.5 | *Codificare l'infrastruttura come IaC (Terraform/CloudFormation) e pipeline CI/CD | 1 sett. | dipende da 2.2, 2.3 |

**Deliverable**: landing zone funzionante, link ibrido stabile e testato, IaC versionato.

> Nota: 2.3 (connettività ibrida) ha spesso lead time esterno (provisioning Direct Connect): avviare la richiesta in anticipo, già durante la Milestone 1, per non ritardare il percorso critico.

---

## Milestone 3 — Pilot & Replica Dati (≈ 4-6 settimane)

Obiettivo: validare l'approccio su un workload non critico e predisporre la replica continua dei dati (chiave per lo zero downtime).

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 3.1 | *Migrare un'applicazione pilota a basso rischio (proof of concept end-to-end) | 1-2 sett. | dipende da 2.5 |
| 3.2 | *Impostare la replica continua dei database (AWS DMS in modalità CDC) verso AWS | 1 sett. | dipende da 2.5 |
| 3.3 | Validare funzionalità, performance e sicurezza del pilota rispetto alla baseline | 1 sett. | dipende da 3.1 |
| 3.4 | *Definire e provare il runbook di cutover e il piano di rollback | 1 sett. | dipende da 3.1, 3.2 |
| 3.5 | Affinare automazioni IaC/CI-CD sulla base delle lezioni del pilota | 4 gg | dipende da 3.3 |

**Deliverable**: pilota in produzione, replica dati CDC attiva, runbook di cutover/rollback collaudato.

---

## Milestone 4 — Migrazione a Ondate & Cutover (≈ 6-10 settimane)

Obiettivo: spostare i workload di produzione in ondate, mantenendo i clienti sempre operativi.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 4.1 | *Raggruppare i workload in ondate per dipendenza e rischio crescente | 3 gg | dipende da 3.4 |
| 4.2 | *Replicare dati e deployare ogni ondata in AWS, eseguendo cutover graduali (DNS weighted / blue-green) | 2-3 sett./ondata | dipende da 4.1 |
| 4.3 | *Tenere i sistemi in esecuzione in parallelo (sync bidirezionale) e verificare la coerenza dei dati | continuo durante 4.2 | dipende da 4.2 |
| 4.4 | Monitorare SLA, errori e latenza in tempo reale durante ogni cutover | continuo | dipende da 4.2 |
| 4.5 | *Eseguire il cutover finale del DNS e dismettere il routing verso on-prem per ogni ondata | 1-2 gg/ondata | dipende da 4.3, 4.4 |

**Deliverable**: tutti i workload di produzione serviti da AWS, zero downtime documentato per ondata.

> Lo zero downtime si ottiene con: replica CDC + esecuzione in parallelo (4.3) + spostamento incrementale del traffico via DNS pesato o blue/green (4.2) e rollback immediato disponibile (3.4). Il traffico viene migrato a piccole percentuali, con possibilità di tornare indietro in qualsiasi momento.

---

## Milestone 5 — Stabilizzazione, Ottimizzazione & Decommissioning (≈ 3-4 settimane)

Obiettivo: consolidare l'ambiente, ottimizzare costi/performance e spegnere l'on-premise in sicurezza.

| # | Task | Durata | Dipendenza |
|---|------|--------|------------|
| 5.1 | *Stabilizzare il monitoraggio in produzione e chiudere i ticket post-migrazione | 1 sett. | dipende da 4.5 |
| 5.2 | Ottimizzare costi (right-sizing, Savings Plans, autoscaling) e performance | 1 sett. | dipende da 5.1 |
| 5.3 | Validare backup, disaster recovery e test di ripristino su AWS | 4-5 gg | dipende da 5.1 |
| 5.4 | *Decommissionare i server on-premise dopo periodo di osservazione (hypercare) | 1 sett. | dipende da 5.1, 5.3 |
| 5.5 | Documentare l'architettura finale e formare i team operativi (handover) | 4 gg | dipende da 5.1 |

**Deliverable**: ambiente cloud ottimizzato, DR validato, on-premise dismesso, documentazione e team operativi.

---

## Percorso critico (catena dei task bloccanti)

```
1.1* → 1.2* → 1.5* → 2.1* → 2.2* → 2.3* → 2.5* → 3.1* → 3.4* → 4.1* → 4.2* → 4.3* → 4.5* → 5.1* → 5.4*
```

(3.2* alimenta 3.4* in parallelo a 3.1*; va avviato presto perché abilita la replica continua.)

### Note sul percorso critico
- **Collo di bottiglia più rischioso**: 2.3 (connettività ibrida) per i lead time esterni — anticipare la richiesta in Milestone 1.
- **Cuore dello zero downtime**: la catena 3.2 → 4.2 → 4.3 → 4.5 (replica CDC + parallelo + cutover incrementale). Qualunque ritardo qui sposta direttamente la data di fine.
- **Durata totale stimata**: ~20-29 settimane (≈ 5-7 mesi), fortemente dipendente dal numero di ondate in 4.2.

### Assunzioni
- Numero di ondate (4.2) stimato 2-4; ricalcolare la durata totale in base al conteggio reale.
- Si assume un team dedicato con competenze AWS già presenti (altrimenti aggiungere upskilling in Milestone 2).
- Le stime sono indicative e vanno tarate dopo l'assessment (Milestone 1), che riduce l'incertezza sulle milestone successive.
