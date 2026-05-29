# Runbook di Migrazione: Da Data Center On-Premise al Cloud

## Premessa e Convenzioni

Questo runbook descrive la procedura completa per migrare un'applicazione web di produzione (di seguito denominata "App") da un data center on-premise verso un'infrastruttura cloud (gli esempi utilizzano AWS, ma i principi sono trasferibili ad Azure, GCP o altri provider). Il documento è strutturato in 12 passi sequenziali numerati, ciascuno dei quali deve essere completato e validato prima di procedere al successivo.

L'applicazione di riferimento è una tipica architettura a tre livelli composta da:
- un livello di presentazione (web server Nginx + applicazione PHP/Node/Java);
- un livello applicativo (API stateless dietro un load balancer);
- un livello dati (database relazionale PostgreSQL, cache Redis, storage di file).

**Convenzioni adottate in questo runbook:**
- I comandi preceduti da `$` vanno eseguiti come utente non privilegiato; quelli preceduti da `#` richiedono privilegi di root.
- I segnaposto tra parentesi angolari come `<NOME_VARIABILE>` vanno sostituiti con i valori reali del proprio ambiente.
- Ogni passo dichiara esplicitamente la dipendenza dal passo precedente; **non saltare passi** e non eseguire passi in parallelo se non esplicitamente consentito.
- Ogni passo include una nota di rollback che descrive come annullare gli effetti del passo in caso di anomalia.
- Definire prima dell'inizio una **finestra di manutenzione** comunicata agli stakeholder e un **criterio di abort** condiviso (ad esempio: se il downtime supera X minuti o il tasso di errore supera Y%, si esegue il rollback completo).

Prima di iniziare, designare un **Migration Lead** responsabile delle decisioni di go/no-go, un **DBA** per la parte dati, e un **referente applicativo** per la validazione funzionale. Aprire un canale di comunicazione dedicato (war room) e un documento condiviso per registrare in tempo reale l'esito di ogni passo.

---

## Passo 1 — Inventario e Assessment dell'Ambiente Attuale

**Dipendenza dal passo precedente:** Nessuna. Questo è il passo iniziale e fondante; tutti gli altri passi dipendono dalla completezza dell'inventario qui prodotto.

**Prerequisiti:**
- Accesso in lettura a tutti i server on-premise (web, app, database).
- Accesso agli strumenti di monitoraggio esistenti (Zabbix, Prometheus, Nagios).
- Diagrammi di rete e documentazione architetturale aggiornata, se disponibile.
- Permessi per interrogare il database e leggere i file di configurazione.

**Comandi da eseguire:**

```bash
# Censimento dei pacchetti installati e delle versioni
$ dpkg -l > inventory_packages.txt           # su Debian/Ubuntu
$ rpm -qa > inventory_packages.txt           # su RHEL/CentOS

# Rilevamento delle versioni dei componenti chiave
$ nginx -v 2>&1 | tee inventory_nginx.txt
$ php -v | tee inventory_php.txt              # oppure node -v / java -version
$ psql --version | tee inventory_db.txt

# Mappatura delle porte e dei servizi in ascolto
# ss elenca i socket TCP/UDP in ascolto con il processo associato
$ sudo ss -tulpn > inventory_ports.txt

# Dimensione del database e dei dati su disco
$ sudo du -sh /var/lib/postgresql/ /var/www/ /srv/uploads/ > inventory_disk.txt
$ psql -U <DB_USER> -d <DB_NAME> -c "SELECT pg_size_pretty(pg_database_size('<DB_NAME>'));"

# Raccolta delle metriche di baseline (CPU, memoria, IOPS, traffico) negli ultimi 30 giorni
# Esportare dai dashboard di monitoraggio per dimensionare il cloud
```

Documentare ogni dipendenza esterna: servizi SMTP, code di messaggi, cron job, integrazioni con sistemi terzi, certificati TLS in scadenza, e indirizzi IP cablati nelle configurazioni.

**Nota di rollback:** Questo passo è di sola lettura e non modifica lo stato dei sistemi di produzione. Non è richiesto alcun rollback. In caso di errore, è sufficiente ripetere la raccolta dei dati. Conservare comunque tutti gli output in un repository versionato, poiché costituiscono la baseline rispetto a cui verrà validata l'intera migrazione.

---

## Passo 2 — Progettazione dell'Architettura Cloud di Destinazione

**Dipendenza dal passo precedente:** Richiede l'inventario completo prodotto al Passo 1. Il dimensionamento delle risorse cloud (tipi di istanza, classi di storage, capacità del database gestito) si basa direttamente sulle metriche di baseline e sull'inventario dei componenti raccolti in precedenza.

**Prerequisiti:**
- Inventario e metriche di baseline dal Passo 1.
- Account cloud attivo con i limiti di servizio (quota) verificati.
- Decisione sulla strategia di migrazione: "lift-and-shift" (rehost), "replatform" o "refactor". Questo runbook adotta principalmente un approccio replatform (DB gestito, storage a oggetti).
- Budget approvato e tag di cost allocation definiti.

**Comandi da eseguire:**

```bash
# Configurazione della CLI cloud (esempio AWS)
$ aws configure
$ aws sts get-caller-identity            # verifica dell'identità e dell'account

# Verifica delle quote di servizio rilevanti
$ aws service-quotas list-service-quotas --service-code ec2 --output table

# Definizione dell'infrastruttura come codice (IaC) — bozza Terraform
$ mkdir -p infra/ && cd infra/
$ terraform init
$ terraform validate    # valida la sintassi senza creare risorse
```

Produrre un diagramma dell'architettura target che includa: VPC con subnet pubbliche/private, gruppi di sicurezza, load balancer applicativo, gruppo di auto-scaling per il livello app, database gestito (es. RDS PostgreSQL) Multi-AZ, cache gestita (ElastiCache), bucket di storage a oggetti (S3) per i file, e una strategia di DNS. Mappare ogni componente on-premise sul corrispondente servizio cloud.

**Nota di rollback:** La progettazione è un'attività documentale e di pianificazione IaC senza applicazione (`terraform apply` non viene ancora eseguito). Nessuna risorsa viene creata, quindi non vi è nulla da annullare. In caso di revisione del design, aggiornare i file Terraform e ripetere `terraform validate`. Mantenere i file IaC sotto controllo di versione per garantire tracciabilità e reversibilità delle scelte progettuali.

---

## Passo 3 — Provisioning dell'Infrastruttura di Rete e Sicurezza

**Dipendenza dal passo precedente:** Utilizza i file Terraform validati e il diagramma architetturale approvati al Passo 2. La rete deve esistere prima di poter creare qualsiasi risorsa computazionale o di dati nei passi successivi.

**Prerequisiti:**
- File IaC validati dal Passo 2.
- Permessi IAM sufficienti per creare risorse di rete (VPC, subnet, gateway, security group).
- Intervallo di indirizzi CIDR pianificato e non sovrapposto con la rete on-premise (essenziale per l'eventuale VPN/Direct Connect).

**Comandi da eseguire:**

```bash
$ cd infra/

# Pianificazione: mostra le risorse che verranno create, senza crearle
$ terraform plan -target=module.network -out=network.plan

# Revisione attenta dell'output del plan da parte di un secondo ingegnere (four-eyes principle)
# Solo dopo approvazione, applicare:
$ terraform apply network.plan

# Verifica della creazione della VPC e delle subnet
$ aws ec2 describe-vpcs --filters "Name=tag:Name,Values=<APP>-vpc"
$ aws ec2 describe-subnets --filters "Name=vpc-id,Values=<VPC_ID>"

# Verifica dei security group: regole minime necessarie (principio del privilegio minimo)
$ aws ec2 describe-security-groups --group-ids <SG_ID>
```

Configurare la connettività ibrida (VPN site-to-site o Direct Connect) tra il data center on-premise e la VPC cloud: sarà necessaria per la replica dei dati nei passi successivi. Verificare la raggiungibilità con un test di ping/traceroute tra le due reti.

**Nota di rollback:** Poiché l'intera rete è gestita via Terraform, il rollback consiste in `terraform destroy -target=module.network`. Attenzione: questo comando rimuove VPC, subnet e security group; eseguirlo solo se nessuna risorsa dipendente è stata ancora creata. In presenza di una VPN attiva, disattivare prima il tunnel lato on-premise per evitare stati inconsistenti. Conservare lo `terraform.tfstate` in un backend remoto con versioning e locking per consentire un ripristino pulito.

---

## Passo 4 — Provisioning dei Servizi Dati Gestiti (Database e Cache)

**Dipendenza dal passo precedente:** Richiede la rete e i security group creati al Passo 3. Il database e la cache vengono collocati nelle subnet private definite in precedenza e protetti dai security group già esistenti.

**Prerequisiti:**
- Rete e security group operativi dal Passo 3.
- Versione del motore database identica o compatibile con quella rilevata al Passo 1 (per evitare incompatibilità in fase di import).
- Credenziali del database master memorizzate in un secrets manager, non in chiaro.

**Comandi da eseguire:**

```bash
# Creazione del subnet group e dell'istanza RDS PostgreSQL Multi-AZ via Terraform
$ terraform plan -target=module.database -out=db.plan
$ terraform apply db.plan

# Verifica dello stato dell'istanza database
$ aws rds describe-db-instances --db-instance-identifier <APP>-db \
    --query "DBInstances[0].DBInstanceStatus"

# Provisioning della cache gestita (ElastiCache Redis)
$ terraform plan -target=module.cache -out=cache.plan
$ terraform apply cache.plan

# Test di connettività dal bastion host alle istanze dati (devono risultare raggiungibili solo dalla VPC)
$ psql -h <RDS_ENDPOINT> -U <DB_MASTER_USER> -d postgres -c "SELECT version();"
$ redis-cli -h <REDIS_ENDPOINT> PING
```

Configurare i parametri del database (parameter group) replicando le impostazioni rilevanti rilevate al Passo 1: `max_connections`, `shared_buffers`, `work_mem`, fuso orario e codifica caratteri. Abilitare backup automatici e snapshot point-in-time.

**Nota di rollback:** Per annullare, eseguire `terraform destroy -target=module.cache` e `terraform destroy -target=module.database`. Prima della distruzione, verificare di non aver già caricato dati di produzione (in tal caso, scattare uno snapshot finale per sicurezza). Poiché in questa fase il database è ancora vuoto, il rollback è privo di rischi per i dati. Documentare gli endpoint e le credenziali generate in modo da poterli ricreare in modo deterministico.

---

## Passo 5 — Provisioning del Livello Computazionale e Storage a Oggetti

**Dipendenza dal passo precedente:** Richiede i servizi dati operativi dal Passo 4, poiché le istanze applicative dovranno conoscere gli endpoint di database e cache già creati. Le istanze vengono inoltre collocate nella rete del Passo 3.

**Prerequisiti:**
- Servizi dati attivi e raggiungibili dal Passo 4.
- Immagine macchina (AMI) di base hardenizzata e approvata.
- Ruolo IAM per le istanze con permessi minimi per accedere a S3 e al secrets manager.

**Comandi da eseguire:**

```bash
# Creazione del bucket di storage a oggetti per i file (uploads, asset statici)
$ terraform plan -target=module.storage -out=storage.plan
$ terraform apply storage.plan

# Verifica del bucket e del blocco accesso pubblico
$ aws s3api get-public-access-block --bucket <APP>-uploads

# Creazione del launch template, dell'auto-scaling group e dell'application load balancer
$ terraform plan -target=module.compute -out=compute.plan
$ terraform apply compute.plan

# Verifica dell'auto-scaling group e dello stato degli health check del load balancer
$ aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names <APP>-asg
$ aws elbv2 describe-target-health --target-group-arn <TG_ARN>
```

A questo punto l'infrastruttura completa esiste ma non ospita ancora il codice né i dati di produzione: il load balancer restituirà errori o pagine di default fino al deploy dell'applicazione.

**Nota di rollback:** Eseguire `terraform destroy -target=module.compute` e, se necessario, `terraform destroy -target=module.storage`. **Attenzione:** la distruzione del bucket S3 fallisce se contiene oggetti; svuotarlo solo dopo aver confermato che non contiene dati di produzione (`aws s3 rm s3://<APP>-uploads --recursive` va usato con estrema cautela). In questa fase il bucket è vuoto, quindi il rollback è sicuro.

---

## Passo 6 — Deploy del Codice Applicativo e Configurazione

**Dipendenza dal passo precedente:** Richiede il livello computazionale e lo storage dal Passo 5. Il codice viene distribuito sulle istanze create dall'auto-scaling group e configurato per puntare agli endpoint di dati del Passo 4 e al bucket del Passo 5.

**Prerequisiti:**
- Infrastruttura computazionale operativa dal Passo 5.
- Artefatto applicativo versionato e firmato (pacchetto, container image o build) corrispondente alla versione in produzione on-premise.
- Pipeline CI/CD configurata o procedura di deploy manuale documentata.
- Variabili d'ambiente e segreti caricati nel secrets manager.

**Comandi da eseguire:**

```bash
# Build e pubblicazione dell'immagine container (se containerizzato)
$ docker build -t <REGISTRY>/<APP>:<VERSION> .
$ aws ecr get-login-password | docker login --username AWS --password-stdin <REGISTRY>
$ docker push <REGISTRY>/<APP>:<VERSION>

# Deploy tramite aggiornamento del launch template e rolling update dell'ASG
$ aws ecs update-service --cluster <APP>-cluster --service <APP>-svc \
    --force-new-deployment      # se si usa ECS

# Iniezione della configurazione: endpoint DB/cache, bucket, feature flags
# Le istanze leggono i segreti all'avvio dal secrets manager — verificare:
$ aws secretsmanager get-secret-value --secret-id <APP>/prod/db --query SecretString

# Verifica dell'avvio dell'applicazione tramite l'endpoint di health interno
$ curl -fsS http://<INSTANCE_PRIVATE_IP>:8080/health
```

Eseguire un deploy verso l'ambiente cloud **senza ancora dirottare il traffico di produzione**: l'applicazione gira in parallelo all'ambiente on-premise, ancora autoritativo.

**Nota di rollback:** Per annullare il deploy, ripristinare la versione precedente del launch template / task definition e forzare un nuovo rollout: `aws ecs update-service --task-definition <PREVIOUS_TASK_DEF>`. Poiché il traffico di produzione non è ancora instradato verso il cloud, il rollback non ha impatto sugli utenti. Mantenere taggate tutte le immagini container per consentire un ritorno immediato a qualsiasi versione precedente.

---

## Passo 7 — Migrazione Iniziale dei Dati (Carico Completo)

**Dipendenza dal passo precedente:** Richiede l'applicazione distribuita al Passo 6 e il database gestito del Passo 4. La struttura del database (schema) deve essere coerente con la versione del codice già deployata, motivo per cui questo passo segue il deploy applicativo.

**Prerequisiti:**
- Database di destinazione operativo e vuoto (o con solo lo schema) dal Passo 4.
- Connettività ibrida funzionante dal Passo 3 per il trasferimento dati.
- Finestra concordata per il dump iniziale (idealmente in orario di basso carico).
- Spazio sufficiente per il dump sia all'origine sia in transito.

**Comandi da eseguire:**

```bash
# Dump consistente del database di produzione on-premise (formato custom, compresso)
$ pg_dump -h <ONPREM_DB> -U <DB_USER> -Fc -d <DB_NAME> -f /backup/app_full.dump

# Verifica dell'integrità del dump
$ pg_restore --list /backup/app_full.dump | head

# Trasferimento del dump verso il bastion cloud
$ rsync -avz --progress /backup/app_full.dump <BASTION>:/data/

# Import nel database gestito
$ pg_restore -h <RDS_ENDPOINT> -U <DB_MASTER_USER> -d <DB_NAME> \
    --no-owner --jobs=4 /data/app_full.dump

# Sincronizzazione iniziale dei file verso lo storage a oggetti
$ aws s3 sync /srv/uploads/ s3://<APP>-uploads/ --storage-class STANDARD

# Validazione dei conteggi riga tra origine e destinazione
$ psql -h <ONPREM_DB> -d <DB_NAME> -c "SELECT count(*) FROM ordini;"
$ psql -h <RDS_ENDPOINT> -d <DB_NAME> -c "SELECT count(*) FROM ordini;"
```

Confrontare i conteggi delle tabelle critiche e i checksum di un campione di record tra origine e destinazione per confermare la fedeltà della migrazione.

**Nota di rollback:** Il database on-premise rimane l'origine autoritativa e non viene modificato da questo passo (sola lettura tramite `pg_dump`). Per annullare, troncare/svuotare le tabelle del database cloud (`TRUNCATE` o ripristino dallo snapshot vuoto creato al Passo 4) ed eliminare gli oggetti caricati in S3. Nessun dato di produzione viene perso, poiché l'origine resta intatta.

---

## Passo 8 — Replica Continua e Sincronizzazione (CDC)

**Dipendenza dal passo precedente:** Richiede il carico completo dei dati eseguito al Passo 7. La replica continua (Change Data Capture) parte dal punto temporale dello snapshot iniziale per applicare solo le modifiche successive, evitando di ricaricare l'intero dataset.

**Prerequisiti:**
- Carico iniziale completato e validato al Passo 7.
- LSN/posizione di replica registrata al momento del dump.
- Replica logica abilitata sul database origine (`wal_level = logical`) o strumento di CDC (es. AWS DMS) configurato.

**Comandi da eseguire:**

```bash
# Sull'origine: creazione di una publication per la replica logica
$ psql -h <ONPREM_DB> -d <DB_NAME> -c \
    "CREATE PUBLICATION app_pub FOR ALL TABLES;"

# Sulla destinazione: creazione della subscription a partire dallo stato iniziale
$ psql -h <RDS_ENDPOINT> -d <DB_NAME> -c \
    "CREATE SUBSCRIPTION app_sub CONNECTION 'host=<ONPREM_DB> dbname=<DB_NAME> user=<REPL_USER>' PUBLICATION app_pub WITH (copy_data = false);"

# Monitoraggio del lag di replica (deve tendere a zero)
$ psql -h <RDS_ENDPOINT> -d <DB_NAME> -c \
    "SELECT * FROM pg_stat_subscription;"

# Sincronizzazione incrementale continua dei file
$ aws s3 sync /srv/uploads/ s3://<APP>-uploads/ --delete
```

Mantenere la replica attiva e monitorare costantemente il lag finché non si raggiunge un valore prossimo allo zero, condizione necessaria per il cutover. Impostare un alert se il lag supera una soglia definita.

**Nota di rollback:** Per annullare, rimuovere la subscription sulla destinazione (`DROP SUBSCRIPTION app_sub;`) e la publication sull'origine (`DROP PUBLICATION app_pub;`). Questa operazione interrompe la sincronizzazione ma non altera i dati già presenti nel cloud né quelli on-premise. L'origine resta autoritativa: si può ripartire dal Passo 7 con un nuovo carico completo se la replica si è corrotta.

---

## Passo 9 — Test di Validazione End-to-End sull'Ambiente Cloud

**Dipendenza dal passo precedente:** Richiede la replica continua attiva del Passo 8, in modo che l'ambiente cloud contenga dati pressoché identici e aggiornati rispetto alla produzione. Si valida quindi un sistema che rispecchia lo stato reale.

**Prerequisiti:**
- Replica con lag prossimo a zero dal Passo 8.
- Suite di test funzionali, di integrazione e di carico predisposta.
- Endpoint di test (DNS temporaneo o header host) che punti al load balancer cloud senza coinvolgere gli utenti reali.

**Comandi da eseguire:**

```bash
# Smoke test sull'endpoint applicativo cloud (tramite host header, senza modificare il DNS pubblico)
$ curl -fsS -H "Host: <APP_DOMAIN>" https://<CLOUD_ALB_DNS>/health
$ curl -fsS -H "Host: <APP_DOMAIN>" https://<CLOUD_ALB_DNS>/api/status

# Esecuzione della suite di test funzionali contro l'ambiente cloud
$ pytest tests/e2e/ --base-url=https://<CLOUD_ALB_DNS> -H "Host: <APP_DOMAIN>"

# Test di carico per validare il dimensionamento e l'auto-scaling
$ k6 run --vus 200 --duration 10m loadtest.js

# Verifica dei log e delle metriche durante i test
$ aws logs tail /aws/app/<APP> --since 30m --follow
```

Validare i flussi critici: autenticazione, transazioni, upload/download di file (verso S3), invio email, job in background. Confrontare le risposte con la baseline funzionale del Passo 1. Eseguire test di failover del database Multi-AZ per confermare la resilienza.

**Nota di rollback:** Questo passo non instrada traffico di produzione e non modifica l'origine. In caso di test falliti, non è richiesto alcun rollback infrastrutturale: si correggono le anomalie (configurazione, codice, parametri) e si ripetono i test. Eventuali dati di test scritti sull'ambiente cloud vengono comunque sovrascritti dalla replica continua proveniente dall'origine. **Non procedere al passo successivo finché tutti i test critici non sono verdi**: questo è il principale gate di go/no-go della migrazione.

---

## Passo 10 — Cutover del Traffico (Switchover DNS)

**Dipendenza dal passo precedente:** Richiede il superamento completo dei test di validazione del Passo 9. Il cutover viene autorizzato solo dopo la conferma esplicita (go decision) basata sugli esiti dei test.

**Prerequisiti:**
- Tutti i test del Passo 9 superati e go decision formalizzata.
- TTL del record DNS ridotto a un valore basso (es. 60 secondi) con almeno 24-48 ore di anticipo, per garantire una propagazione rapida.
- Finestra di manutenzione attiva e stakeholder avvisati.
- Replica del Passo 8 con lag pari a zero al momento del cutover.

**Comandi da eseguire:**

```bash
# Attivazione della modalità di sola lettura / manutenzione sull'origine on-premise
# per evitare scritture divergenti durante il cutover
# (es. abilitare una maintenance page o impostare il DB origine in read-only)
$ psql -h <ONPREM_DB> -d <DB_NAME> -c "ALTER DATABASE <DB_NAME> SET default_transaction_read_only = on;"

# Attendere che il lag di replica raggiunga zero (drain finale)
$ psql -h <RDS_ENDPOINT> -d <DB_NAME> -c "SELECT * FROM pg_stat_subscription;"

# Promozione della destinazione: interruzione della replica e abilitazione delle scritture
$ psql -h <RDS_ENDPOINT> -d <DB_NAME> -c "DROP SUBSCRIPTION app_sub;"

# Aggiornamento del record DNS per puntare al load balancer cloud
$ aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
    --change-batch file://dns_cutover.json

# Verifica della risoluzione DNS aggiornata
$ dig +short <APP_DOMAIN>
```

Dal momento dello switchover, l'ambiente cloud diventa autoritativo. Monitorare attentamente l'arrivo del traffico reale sul load balancer cloud.

**Nota di rollback:** Questo è il passo a maggior rischio. Per il rollback: ripristinare il record DNS al valore originario on-premise (`change-resource-record-sets` con il batch di rollback preparato in anticipo), riportare il database on-premise in modalità lettura/scrittura (`SET default_transaction_read_only = off`) e ripristinare la replica in direzione inversa, se necessario. **Prerequisito critico:** preparare e testare il file `dns_rollback.json` prima del cutover. Grazie al TTL basso, il rollback DNS si propaga in pochi minuti. Definire un criterio di abort temporale chiaro (es. rollback automatico se il tasso di errore supera il 5% per più di 5 minuti).

---

## Passo 11 — Verifica Post-Cutover e Stabilizzazione (Hypercare)

**Dipendenza dal passo precedente:** Richiede il completamento del cutover del Passo 10. La verifica intensiva ha senso solo dopo che il traffico di produzione reale è effettivamente servito dall'ambiente cloud.

**Prerequisiti:**
- Cutover completato e DNS propagato dal Passo 10.
- Dashboard di monitoraggio e alerting attivi sull'ambiente cloud.
- Team di hypercare reperibile per un periodo definito (tipicamente 24-72 ore).

**Comandi da eseguire:**

```bash
# Monitoraggio in tempo reale degli errori e della latenza
$ aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB \
    --metric-name HTTPCode_Target_5XX_Count --period 60 \
    --start-time <T0> --end-time <T1> --statistics Sum

# Confronto della latenza con la baseline del Passo 1
$ aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB \
    --metric-name TargetResponseTime --period 300 --statistics Average \
    --start-time <T0> --end-time <T1>

# Verifica dei job schedulati (cron) e dei processi in background
$ aws logs filter-log-events --log-group-name /aws/app/<APP> \
    --filter-pattern "cron"

# Validazione funzionale manuale dei percorsi utente critici da parte del referente applicativo
# Verifica dell'integrità dei backup automatici del nuovo database
$ aws rds describe-db-snapshots --db-instance-identifier <APP>-db --max-records 5
```

Confrontare metriche di business (transazioni completate, tasso di conversione, errori utente) con i giorni precedenti la migrazione. Tenere pronto il piano di rollback per l'intera durata della finestra di hypercare.

**Nota di rollback:** Durante l'hypercare, il rollback è ancora possibile ma più costoso, perché nel frattempo sono state scritte nuove transazioni nel cloud. Se si decide di tornare on-premise, è necessario replicare all'indietro (cloud → on-premise) i delta accumulati prima di reinvertire il DNS, altrimenti si perderebbero i dati prodotti dopo il cutover. Per questo motivo, mantenere attiva una replica inversa per tutta la durata dell'hypercare riduce drasticamente il rischio e il tempo di un eventuale rollback.

---

## Passo 12 — Decommissioning dell'Ambiente On-Premise e Chiusura

**Dipendenza dal passo precedente:** Richiede il superamento del periodo di hypercare del Passo 11 con la conferma che l'ambiente cloud è stabile e autoritativo. Il decommissioning è irreversibile e va eseguito solo dopo che non sussiste più alcuna intenzione di rollback.

**Prerequisiti:**
- Hypercare completato con esito positivo dal Passo 11 e sign-off formale degli stakeholder.
- Backup finale completo dell'ambiente on-premise archiviato in modo sicuro e con retention definita.
- Periodo di "raffreddamento" (cooling-off) trascorso (tipicamente 1-4 settimane) durante il quale l'on-premise è rimasto spento ma non distrutto.

**Comandi da eseguire:**

```bash
# Backup finale archivistico dell'ambiente on-premise (DB + file + configurazioni)
$ pg_dump -h <ONPREM_DB> -U <DB_USER> -Fc -d <DB_NAME> -f /archive/final_$(date +%F).dump
$ tar czf /archive/onprem_config_$(date +%F).tar.gz /etc/nginx /etc/app /srv/uploads

# Trasferimento del backup di archivio verso storage a lungo termine (es. S3 Glacier)
$ aws s3 cp /archive/ s3://<APP>-archive/ --recursive --storage-class GLACIER

# Disattivazione (non distruzione) graduale dei servizi on-premise
# Prima si spengono, si attende il cooling-off, poi si dismettono
$ sudo systemctl stop nginx app-server postgresql

# Solo dopo il cooling-off e il sign-off: dismissione delle risorse
# Rimuovere le regole firewall, revocare le credenziali, riutilizzare l'hardware

# Pulizia delle risorse cloud temporanee (bastion, repliche, endpoint di test)
$ terraform destroy -target=module.migration_tooling
```

Aggiornare la documentazione, i runbook operativi, gli inventari CMDB e i contatti di reperibilità per riflettere la nuova architettura cloud. Condurre una retrospettiva (post-mortem) della migrazione per catturare le lezioni apprese.

**Nota di rollback:** Una volta completato il decommissioning, **il rollback non è più possibile**: questo è il punto di non ritorno. Per questa ragione il passo prevede un cooling-off period prima di qualsiasi azione distruttiva e impone la conservazione di un backup di archivio completo e verificato (testarne il ripristino in un ambiente isolato prima di procedere). L'unica forma di "rollback" residua è il ripristino da archivio in un ambiente nuovo, che però non equivale a un ritorno operativo immediato. Procedere con la dismissione fisica dell'hardware solo dopo aver verificato che tutti i criteri di chiusura siano soddisfatti.

---

## Conclusioni

Questo runbook ha articolato la migrazione in 12 passi sequenziali, ciascuno con prerequisiti chiari, comandi operativi, una nota di rollback e una dipendenza esplicita dal passo precedente. La filosofia di fondo è quella di una migrazione **incrementale e reversibile fino al punto di non ritorno**: l'ambiente on-premise resta autoritativo e intatto fino al cutover (Passo 10), il rischio è concentrato e mitigato nel momento dello switchover DNS, e la reversibilità è preservata il più a lungo possibile tramite la replica continua e il cooling-off.

I fattori critici di successo sono: un inventario accurato (Passo 1), un design dimensionato sui dati reali (Passo 2), una replica con lag prossimo a zero al momento del cutover (Passi 8-10), una validazione rigorosa come gate di go/no-go (Passo 9), e piani di rollback preparati e testati **prima** di ogni passo a rischio. Adattare i comandi specifici al proprio stack tecnologico e al proprio provider cloud, ma mantenere invariata la struttura sequenziale e i controlli di reversibilità, che costituiscono la vera garanzia di una migrazione di produzione sicura e governata.
