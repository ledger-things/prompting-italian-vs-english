# Runbook di Migrazione: da Data Center On-Premise al Cloud

## Premessa e convenzioni

Questo runbook descrive la migrazione di un'applicazione web di produzione a tre livelli (web/front-end, application server, database relazionale) da un data center on-premise verso un provider cloud pubblico. Gli esempi di comando assumono un ambiente Linux, l'uso della CLI del cloud provider (indicata genericamente come `cloud`), Terraform per l'infrastruttura come codice, e PostgreSQL come database. Adattare i nomi di host, regioni, ID di risorsa e credenziali al proprio contesto.

**Convenzioni adottate:**

- I nomi tra parentesi angolari (`<...>`) sono segnaposto da sostituire.
- Ogni passo dichiara esplicitamente la dipendenza dal passo precedente: un passo NON deve essere avviato finché il "Criterio di uscita" del passo precedente non è verificato e firmato dal responsabile della migrazione.
- La finestra di manutenzione concordata è indicata come T0 (inizio) e i tempi relativi come T0+Nm (minuti) o T0+Nh (ore).
- Tutti i comandi distruttivi devono essere eseguiti solo dopo aver verificato il contesto attivo (account, regione, namespace).
- Mantenere un canale di comunicazione dedicato (war room) e un registro cronologico delle azioni (timeline log) per tutta la durata della migrazione.

**Ruoli coinvolti:** Migration Lead (coordinamento e firma dei criteri di uscita), DBA (database), SRE/Platform Engineer (infrastruttura e rete), Application Owner (validazione funzionale), Security Officer (verifiche di conformità). Ogni passo indica il ruolo principale responsabile.

---

## Passo 1 — Inventario, baseline e congelamento dello scope

**Ruolo responsabile:** Migration Lead con supporto SRE.

**Dipendenza dal passo precedente:** Nessuna. Questo è il passo iniziale e costituisce la base documentale per tutti i passi successivi. Tutti i passi da 2 a 12 dipendono dall'inventario prodotto qui.

**Prerequisiti:**

- Accesso in sola lettura a tutti i sistemi on-premise (hypervisor, application server, database, load balancer, DNS).
- Strumenti di discovery installati (`nmap`, `lsof`, `ss`, accesso ai pannelli di monitoraggio esistenti).
- Approvazione formale del progetto di migrazione e della finestra di manutenzione.

**Comandi da eseguire:**

```bash
# Inventario dei processi in ascolto su ogni host applicativo
ss -tulpn > inventory_$(hostname)_ports.txt

# Mappa delle connessioni in uscita per identificare le dipendenze esterne
lsof -i -n -P | grep ESTABLISHED > inventory_$(hostname)_egress.txt

# Snapshot della configurazione applicativa e delle variabili d'ambiente
env | sort > inventory_$(hostname)_env.txt
tar czf appconfig_$(hostname).tgz /etc/<app>/ /opt/<app>/conf/

# Baseline delle metriche di carico (CPU, memoria, IOPS, throughput DB)
# da esportare dal sistema di monitoraggio esistente per 7-14 giorni
```

Raccogliere inoltre: versioni esatte di OS, runtime, librerie; dimensione del database (`SELECT pg_database_size('<dbname>');`); volume di traffico medio e di picco; SLA e RTO/RPO target.

**Nota di rollback:** Questo passo è puramente di sola lettura e non modifica alcun sistema di produzione; non è richiesto alcun rollback. In caso di interruzione, è sufficiente riprendere la raccolta dei dati. Conservare comunque tutti gli artefatti di inventario in un repository versionato perché serviranno per i confronti di validazione finale (Passo 11) e per eventuali rollback dei passi successivi.

**Criterio di uscita:** Inventario completo, baseline delle prestazioni documentata, scope congelato e firmato dal Migration Lead.

---

## Passo 2 — Provisioning dell'infrastruttura cloud di base (landing zone)

**Ruolo responsabile:** SRE/Platform Engineer.

**Dipendenza dal passo precedente:** Dipende dal Passo 1. La topologia di rete, il dimensionamento delle istanze e gli elenchi delle porte da aprire derivano direttamente dall'inventario e dalla baseline prodotti nel Passo 1. Non procedere senza l'inventario firmato.

**Prerequisiti:**

- Account cloud creato con fatturazione attiva e budget alert configurati.
- Credenziali con privilegi sufficienti per creare reti, subnet, istanze, IAM.
- Terraform installato e backend di stato remoto (es. bucket cifrato con locking) predisposto.

**Comandi da eseguire:**

```bash
# Verifica del contesto attivo PRIMA di qualsiasi creazione
cloud auth list
cloud config get-value project

# Inizializzazione e pianificazione dell'infrastruttura
cd infra/landing-zone
terraform init -backend-config=backend.hcl
terraform validate
terraform plan -out=landing-zone.tfplan

# Applicazione previa revisione del piano da parte di un secondo ingegnere
terraform apply landing-zone.tfplan
```

La landing zone deve includere: VPC/rete virtuale con subnet pubbliche e private, gateway NAT, security group/firewall coerenti con l'inventario delle porte del Passo 1, ruoli IAM con privilegio minimo, e logging/auditing abilitati.

**Nota di rollback:** Poiché l'infrastruttura è gestita con Terraform, il rollback è deterministico:

```bash
terraform destroy -target=<risorsa_problematica>   # rollback parziale
terraform destroy                                    # rollback totale della landing zone
```

Eseguire `terraform destroy` solo se nessuna risorsa successiva (database, dati) è già stata creata in questa rete; in caso contrario, eseguire prima i rollback dei passi successivi nell'ordine inverso. Conservare lo stato Terraform precedente per poter ricostruire l'ambiente identico.

**Criterio di uscita:** Landing zone creata, connettività di rete interna verificata, audit logging attivo, piano firmato.

---

## Passo 3 — Configurazione della connettività ibrida (VPN / interconnessione)

**Ruolo responsabile:** SRE/Platform Engineer con supporto Network Team.

**Dipendenza dal passo precedente:** Dipende dal Passo 2. Il tunnel ibrido si attesta sulla VPC e sulle subnet create nel Passo 2; senza la landing zone attiva non esiste l'endpoint cloud a cui collegare il data center on-premise.

**Prerequisiti:**

- Apparato VPN on-premise o router di bordo accessibile e configurabile.
- Range di indirizzamento on-premise e cloud non sovrapposti (verificato nel Passo 1).
- Chiavi pre-condivise o certificati per il tunnel IPsec generati e conservati in modo sicuro.

**Comandi da eseguire:**

```bash
# Creazione del gateway VPN lato cloud (esempio con CLI generica)
cloud vpn-gateway create --name onprem-to-cloud --network <vpc-id> --region <region>

# Creazione del tunnel con i parametri concordati
cloud vpn-tunnel create --name tunnel-1 \
  --peer-address <onprem-public-ip> \
  --shared-secret-file ./psk.txt \
  --local-traffic-selector 10.10.0.0/16 \
  --remote-traffic-selector 192.168.0.0/16

# Verifica della raggiungibilità end-to-end
ping -c 4 <onprem-db-host>
nc -vz <onprem-db-host> 5432
```

**Nota di rollback:** Il rollback consiste nell'eliminazione del tunnel e del gateway, operazione non distruttiva per i dati:

```bash
cloud vpn-tunnel delete tunnel-1
cloud vpn-gateway delete onprem-to-cloud
```

Il rollback di questo passo non impatta l'on-premise (che resta autoritativo) né la landing zone. Tuttavia, se i passi successivi di replica dati dipendono dal tunnel, il loro stato va considerato compromesso e va valutata la ripetizione della sincronizzazione dopo il ripristino della connettività.

**Criterio di uscita:** Tunnel stabile (verificato per almeno 30 minuti senza flapping), latenza misurata e accettabile, connettività verso il DB on-premise confermata.

---

## Passo 4 — Provisioning del database gestito di destinazione

**Ruolo responsabile:** DBA con supporto SRE.

**Dipendenza dal passo precedente:** Dipende dal Passo 3. Il database gestito viene creato nelle subnet private della landing zone e la sua configurazione di replica/import richiede la connettività ibrida stabilita nel Passo 3 per dialogare con il database sorgente on-premise.

**Prerequisiti:**

- Versione del motore database cloud allineata o compatibile con la versione on-premise (rilevata nel Passo 1).
- Dimensionamento storage/compute basato sulla baseline del Passo 1, con margine per la crescita.
- Parametri di sicurezza definiti: cifratura at-rest, TLS in transito, finestra di backup.

**Comandi da eseguire:**

```bash
# Creazione dell'istanza database gestita in subnet privata
cloud db create --name <app-db> \
  --engine postgres --engine-version 15 \
  --tier <instance-class> \
  --network <vpc-id> --no-public-ip \
  --storage-size 500GB --storage-encrypted \
  --backup-window "02:00-03:00"

# Creazione utente applicativo con privilegi minimi
cloud db user create --instance <app-db> --user appuser --password-file ./appuser.pw

# Test di connettività dal cloud verso la nuova istanza
psql "host=<app-db-endpoint> user=appuser dbname=postgres sslmode=require" -c "SELECT version();"
```

**Nota di rollback:** Prima di qualsiasi importazione dati, l'istanza è vuota e può essere eliminata senza conseguenze:

```bash
cloud db delete --name <app-db> --skip-final-snapshot
```

Una volta che i dati saranno stati caricati (Passo 6), il rollback NON dovrà più eliminare l'istanza ciecamente: occorrerà prima verificare di disporre di uno snapshot finale. Da questo passo in poi, abilitare la creazione automatica di uno snapshot finale come rete di sicurezza.

**Criterio di uscita:** Istanza database attiva, raggiungibile dalla VPC, parametri di sicurezza verificati, snapshot automatici configurati.

---

## Passo 5 — Replica iniziale dei dati (bulk load / snapshot iniziale)

**Ruolo responsabile:** DBA.

**Dipendenza dal passo precedente:** Dipende dal Passo 4. La replica iniziale carica i dati nell'istanza database gestita creata nel Passo 4, utilizzando la connettività del Passo 3. Senza l'istanza di destinazione e senza connettività non è possibile alcun trasferimento.

**Prerequisiti:**

- Finestra a basso traffico identificata per ridurre la divergenza dei dati.
- Spazio sufficiente sulla destinazione (verificato nel Passo 4).
- Backup recente e verificato del database on-premise (rete di sicurezza).

**Comandi da eseguire:**

```bash
# Backup logico coerente dal database on-premise
pg_dump -h <onprem-db-host> -U <onprem-user> -Fc -d <dbname> -f base_dump.dump

# Verifica dell'integrità del dump
pg_restore --list base_dump.dump | head

# Caricamento nell'istanza cloud
pg_restore -h <app-db-endpoint> -U appuser -d <dbname> --no-owner --jobs 4 base_dump.dump

# Conteggio di controllo righe per le tabelle principali
psql -h <app-db-endpoint> -U appuser -d <dbname> -c "SELECT relname, n_live_tup FROM pg_stat_user_tables ORDER BY n_live_tup DESC LIMIT 20;"
```

**Nota di rollback:** Se la replica iniziale fallisce o produce dati incoerenti, troncare/ricreare lo schema sulla destinazione e ripetere il caricamento; l'on-premise resta intatto e autoritativo:

```bash
psql -h <app-db-endpoint> -U appuser -d <dbname> -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
# quindi ripetere pg_restore
```

Non è richiesto alcun intervento sulla sorgente on-premise. Conservare `base_dump.dump` finché la migrazione non è completata e validata.

**Criterio di uscita:** Conteggi di righe e checksum coerenti tra sorgente e destinazione per tutte le tabelle critiche; firma del DBA.

---

## Passo 6 — Replica continua (CDC) e sincronizzazione in tempo reale

**Ruolo responsabile:** DBA con supporto SRE.

**Dipendenza dal passo precedente:** Dipende dal Passo 5. La replica continua parte dal punto di consistenza (LSN/posizione) stabilito al termine del bulk load del Passo 5. Avviare la CDC senza un caricamento iniziale coerente porterebbe a perdita o duplicazione di dati.

**Prerequisiti:**

- WAL/logical replication abilitato sulla sorgente on-premise (`wal_level=logical`).
- Slot di replica e publication creati sulla sorgente.
- Latenza di rete del tunnel (Passo 3) sufficientemente bassa per sostenere il flusso WAL.

**Comandi da eseguire:**

```sql
-- Sulla sorgente on-premise
CREATE PUBLICATION migration_pub FOR ALL TABLES;
```

```sql
-- Sulla destinazione cloud
CREATE SUBSCRIPTION migration_sub
  CONNECTION 'host=<onprem-db-host> dbname=<dbname> user=<repl-user> sslmode=require'
  PUBLICATION migration_pub
  WITH (copy_data = false);
```

```bash
# Monitoraggio continuo del ritardo di replica
watch -n 5 "psql -h <app-db-endpoint> -U appuser -d <dbname> \
  -c \"SELECT subname, latest_end_lsn, last_msg_receipt_time FROM pg_stat_subscription;\""
```

**Nota di rollback:** Per annullare, rimuovere subscription e publication; la sorgente continua a operare normalmente:

```sql
-- Destinazione
DROP SUBSCRIPTION migration_sub;
-- Sorgente
DROP PUBLICATION migration_pub;
SELECT pg_drop_replication_slot('<slot_name>');  -- liberare lo slot per non saturare il WAL
```

Importante: lasciare slot di replica orfani sulla sorgente può saturare lo storage del WAL on-premise; il rollback deve sempre includere la rimozione dello slot.

**Criterio di uscita:** Ritardo di replica stabilmente vicino a zero (es. < 5 secondi) per un periodo prolungato; nessun errore nei log di replica.

---

## Passo 7 — Deployment dell'application tier nel cloud

**Ruolo responsabile:** SRE/Platform Engineer con Application Owner.

**Dipendenza dal passo precedente:** Dipende dal Passo 6. Gli application server cloud vengono configurati per puntare al database gestito che è ora mantenuto sincronizzato dalla replica del Passo 6. È necessaria una destinazione dati aggiornata in tempo reale prima di avviare l'applicazione in modalità di test.

**Prerequisiti:**

- Artefatti applicativi (container image o pacchetti) pubblicati in un registry accessibile dal cloud.
- Manifest di deployment (Terraform/Helm/IaC) parametrizzati con gli endpoint del Passo 4.
- Secret applicativi gestiti tramite un secret manager, non in chiaro.

**Comandi da eseguire:**

```bash
# Pubblicazione dell'immagine applicativa
docker tag <app>:<version> <registry>/<app>:<version>
docker push <registry>/<app>:<version>

# Deployment dell'application tier
cd infra/app-tier
terraform plan -out=app.tfplan
terraform apply app.tfplan

# Health check dell'applicazione (ancora non in produzione, traffico interno)
curl -fsS http://<internal-app-endpoint>/healthz
```

L'applicazione deve essere configurata in modalità "shadow"/test: connessa al DB cloud ma NON ancora esposta agli utenti finali.

**Nota di rollback:** L'application tier è stateless e ricreabile; il rollback non tocca i dati:

```bash
terraform destroy app.tfplan   # oppure scalare a zero le istanze
```

Poiché l'on-premise continua a servire il traffico di produzione, l'eliminazione dell'application tier cloud non ha alcun impatto sugli utenti. Mantenere immagini e manifest versionati per un redeploy rapido.

**Criterio di uscita:** Health check verdi, applicazione cloud funzionante in modalità test contro il DB sincronizzato, log applicativi privi di errori critici.

---

## Passo 8 — Configurazione del load balancer e dei certificati

**Ruolo responsabile:** SRE/Platform Engineer.

**Dipendenza dal passo precedente:** Dipende dal Passo 7. Il load balancer instrada il traffico verso le istanze applicative create e validate nel Passo 7. Senza un backend applicativo sano non ha senso configurare il bilanciatore.

**Prerequisiti:**

- Certificati TLS validi per il dominio di produzione (o certificati gestiti dal cloud).
- Backend/target group definiti con gli health check appropriati.
- Policy di sicurezza (WAF, rate limiting) definite secondo i requisiti del Security Officer.

**Comandi da eseguire:**

```bash
# Importazione/gestione del certificato TLS
cloud cert import --name <app-cert> --cert ./fullchain.pem --key ./privkey.pem

# Creazione del load balancer e del target group
cloud lb create --name <app-lb> --scheme internet-facing --subnets <public-subnets>
cloud lb target-group create --name <app-tg> --port 443 --health-check-path /healthz
cloud lb listener create --lb <app-lb> --port 443 --cert <app-cert> --target-group <app-tg>

# Registrazione delle istanze applicative e verifica dello stato di salute
cloud lb register-targets --target-group <app-tg> --instances <app-instances>
cloud lb describe-target-health --target-group <app-tg>
```

**Nota di rollback:** Eliminare listener, target group e load balancer; nessun impatto sul traffico reale poiché il DNS punta ancora all'on-premise (il cutover DNS avviene al Passo 9):

```bash
cloud lb listener delete --lb <app-lb> --port 443
cloud lb target-group delete --name <app-tg>
cloud lb delete --name <app-lb>
```

**Criterio di uscita:** Load balancer raggiungibile sul proprio endpoint, tutti i target "healthy", TLS valido (verificare con `openssl s_client -connect <lb-endpoint>:443`), test funzionale end-to-end superato tramite l'IP/hostname del LB.

---

## Passo 9 — Cutover: switch DNS e traffico verso il cloud

**Ruolo responsabile:** Migration Lead con SRE. Questo è il passo critico della finestra di manutenzione (T0).

**Dipendenza dal passo precedente:** Dipende dal Passo 8. Il cutover DNS reindirizza gli utenti verso il load balancer configurato e validato nel Passo 8. Non eseguire il cutover finché il LB non ha tutti i target sani e il test end-to-end non è superato.

**Prerequisiti:**

- TTL del record DNS abbassato (es. a 60 secondi) almeno 24-48 ore prima del cutover, per accelerare la propagazione.
- Verifica che il ritardo di replica (Passo 6) sia a zero al momento del freeze delle scritture.
- Procedura di "write freeze" sull'on-premise concordata per garantire consistenza al momento dello switch.

**Comandi da eseguire:**

```bash
# T0: mettere l'applicazione on-premise in modalità manutenzione/sola lettura
# (impedire nuove scritture per garantire che la replica raggiunga lo zero)

# T0+2m: confermare ritardo di replica a zero
psql -h <app-db-endpoint> -U appuser -d <dbname> -c "SELECT pg_last_wal_receive_lsn();"

# T0+5m: promuovere il database cloud (interrompere la replica e renderlo autoritativo)
psql -h <app-db-endpoint> -U appuser -d <dbname> -c "DROP SUBSCRIPTION migration_sub;"

# T0+7m: aggiornare il record DNS verso l'endpoint del load balancer
cloud dns record update --zone <zone> --name app.<domain> \
  --type A --alias <app-lb-endpoint> --ttl 60

# T0+10m: verifica della risoluzione e del traffico
dig +short app.<domain>
curl -fsS https://app.<domain>/healthz
```

**Nota di rollback:** Questo è il passo con il rollback più delicato. Se entro la finestra emergono problemi bloccanti:

```bash
# 1) Ripristinare il record DNS verso l'on-premise
cloud dns record update --zone <zone> --name app.<domain> \
  --type A --address <onprem-lb-ip> --ttl 60

# 2) Riportare l'on-premise in modalità lettura/scrittura
# 3) Se vi sono state scritture sul cloud dopo la promozione, occorre
#    riconciliarle manualmente verso l'on-premise PRIMA di riaprire le scritture,
#    altrimenti si verifica perdita di dati.
```

Il punto critico: una volta accettate scritture sul DB cloud, il rollback non è più "pulito". Per questo il cutover deve avvenire solo con il ritardo di replica a zero e dopo il write freeze, e deve esistere una procedura di riconciliazione inversa documentata. Definire in anticipo un "point of no return" temporale oltre il quale si decide di non tornare indietro ma di correggere in avanti.

**Criterio di uscita:** Traffico di produzione servito dal cloud, scritture confermate sul DB gestito, nessun errore 5xx significativo, firma del Migration Lead sul completamento del cutover.

---

## Passo 10 — Monitoraggio intensivo post-cutover (hypercare)

**Ruolo responsabile:** SRE/Platform Engineer con Application Owner.

**Dipendenza dal passo precedente:** Dipende dal Passo 9. Il monitoraggio intensivo ha senso solo dopo che il traffico reale è stato spostato sul cloud nel Passo 9. È in questa fase che si confermano (o si confutano) le assunzioni di dimensionamento del Passo 2 e Passo 4.

**Prerequisiti:**

- Dashboard di monitoraggio cloud configurate (latenza, error rate, saturazione, throughput DB).
- Alerting attivo con soglie derivate dalla baseline del Passo 1.
- Team in reperibilità (on-call) per la durata della finestra di hypercare (tipicamente 24-72 ore).

**Comandi da eseguire:**

```bash
# Confronto delle metriche live con la baseline del Passo 1
cloud monitoring read --metric request_latency_p99 --window 1h
cloud monitoring read --metric db_cpu_utilization --window 1h

# Tail dei log applicativi alla ricerca di anomalie
cloud logs tail --service <app> --filter "severity>=ERROR"

# Verifica periodica della coerenza dei conteggi rispetto agli ordini di grandezza attesi
psql -h <app-db-endpoint> -U appuser -d <dbname> -c "SELECT count(*) FROM <tabella_critica>;"
```

**Nota di rollback:** Durante l'hypercare, se emerge un degrado grave non risolvibile rapidamente, si può ancora valutare il rollback al Passo 9 (ritorno DNS all'on-premise), ma SOLO se la procedura di riconciliazione delle scritture cloud→on-premise è eseguibile. Più tempo passa dal cutover, più questo rollback diventa costoso: documentare nel timeline log ogni decisione. Per problemi non bloccanti, preferire la correzione in avanti (scaling, tuning, hotfix) piuttosto che il rollback.

**Criterio di uscita:** Metriche stabili e in linea (o migliori) rispetto alla baseline per l'intera finestra di hypercare; nessun incidente di severità alta aperto; firma congiunta di SRE e Application Owner.

---

## Passo 11 — Validazione funzionale e di integrità dei dati

**Ruolo responsabile:** Application Owner con DBA e Security Officer.

**Dipendenza dal passo precedente:** Dipende dal Passo 10. La validazione formale e approfondita si esegue una volta che il sistema ha dimostrato stabilità operativa nell'hypercare del Passo 10. Validare prima della stabilizzazione produrrebbe risultati non rappresentativi.

**Prerequisiti:**

- Suite di test funzionali e di regressione disponibile.
- Artefatti di inventario e baseline del Passo 1 per il confronto.
- Accesso ai dati per i controlli di integrità (checksum, conteggi, riconciliazioni di business).

**Comandi da eseguire:**

```bash
# Esecuzione della suite di test end-to-end contro l'ambiente cloud
./run_e2e_tests.sh --target https://app.<domain>

# Riconciliazione dei conteggi e dei checksum rispetto al backup di base del Passo 5
psql -h <app-db-endpoint> -U appuser -d <dbname> \
  -c "SELECT md5(string_agg(id::text, ',' ORDER BY id)) FROM <tabella_critica>;"

# Verifica di sicurezza: assenza di accessi pubblici non previsti, cifratura attiva
cloud db describe --name <app-db> | grep -E "encrypted|public"
cloud lb describe --name <app-lb> | grep -E "scheme|security-group"
```

Eseguire inoltre: validazione dei flussi di business chiave (login, transazioni, report), controllo delle integrazioni esterne, verifica dei backup automatici sul nuovo DB.

**Nota di rollback:** Se la validazione rivela difetti gravi di integrità dei dati, il rollback non è più un semplice switch DNS, perché il sistema è in produzione da tempo. La strategia corretta è: isolare il difetto, applicare correzioni mirate ai dati (con backup preventivo via snapshot), e ri-eseguire la validazione. Un rollback completo all'on-premise a questo stadio va considerato solo come misura estrema di disaster recovery, partendo dall'ultimo backup coerente e accettando esplicitamente la perdita di dati nell'intervallo, decisione che richiede l'approvazione del Migration Lead e dello sponsor di progetto.

**Criterio di uscita:** Tutti i test funzionali superati, integrità dei dati confermata, verifiche di sicurezza superate, firma di Application Owner, DBA e Security Officer.

---

## Passo 12 — Decommissioning dell'on-premise e chiusura

**Ruolo responsabile:** Migration Lead con SRE e DBA.

**Dipendenza dal passo precedente:** Dipende dal Passo 11. Il decommissioning dell'ambiente on-premise è irreversibile in pratica e può avvenire SOLO dopo che la validazione funzionale e di integrità del Passo 11 è stata superata e firmata. Smantellare l'on-premise prima della validazione eliminerebbe l'unica via di rollback rimasta.

**Prerequisiti:**

- Periodo di "grace period" trascorso (tipicamente 2-4 settimane di esercizio cloud stabile dopo il Passo 11).
- Backup finale completo dell'on-premise archiviato off-site con retention concordata.
- Approvazione formale al decommissioning da parte dello sponsor di progetto.

**Comandi da eseguire:**

```bash
# 1) Backup finale a freddo del database on-premise, archiviato e verificato
pg_dump -h <onprem-db-host> -U <onprem-user> -Fc -d <dbname> -f final_onprem_archive.dump
sha256sum final_onprem_archive.dump > final_onprem_archive.sha256
# trasferire e verificare l'archivio sullo storage di lungo termine

# 2) Spegnimento graduale (prima stop dei servizi, poi delle macchine)
systemctl stop <app>            # su ogni application server on-premise
systemctl stop postgresql       # sul database on-premise

# 3) Rimozione della connettività ibrida ormai non più necessaria
cloud vpn-tunnel delete tunnel-1
cloud vpn-gateway delete onprem-to-cloud

# 4) Dismissione/liberazione delle risorse fisiche o virtuali on-premise
#    secondo le procedure dell'IT interno (wipe sicuro dei dischi compreso)
```

**Nota di rollback:** Dopo il decommissioning fisico, il rollback all'on-premise non è più possibile nella forma originale. L'unica forma di "rollback" residua è la ricostruzione di un ambiente equivalente a partire dal backup finale archiviato (`final_onprem_archive.dump`), operazione lunga e da trattare come un progetto di disaster recovery a sé. Per questo motivo: NON eliminare il backup finale per tutta la durata della retention concordata, e mantenere la documentazione di migrazione completa. Eseguire i passi 2 e 3 (spegnimento e wipe) solo dopo aver verificato l'integrità del backup tramite il checksum.

**Criterio di uscita:** On-premise spento e dismesso secondo procedura, backup finale verificato e archiviato, connettività ibrida rimossa, documentazione di chiusura completata e progetto formalmente chiuso dal Migration Lead.

---

## Appendice: principi trasversali

**Catena di dipendenze e rollback inverso.** I dodici passi formano una catena lineare: ciascun passo dipende dal completamento e dalla firma del criterio di uscita del precedente. In caso di rollback profondo, eseguire i rollback in ordine inverso (dal passo più avanzato raggiunto, indietro), perché lo smantellamento di una risorsa a monte richiede che le risorse a valle che vi dipendono siano già state rimosse.

**Il punto di non ritorno.** Il Passo 9 (cutover) segna la transizione da rollback "pulito" (semplice ritorno DNS) a rollback "costoso" (riconciliazione delle scritture). Definire e comunicare in anticipo il momento oltre il quale la strategia passa da "rollback" a "correzione in avanti".

**Comunicazione e tracciabilità.** Mantenere per tutta la migrazione un timeline log con orario, azione, esito e responsabile di ogni operazione. Questo registro è indispensabile sia per il coordinamento in tempo reale sia per l'analisi post-mortem.

**Test della procedura.** Idealmente, l'intero runbook (almeno fino al Passo 8) va provato in un ambiente di staging che replichi l'on-premise, così da scoprire incompatibilità e affinare le stime di tempo prima di toccare la produzione.

Questo runbook va adattato alle specificità tecnologiche del proprio stack: i comandi forniti sono esemplificativi e devono essere validati nel proprio contesto prima dell'esecuzione in produzione.
