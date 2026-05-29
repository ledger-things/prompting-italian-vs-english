# Runbook: Migrazione di un'Applicazione Web di Produzione da Data Center On-Premise al Cloud

## Introduzione

Questo runbook descrive una procedura operativa completa e sequenziale per migrare un'applicazione web di produzione da un data center on-premise verso un provider cloud (gli esempi utilizzano AWS, ma i principi sono adattabili ad Azure o GCP). La procedura è organizzata in 12 passaggi numerati che devono essere eseguiti nell'ordine indicato. Ogni passaggio dipende esplicitamente dal completamento corretto del passaggio precedente.

L'applicazione di riferimento è composta da: un livello di front-end web (Nginx + applicazione stateless), un livello applicativo (servizi backend containerizzati), un database relazionale primario (PostgreSQL) e un livello di cache/coda (Redis). Si presume un approccio di tipo "lift-and-improve" con un periodo di esecuzione ibrida (on-prem e cloud in parallelo) prima del cutover definitivo.

**Convenzioni:** I comandi sono indicativi e vanno adattati al vostro ambiente. Sostituite i segnaposto come `<VPC_ID>`, `<DB_HOST>`, `<DOMAIN>` con i valori reali. Eseguite ogni comando in un ambiente di staging prima della produzione.

**Avvertenza generale di rollback:** Mantenete l'ambiente on-premise pienamente operativo e in grado di servire traffico di produzione fino al completamento e alla validazione del Passaggio 12. Non disattivate alcuna risorsa on-premise prima della finestra di stabilizzazione post-cutover.

---

## Passaggio 1: Discovery, Inventario e Pianificazione di Base

**Dipendenza dal passaggio precedente:** Nessuna. Questo è il passaggio iniziale e costituisce la base obbligatoria per tutti i passaggi successivi.

**Prerequisiti:**
- Accesso in sola lettura a tutti i server, database e bilanciatori di carico on-premise.
- Accesso amministrativo all'account cloud di destinazione (con MFA abilitato).
- Un foglio di calcolo o uno strumento CMDB per registrare l'inventario.
- Approvazione formale del progetto di migrazione da parte degli stakeholder.

**Descrizione:** Prima di toccare qualsiasi infrastruttura, occorre catalogare ogni componente: server, indirizzi IP, versioni del sistema operativo, dipendenze software, certificati TLS, job cron, integrazioni esterne, volumi di traffico e finestre di manutenzione. Identificate i requisiti di conformità (GDPR, PCI-DSS) e i Service Level Objective (SLO) attuali in termini di latenza e disponibilità. Misurate la baseline di performance: throughput, latenza p95/p99, dimensione del database, tasso di crescita giornaliero.

**Comandi da eseguire:**

```bash
# Inventario dei pacchetti installati su ciascun host
dpkg -l > inventory_$(hostname)_packages.txt   # Debian/Ubuntu
rpm -qa > inventory_$(hostname)_packages.txt    # RHEL/CentOS

# Raccolta delle informazioni di rete
ip addr show > inventory_$(hostname)_network.txt
ss -tulpn > inventory_$(hostname)_ports.txt

# Dimensione del database PostgreSQL
psql -U postgres -c "SELECT pg_size_pretty(pg_database_size('appdb'));"

# Job cron attivi
crontab -l > inventory_$(hostname)_cron.txt

# Certificati TLS in scadenza
echo | openssl s_client -connect <DOMAIN>:443 2>/dev/null | openssl x509 -noout -dates
```

**Nota di rollback:** Questo passaggio è puramente di raccolta dati e non modifica alcun sistema. Il "rollback" consiste semplicemente nell'archiviare i file di inventario senza ulteriori azioni. Nessun impatto sulla produzione.

---

## Passaggio 2: Progettazione dell'Architettura Cloud di Destinazione

**Dipendenza dal passaggio precedente:** Richiede l'inventario completo e la baseline di performance prodotti nel Passaggio 1. Senza questi dati non è possibile dimensionare correttamente le risorse cloud né mappare le dipendenze.

**Prerequisiti:**
- Inventario completo del Passaggio 1.
- Conoscenza dei servizi del provider cloud scelto.
- Budget approvato e stima dei costi (TCO).

**Descrizione:** Progettate l'architettura target. Definite la topologia di rete: VPC, subnet pubbliche e private su almeno due Availability Zone, tabelle di routing, gateway NAT e Internet Gateway. Scegliete i servizi gestiti: un servizio database gestito (es. Amazon RDS for PostgreSQL) al posto del database auto-gestito, un servizio di cache gestito (ElastiCache for Redis), un load balancer applicativo (ALB) e un orchestratore di container (ECS o EKS). Definite gli SLO target, la strategia di backup, e il modello di sicurezza (Security Group, IAM, segreti).

**Comandi da eseguire:**

```bash
# Validazione delle credenziali e della regione cloud
aws sts get-caller-identity
aws configure get region

# Verifica dei limiti di servizio (quota) per la regione
aws service-quotas list-service-quotas --service-code ec2 \
  --query "Quotas[?QuotaName=='Running On-Demand Standard instances']"

# Generazione di un diagramma dell'architettura come codice (esempio con un file Terraform di skeleton)
mkdir -p infra/ && cd infra/
terraform init
```

**Nota di rollback:** Il passaggio produce solo documenti di progettazione e file di configurazione non applicati. Per annullare, eliminate i file di progetto. Nessuna risorsa è stata creata, quindi nessun impatto sulla produzione né costi sostenuti.

---

## Passaggio 3: Provisioning della Rete e dell'Infrastruttura di Base nel Cloud

**Dipendenza dal passaggio precedente:** Richiede il progetto architetturale approvato del Passaggio 2. La topologia di rete (CIDR, numero di subnet, AZ) definita nel progetto viene tradotta direttamente in risorse in questo passaggio.

**Prerequisiti:**
- Progetto architetturale approvato (Passaggio 2).
- Strumento di Infrastructure as Code installato (Terraform/CloudFormation).
- Backend remoto per lo stato di Terraform (es. bucket S3 + tabella DynamoDB per il lock).

**Descrizione:** Create l'infrastruttura di rete fondamentale tramite IaC, in modo che sia riproducibile e versionata. Questo include VPC, subnet, gateway, tabelle di routing e i Security Group di base. Non distribuite ancora applicazioni o database: solo lo scheletro di rete e identità (ruoli IAM).

**Comandi da eseguire:**

```bash
cd infra/

# Verifica del piano prima dell'applicazione
terraform plan -out=network.tfplan

# Applicazione dell'infrastruttura di rete
terraform apply network.tfplan

# Verifica della creazione della VPC
aws ec2 describe-vpcs --filters "Name=tag:Project,Values=migration" \
  --query "Vpcs[].VpcId" --output text

# Verifica delle subnet create
aws ec2 describe-subnets --filters "Name=vpc-id,Values=<VPC_ID>" \
  --query "Subnets[].{ID:SubnetId,AZ:AvailabilityZone,CIDR:CidrBlock}" --output table
```

**Nota di rollback:** Poiché l'infrastruttura è gestita con IaC, il rollback è pulito ed esplicito:

```bash
terraform destroy -target=aws_vpc.main
```

Dato che nessun traffico di produzione transita ancora attraverso questa rete, la distruzione non ha impatto sull'applicazione live. Conservate lo stato di Terraform per audit.

---

## Passaggio 4: Stabilire la Connettività Ibrida tra On-Premise e Cloud

**Dipendenza dal passaggio precedente:** Richiede la VPC e le subnet operative create nel Passaggio 3. Il tunnel VPN o il collegamento dedicato terminano all'interno di questa VPC e necessitano dei suoi range CIDR e del Virtual Private Gateway.

**Prerequisiti:**
- VPC operativa (Passaggio 3).
- Accesso amministrativo al firewall/router on-premise.
- IP pubblico statico del gateway on-premise.
- Coordinamento con il team di rete on-premise.

**Descrizione:** Per consentire una migrazione dei dati sicura e una fase ibrida, stabilite una connessione privata tra il data center e il cloud: una VPN site-to-site IPsec (rapida da configurare) oppure un collegamento dedicato (Direct Connect / ExpressRoute) per volumi elevati. Configurate il routing in modo che i due ambienti possano comunicare sui range IP privati. Verificate la latenza e il throughput del collegamento.

**Comandi da eseguire:**

```bash
# Creazione del Customer Gateway (lato cloud)
aws ec2 create-customer-gateway --type ipsec.1 \
  --public-ip <ON_PREM_PUBLIC_IP> --bgp-asn 65000

# Creazione del Virtual Private Gateway e collegamento alla VPC
aws ec2 create-vpn-gateway --type ipsec.1
aws ec2 attach-vpn-gateway --vpn-gateway-id <VGW_ID> --vpc-id <VPC_ID>

# Test di connettività dopo la configurazione del tunnel (da un host on-prem)
ping -c 4 <CLOUD_PRIVATE_IP>
mtr --report --report-cycles 10 <CLOUD_PRIVATE_IP>

# Test del throughput del tunnel
iperf3 -c <CLOUD_PRIVATE_IP> -t 30
```

**Nota di rollback:** Per annullare la connettività ibrida senza impatto sulla produzione:

```bash
aws ec2 detach-vpn-gateway --vpn-gateway-id <VGW_ID> --vpc-id <VPC_ID>
aws ec2 delete-vpn-connection --vpn-connection-id <VPN_CONN_ID>
```

Rimuovete le rotte statiche aggiunte sul router on-premise. Poiché l'applicazione continua a girare interamente on-prem, la rimozione del tunnel non causa downtime.

---

## Passaggio 5: Provisioning dei Servizi Dati Gestiti nel Cloud

**Dipendenza dal passaggio precedente:** Richiede la connettività ibrida del Passaggio 4. L'istanza di database gestita deve risiedere in subnet private raggiungibili dall'ambiente on-premise attraverso il tunnel, per consentire la replica dei dati nel passaggio successivo.

**Prerequisiti:**
- Connettività ibrida funzionante (Passaggio 4).
- Versione di PostgreSQL on-prem nota (per compatibilità di versione).
- Segreti del database gestiti in un secret manager.

**Descrizione:** Effettuate il provisioning del database gestito (RDS PostgreSQL), del cluster di cache (ElastiCache for Redis) e di ogni altro datastore gestito. Configurate dimensione delle istanze in base alla baseline del Passaggio 1, storage con margine di crescita, Multi-AZ per l'alta disponibilità, finestre di backup e parametri (parameter group) coerenti con la configurazione on-prem. Abilitate la crittografia at-rest e in-transit. Configurate i Security Group per permettere il traffico solo dalle subnet applicative e dal range on-prem.

**Comandi da eseguire:**

```bash
# Subnet group per RDS
aws rds create-db-subnet-group --db-subnet-group-name app-db-subnet \
  --db-subnet-group-description "App DB" --subnet-ids <SUBNET_A> <SUBNET_B>

# Creazione dell'istanza RDS PostgreSQL (Multi-AZ, crittografata)
aws rds create-db-instance \
  --db-instance-identifier app-prod-db \
  --db-instance-class db.r6g.xlarge \
  --engine postgres --engine-version 15.4 \
  --allocated-storage 200 --storage-encrypted --multi-az \
  --master-username appadmin \
  --master-user-password "$(aws secretsmanager get-secret-value --secret-id db/master --query SecretString --output text)" \
  --db-subnet-group-name app-db-subnet --vpc-security-group-ids <SG_DB>

# Verifica dello stato (attendere 'available')
aws rds describe-db-instances --db-instance-identifier app-prod-db \
  --query "DBInstances[0].DBInstanceStatus"

# Test di connettività dal database on-prem verso RDS
psql -h <RDS_ENDPOINT> -U appadmin -d postgres -c "SELECT version();"
```

**Nota di rollback:** Per annullare il provisioning dei datastore:

```bash
aws rds delete-db-instance --db-instance-identifier app-prod-db \
  --skip-final-snapshot --delete-automated-backups
aws elasticache delete-cache-cluster --cache-cluster-id app-redis
```

Nessun dato di produzione è ancora stato migrato e il database on-prem rimane la fonte autorevole; pertanto l'impatto è nullo.

---

## Passaggio 6: Replica Iniziale dei Dati (Bulk Load)

**Dipendenza dal passaggio precedente:** Richiede l'istanza RDS disponibile e raggiungibile creata nel Passaggio 5. La replica dei dati ha come destinazione esattamente quell'endpoint database e quelle credenziali.

**Prerequisiti:**
- RDS disponibile e raggiungibile (Passaggio 5).
- Finestra di manutenzione concordata o capacità di eseguire un dump consistente sotto carico.
- Spazio su disco sufficiente per i file di dump intermedi.
- Strumento di migrazione (pg_dump/pg_restore o AWS DMS).

**Descrizione:** Eseguite il caricamento iniziale completo dei dati storici. Per database di dimensioni moderate, usate un dump logico consistente; per database grandi o per minimizzare il downtime, usate uno strumento di replica continua (AWS DMS) con full load seguito da Change Data Capture (CDC). In questo passaggio eseguite solo il full load iniziale. Validate il conteggio delle righe per le tabelle principali al termine.

**Comandi da eseguire:**

```bash
# Dump consistente dal database on-prem
pg_dump -h <ON_PREM_DB> -U appadmin -d appdb -Fc -j 4 -f appdb.dump

# Restore verso RDS
pg_restore -h <RDS_ENDPOINT> -U appadmin -d appdb -j 4 --no-owner appdb.dump

# Validazione: confronto del conteggio righe sulle tabelle critiche
for t in users orders payments; do
  echo "Tabella: $t"
  psql -h <ON_PREM_DB> -U appadmin -d appdb -tc "SELECT count(*) FROM $t;"
  psql -h <RDS_ENDPOINT> -U appadmin -d appdb -tc "SELECT count(*) FROM $t;"
done
```

**Nota di rollback:** Il full load scrive solo nel database cloud, che non è ancora in uso. Per annullare:

```bash
psql -h <RDS_ENDPOINT> -U appadmin -d postgres -c "DROP DATABASE appdb;"
psql -h <RDS_ENDPOINT> -U appadmin -d postgres -c "CREATE DATABASE appdb;"
```

Il database on-prem non viene modificato in alcun modo. Nessun impatto sulla produzione.

---

## Passaggio 7: Replica Continua (CDC) e Sincronizzazione Permanente

**Dipendenza dal passaggio precedente:** Richiede il full load iniziale completato e validato nel Passaggio 6. Il Change Data Capture parte dal punto temporale (LSN/posizione) catturato all'inizio del full load, garantendo continuità senza perdita di transazioni.

**Prerequisiti:**
- Full load completato e validato (Passaggio 6).
- WAL/logical replication abilitato sul database on-prem (`wal_level = logical`).
- Task di replica (AWS DMS) o slot di replica logica configurati.

**Descrizione:** Avviate la replica continua in modo che ogni modifica applicata al database on-prem venga propagata in tempo quasi reale verso RDS. Questo mantiene i due ambienti sincronizzati durante la fase ibrida, riducendo drasticamente il downtime al momento del cutover. Monitorate il lag di replica e risolvete eventuali conflitti o tabelle senza chiave primaria.

**Comandi da eseguire:**

```bash
# Avvio del task DMS in modalità full-load-and-cdc già predisposto
aws dms start-replication-task \
  --replication-task-arn <TASK_ARN> \
  --start-replication-task-type resume-processing

# Monitoraggio del lag di replica
aws dms describe-replication-tasks \
  --filters Name=replication-task-arn,Values=<TASK_ARN> \
  --query "ReplicationTasks[0].ReplicationTaskStats"

# In alternativa, con replica logica nativa: stato dello slot
psql -h <ON_PREM_DB> -U appadmin -d appdb \
  -c "SELECT slot_name, active, restart_lsn FROM pg_replication_slots;"
```

**Nota di rollback:** Per fermare la replica senza conseguenze sulla produzione:

```bash
aws dms stop-replication-task --replication-task-arn <TASK_ARN>
# Rimozione dello slot di replica logica per liberare i WAL on-prem
psql -h <ON_PREM_DB> -U appadmin -d appdb \
  -c "SELECT pg_drop_replication_slot('migration_slot');"
```

Importante: rimuovete lo slot per evitare un accumulo illimitato di WAL sul database on-prem. L'applicazione live continua a usare il database on-prem, quindi nessun impatto funzionale.

---

## Passaggio 8: Deploy del Livello Applicativo nel Cloud

**Dipendenza dal passaggio precedente:** Richiede la replica continua attiva del Passaggio 7. I container applicativi nel cloud devono potersi connettere a un database che riflette lo stato corrente della produzione, altrimenti i test funzionali successivi sarebbero invalidi.

**Prerequisiti:**
- Replica CDC attiva e con lag basso (Passaggio 7).
- Immagini dei container pubblicate in un registry (es. Amazon ECR).
- Definizioni dei servizi (task definition ECS o manifest Kubernetes).
- Variabili d'ambiente e segreti puntati verso gli endpoint cloud.

**Descrizione:** Distribuite i servizi applicativi e di front-end nel cloud, configurandoli per usare il database RDS e la cache ElastiCache. In questa fase l'applicazione cloud è attiva ma non riceve ancora traffico utente reale: gira in parallelo, in modalità "shadow"/staging. Configurate l'auto-scaling, gli health check, e l'integrazione con il sistema di gestione dei segreti.

**Comandi da eseguire:**

```bash
# Push dell'immagine nel registry
aws ecr get-login-password | docker login --username AWS --password-stdin <ECR_URL>
docker tag app:latest <ECR_URL>/app:latest
docker push <ECR_URL>/app:latest

# Aggiornamento del servizio ECS con la nuova task definition
aws ecs register-task-definition --cli-input-json file://taskdef.json
aws ecs update-service --cluster app-cluster --service app-svc \
  --task-definition app:LATEST --desired-count 3

# Verifica dello stato del deployment
aws ecs describe-services --cluster app-cluster --services app-svc \
  --query "services[0].deployments"
```

**Nota di rollback:** Per ritirare l'applicazione cloud:

```bash
aws ecs update-service --cluster app-cluster --service app-svc --desired-count 0
```

Poiché nessun traffico utente è ancora instradato verso il cloud, ridurre a zero le repliche non causa alcun impatto sull'esperienza degli utenti, che continuano a essere serviti dall'ambiente on-prem.

---

## Passaggio 9: Test, Validazione e Smoke Test in Ambiente Cloud

**Dipendenza dal passaggio precedente:** Richiede l'applicazione cloud distribuita e in esecuzione dal Passaggio 8. Non è possibile validare un sistema che non sia stato ancora deployato; i test puntano direttamente agli endpoint creati nel passaggio precedente.

**Prerequisiti:**
- Applicazione cloud in esecuzione (Passaggio 8).
- Suite di test automatici (smoke test, integrazione, carico).
- Endpoint di test interno (es. tramite host header o DNS privato) che non sia ancora pubblico.

**Descrizione:** Validate accuratamente l'ambiente cloud prima di esporlo agli utenti. Eseguite smoke test funzionali sui percorsi critici (login, checkout, scrittura sul DB), test di integrazione con i servizi esterni, e test di carico per confrontare le performance con la baseline del Passaggio 1. Verificate i log, le metriche, gli allarmi e i percorsi di lettura/scrittura sul database replicato. Eseguite un test di disaster recovery (failover Multi-AZ).

**Comandi da eseguire:**

```bash
# Smoke test contro l'ALB interno
curl -s -H "Host: <DOMAIN>" https://<INTERNAL_ALB_DNS>/healthz
curl -s -H "Host: <DOMAIN>" https://<INTERNAL_ALB_DNS>/api/v1/status | jq .

# Test di carico comparativo
k6 run --vus 200 --duration 10m loadtest.js

# Verifica delle metriche (latenza target ALB)
aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB \
  --metric-name TargetResponseTime --start-time $(date -u -d '-1 hour' +%FT%TZ) \
  --end-time $(date -u +%FT%TZ) --period 300 --statistics p95 \
  --dimensions Name=LoadBalancer,Value=<ALB_ARN_SUFFIX>
```

**Nota di rollback:** I test sono operazioni di sola lettura o limitate a dati di test. Se i test falliscono, il rollback consiste nel non procedere al cutover (Passaggio 10) e nel correggere i problemi nell'ambiente cloud, mentre la produzione resta interamente on-prem. Nessun impatto sugli utenti reali.

---

## Passaggio 10: Cutover del Traffico (Switch DNS / Load Balancer)

**Dipendenza dal passaggio precedente:** Richiede la validazione completa e con esito positivo del Passaggio 9. Il cutover deve avvenire solo dopo che tutti gli smoke test e i test di carico hanno confermato la parità funzionale e prestazionale dell'ambiente cloud.

**Prerequisiti:**
- Validazione completa superata (Passaggio 9).
- TTL DNS ridotto in anticipo (es. a 60 secondi) almeno 24-48 ore prima.
- Finestra di manutenzione comunicata agli stakeholder e agli utenti.
- Piano di cutover passo-passo e team in standby.

**Descrizione:** Questo è il passaggio critico in cui il traffico di produzione viene spostato verso il cloud. Per minimizzare il rischio, adottate un approccio graduale: prima impostate il database on-prem in sola lettura (o ponete l'applicazione in modalità manutenzione brevissima), attendete che il lag di replica CDC arrivi a zero, promuovete RDS a fonte autorevole, quindi spostate il DNS (o aggiornate i pesi del bilanciatore) verso l'ALB cloud. Considerate un cutover canary (es. 5% -> 25% -> 100%) se l'architettura lo consente.

**Comandi da eseguire:**

```bash
# 1. Attendere lag di replica a zero
aws dms describe-replication-tasks --filters Name=replication-task-arn,Values=<TASK_ARN> \
  --query "ReplicationTasks[0].ReplicationTaskStats.CDCLatencyTarget"

# 2. Aggiornare il record DNS verso l'ALB cloud (Route 53, cutover ponderato)
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns-cutover.json

# 3. Verifica della propagazione DNS
dig +short <DOMAIN>
watch -n 5 "curl -s -o /dev/null -w '%{http_code}' https://<DOMAIN>/healthz"
```

**Nota di rollback:** Il rollback in questo passaggio deve essere immediato e provato in anticipo. Se emergono problemi entro la finestra:

```bash
# Ripristinare il record DNS verso il load balancer on-prem
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns-rollback.json
```

Poiché il TTL è stato ridotto, il traffico tornerà rapidamente all'on-prem. ATTENZIONE: se sono già state scritte transazioni nel cloud, il rollback richiede la riconciliazione dei dati (replica inversa cloud -> on-prem o riconciliazione manuale). Mantenete la replica inversa pronta per coprire questo scenario.

---

## Passaggio 11: Monitoraggio Post-Cutover e Stabilizzazione (Periodo di Hypercare)

**Dipendenza dal passaggio precedente:** Richiede che il cutover del traffico del Passaggio 10 sia stato eseguito e che il cloud stia ora servendo traffico di produzione reale. Il monitoraggio di stabilizzazione ha senso solo dopo che il traffico live è effettivamente nel cloud.

**Prerequisiti:**
- Cutover completato (Passaggio 10).
- Dashboard di osservabilità configurate (metriche, log, tracce).
- Allarmi su latenza, tasso di errore, saturazione di CPU/memoria e lag DB.
- Team di hypercare in turno per il periodo concordato (tipicamente 24-72 ore, poi monitoraggio esteso per 1-2 settimane).

**Descrizione:** Dopo il cutover, monitorate intensamente il sistema per individuare regressioni di performance, errori applicativi, problemi di connessione al database o costi anomali. Confrontate le metriche live con la baseline del Passaggio 1 e con i risultati dei test del Passaggio 9. Mantenete attiva la replica inversa verso l'on-prem come rete di sicurezza durante l'intero periodo di hypercare. Risolvete tempestivamente eventuali incidenti.

**Comandi da eseguire:**

```bash
# Monitoraggio del tasso di errore 5xx sull'ALB
aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB \
  --metric-name HTTPCode_Target_5XX_Count --period 60 --statistics Sum \
  --start-time $(date -u -d '-15 min' +%FT%TZ) --end-time $(date -u +%FT%TZ) \
  --dimensions Name=LoadBalancer,Value=<ALB_ARN_SUFFIX>

# Tail dei log applicativi
aws logs tail /ecs/app-svc --follow --since 15m

# Connessioni attive e performance del database
psql -h <RDS_ENDPOINT> -U appadmin -d appdb \
  -c "SELECT count(*) FROM pg_stat_activity;"
psql -h <RDS_ENDPOINT> -U appadmin -d appdb \
  -c "SELECT * FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;"
```

**Nota di rollback:** Durante il periodo di hypercare il rollback completo verso l'on-prem rimane possibile: ripristinate il DNS verso l'on-prem (come nel Passaggio 10) e riconciliate i dati tramite la replica inversa ancora attiva. Questa finestra è l'ultima opportunità per un rollback a basso costo: non disattivate ancora le risorse on-premise.

---

## Passaggio 12: Decommissioning dell'Ambiente On-Premise e Chiusura del Progetto

**Dipendenza dal passaggio precedente:** Richiede il completamento con successo del periodo di stabilizzazione del Passaggio 11. Il decommissioning è autorizzato solo dopo che le metriche di hypercare confermano stabilità prolungata e che gli stakeholder hanno dato l'approvazione formale al "punto di non ritorno".

**Prerequisiti:**
- Periodo di hypercare concluso con esito positivo (Passaggio 11).
- Approvazione formale degli stakeholder per il decommissioning.
- Backup finale completo e verificato dei dati on-premise, archiviato in modo immutabile.
- Conferma che nessuna dipendenza esterna punti ancora ai sistemi on-prem.

**Descrizione:** Questo passaggio finale dismette l'infrastruttura on-premise non più necessaria e formalizza la chiusura del progetto. Prima di spegnere qualsiasi sistema, eseguite e verificate un backup finale dell'intero database e degli stati applicativi on-prem, conservandolo secondo le policy di retention e conformità. Interrompete la replica continua (CDC e replica inversa), rimuovete i tunnel di rete ibridi, aggiornate la documentazione e il CMDB, e procedete allo spegnimento controllato dei server on-prem.

**Comandi da eseguire:**

```bash
# Backup finale immutabile del database on-prem
pg_dump -h <ON_PREM_DB> -U appadmin -d appdb -Fc -f final_onprem_backup.dump
aws s3 cp final_onprem_backup.dump s3://archive-bucket/final/ \
  --storage-class GLACIER

# Arresto della replica continua e rimozione degli slot
aws dms stop-replication-task --replication-task-arn <TASK_ARN>
aws dms delete-replication-task --replication-task-arn <TASK_ARN>
psql -h <ON_PREM_DB> -U appadmin -d appdb \
  -c "SELECT pg_drop_replication_slot('migration_slot');"

# Rimozione della connettività ibrida
aws ec2 delete-vpn-connection --vpn-connection-id <VPN_CONN_ID>

# Spegnimento controllato dei server on-prem (dopo verifica finale)
sudo systemctl stop app-service nginx postgresql
sudo shutdown -h +30 "Decommissioning programmato dei server on-prem"
```

**Nota di rollback:** Questo è il punto di non ritorno: dopo il decommissioning, il rollback verso l'on-prem non è più una semplice operazione di switch. L'unico percorso di ripristino è la ricostruzione dell'ambiente on-prem a partire dal backup finale immutabile archiviato (`final_onprem_backup.dump`). Pertanto, NON eseguite questo passaggio finché non avete piena fiducia nella stabilità dell'ambiente cloud. Conservate il backup finale per l'intero periodo di retention richiesto dalle policy di conformità.

---

## Conclusione

Questo runbook fornisce un percorso sequenziale e a basso rischio per migrare un'applicazione web di produzione dall'on-premise al cloud. La filosofia di fondo è la coesistenza ibrida: l'ambiente on-premise resta la fonte autorevole fino al Passaggio 10 (cutover) e la rete di sicurezza per il rollback fino al Passaggio 11, e viene dismesso solo al Passaggio 12 dopo prove inequivocabili di stabilità.

I principi chiave da ricordare:

1. **Validare prima di procedere:** Ogni passaggio dipende esplicitamente dal precedente; non saltate la validazione.
2. **Reversibilità per quanto possibile:** Ogni passaggio fino al cutover è progettato per essere reversibile senza impatto sulla produzione.
3. **Replica continua:** Il CDC minimizza il downtime e mantiene la coerenza dei dati.
4. **Hypercare:** Il monitoraggio intensivo post-cutover è essenziale prima di rendere il decommissioning irreversibile.
5. **Backup immutabili:** L'ultimo backup on-prem è la vostra unica assicurazione dopo il decommissioning.

Adattate i comandi, i tempi e le finestre di manutenzione alle specificità del vostro ambiente, e provate sempre l'intera procedura in staging prima di eseguirla in produzione.
