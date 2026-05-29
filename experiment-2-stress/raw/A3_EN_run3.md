# Runbook: Migrazione di un'Applicazione Web di Produzione da Data Center On-Premise al Cloud

## Introduzione

Questo runbook descrive in dettaglio la procedura completa per migrare un'applicazione web di produzione da un data center on-premise verso un ambiente cloud (gli esempi assumono AWS, ma i concetti sono adattabili a Azure, GCP o altri provider). La migrazione viene suddivisa in 12 passi sequenziali, ognuno dei quali deve essere completato e verificato prima di procedere al successivo. Ogni passo include i prerequisiti, i comandi da eseguire, una nota di rollback e una dipendenza esplicita dal passo precedente.

L'obiettivo è minimizzare i tempi di inattività (downtime), garantire l'integrità dei dati e mantenere sempre la possibilità di tornare allo stato precedente in caso di problemi. Si raccomanda di eseguire l'intera procedura prima in un ambiente di staging che replichi il più fedelmente possibile la produzione, e solo successivamente in produzione durante una finestra di manutenzione concordata con gli stakeholder.

**Convenzioni utilizzate:**
- I comandi mostrati sono esemplificativi e vanno adattati ai nomi di risorse, regioni e credenziali del proprio ambiente.
- Si presume l'uso di Infrastructure as Code (Terraform) e di un sistema di orchestrazione containerizzato dove possibile.
- Ogni passo deve produrre evidenze documentate (log, screenshot, output) da archiviare per audit e per eventuali rollback.

---

## Passo 1 — Inventario, Valutazione e Pianificazione

**Prerequisiti:**
- Accesso amministrativo completo all'ambiente on-premise (server applicativi, database, load balancer, firewall).
- Documentazione architetturale esistente (diagrammi di rete, dipendenze tra servizi).
- Un account cloud con i permessi necessari per creare risorse (IAM con policy adeguate).
- Strumenti di discovery installati: `nmap`, `lsof`, `netstat`, e accesso ai sistemi di monitoraggio.

**Dipendenza dal passo precedente:** Nessuna. Questo è il passo iniziale e funge da fondamento per tutti i passi successivi.

**Comandi da eseguire:**
```bash
# Censimento dei servizi in ascolto su ciascun server
sudo netstat -tulpn | tee inventory_$(hostname)_ports.txt
sudo lsof -i -P -n | grep LISTEN | tee inventory_$(hostname)_listen.txt

# Versioni del runtime e delle dipendenze
node --version; python3 --version; java -version 2>&1
dpkg -l | tee inventory_$(hostname)_packages.txt

# Dimensione del database e delle directory dati
du -sh /var/lib/mysql /var/www /opt/app 2>/dev/null | tee inventory_$(hostname)_disk.txt

# Mappatura delle dipendenze di rete in uscita
sudo ss -tnp | tee inventory_$(hostname)_outbound.txt
```

**Output atteso:** Un set di file di inventario per ogni host, che documenti porte, pacchetti, dimensioni dei dati e dipendenze. Da questi si redige un documento di assessment che classifica ogni componente come "rehost" (lift-and-shift), "replatform" o "refactor".

**Nota di rollback:** Questo passo è puramente di lettura e raccolta dati; non modifica alcun sistema, quindi non richiede rollback. Tuttavia, conservare l'inventario in un repository versionato: sarà il riferimento dello stato originale a cui tornare in caso di necessità nei passi successivi.

---

## Passo 2 — Preparazione dell'Account e della Rete Cloud

**Prerequisiti:**
- Completamento del Passo 1 con un inventario validato.
- CLI del provider cloud installata e configurata (`aws configure`).
- Terraform installato (versione >= 1.5) e un backend per lo stato remoto (es. bucket S3 + tabella DynamoDB per il locking).

**Dipendenza dal passo precedente:** Dipende dal Passo 1 perché la progettazione della rete (numero di subnet, CIDR, security group) si basa direttamente sulla mappatura delle porte e delle dipendenze di rete raccolte nell'inventario. Senza l'inventario, non è possibile dimensionare correttamente la VPC.

**Comandi da eseguire:**
```bash
# Inizializzazione del progetto Terraform
mkdir -p cloud-migration/network && cd cloud-migration/network
terraform init

# Validazione e pianificazione della VPC (file main.tf preparato in precedenza)
terraform validate
terraform plan -out=network.tfplan

# Applicazione: crea VPC, subnet pubbliche/private, NAT gateway, route table
terraform apply network.tfplan

# Verifica della creazione
aws ec2 describe-vpcs --filters "Name=tag:Project,Values=migration"
aws ec2 describe-subnets --filters "Name=tag:Project,Values=migration"
```

**Output atteso:** Una VPC funzionante con subnet pubbliche e private, Internet Gateway, NAT Gateway e security group che replicano le regole firewall on-premise identificate nel Passo 1.

**Nota di rollback:** Poiché l'infrastruttura è gestita con Terraform, il rollback è deterministico:
```bash
terraform destroy -target=aws_vpc.main
```
In alternativa, ripristinare lo stato precedente con `terraform apply` puntando a un commit precedente del codice. Dato che in questo passo non sono ancora presenti dati di produzione, la distruzione è sicura.

---

## Passo 3 — Configurazione di Identità, Accessi e Sicurezza

**Prerequisiti:**
- Completamento del Passo 2 con la rete cloud operativa.
- Elenco dei ruoli e dei principi di accesso usati on-premise.
- Definizione delle policy di sicurezza aziendali (least privilege, MFA obbligatoria).

**Dipendenza dal passo precedente:** Dipende dal Passo 2 perché i ruoli IAM, i gruppi di sicurezza applicativi e gli endpoint privati vengono associati alle subnet e alla VPC create. Le policy di rete (security group) definite qui fanno riferimento agli ID delle risorse generate nel passo precedente.

**Comandi da eseguire:**
```bash
# Creazione di un ruolo IAM per le istanze applicative
aws iam create-role --role-name app-server-role \
  --assume-role-policy-document file://trust-policy.json

aws iam attach-role-policy --role-name app-server-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore

# Creazione di un secret per le credenziali del database
aws secretsmanager create-secret --name prod/db/credentials \
  --secret-string '{"username":"app","password":"<GENERATA>"}'

# Abilitazione del logging degli accessi
aws cloudtrail create-trail --name migration-audit \
  --s3-bucket-name my-audit-logs-bucket
aws cloudtrail start-logging --name migration-audit
```

**Output atteso:** Ruoli IAM con privilegi minimi, secret gestiti centralmente (Secrets Manager o equivalente), e audit logging attivo. Le credenziali non devono mai essere hardcoded.

**Nota di rollback:** Rimuovere i ruoli e i secret creati:
```bash
aws iam detach-role-policy --role-name app-server-role --policy-arn <ARN>
aws iam delete-role --role-name app-server-role
aws secretsmanager delete-secret --secret-id prod/db/credentials --force-delete-without-recovery
aws cloudtrail delete-trail --name migration-audit
```
Documentare quali permessi erano attivi prima per poterli ricreare. Nessun dato di produzione è coinvolto, quindi il rollback è a basso rischio.

---

## Passo 4 — Provisioning dell'Infrastruttura di Calcolo e Storage

**Prerequisiti:**
- Completamento del Passo 3 con ruoli e policy di sicurezza definiti.
- AMI di base scelta o immagine container pubblicata in un registry (ECR).
- Dimensionamento delle istanze basato sulle metriche di utilizzo raccolte nel Passo 1.

**Dipendenza dal passo precedente:** Dipende dal Passo 3 perché le istanze di calcolo vengono lanciate con il ruolo IAM `app-server-role` e nei security group definiti. Senza i ruoli e le policy del passo precedente, le istanze non avrebbero i permessi per accedere ai secret né al sistema di logging.

**Comandi da eseguire:**
```bash
cd ../compute && terraform init

# Pianificazione: Auto Scaling Group, Launch Template, EBS volumes
terraform plan -out=compute.tfplan
terraform apply compute.tfplan

# Per workload containerizzati: creazione del cluster ECS/EKS
aws ecs create-cluster --cluster-name prod-app-cluster

# Verifica dello stato delle istanze
aws ec2 describe-instances --filters "Name=tag:Project,Values=migration" \
  --query 'Reservations[].Instances[].{ID:InstanceId,State:State.Name}'
```

**Output atteso:** Istanze di calcolo (o cluster container) in esecuzione, con volumi di storage allocati, collegate alle subnet private e ai ruoli IAM corretti. L'applicazione non è ancora deployata.

**Nota di rollback:**
```bash
terraform destroy -target=aws_autoscaling_group.app
aws ecs delete-cluster --cluster prod-app-cluster
```
A questo punto non esistono ancora dati persistenti dell'applicazione sui volumi, quindi la distruzione è sicura. Mantenere snapshot delle eventuali AMI personalizzate per ricostruzione rapida.

---

## Passo 5 — Replica dello Schema e Provisioning del Database Cloud

**Prerequisiti:**
- Completamento del Passo 4 con l'infrastruttura di calcolo pronta.
- Dump dello schema del database on-premise (senza dati, solo struttura).
- Scelta del servizio gestito (RDS, Aurora, Cloud SQL) e relativa dimensione.

**Dipendenza dal passo precedente:** Dipende dal Passo 4 perché il database cloud deve essere collocato nelle subnet private create e raggiungibile dalle istanze di calcolo provisionate. I security group del database autorizzano solo il traffico proveniente dai security group applicativi del Passo 4.

**Comandi da eseguire:**
```bash
# Estrazione dello schema dall'on-premise
mysqldump --no-data --routines --triggers -u root -p appdb > schema.sql

# Creazione dell'istanza RDS
aws rds create-db-instance \
  --db-instance-identifier prod-app-db \
  --db-instance-class db.r6g.xlarge \
  --engine mysql --allocated-storage 200 \
  --db-subnet-group-name migration-db-subnet \
  --vpc-security-group-ids sg-xxxxxxxx \
  --master-username admin --manage-master-user-password

# Attesa della disponibilità
aws rds wait db-instance-available --db-instance-identifier prod-app-db

# Caricamento dello schema
mysql -h <RDS_ENDPOINT> -u admin -p appdb < schema.sql
```

**Output atteso:** Un database cloud gestito, con lo schema replicato ma senza dati di produzione. Backup automatici e Multi-AZ abilitati per l'alta disponibilità.

**Nota di rollback:**
```bash
aws rds delete-db-instance --db-instance-identifier prod-app-db \
  --skip-final-snapshot
```
Poiché contiene solo lo schema e nessun dato, la cancellazione è reversibile semplicemente ricaricando `schema.sql`. Nel passo successivo, in cui arriveranno i dati, la nota di rollback diventerà più stringente.

---

## Passo 6 — Migrazione Iniziale dei Dati (Carico Bulk)

**Prerequisiti:**
- Completamento del Passo 5 con il database cloud e lo schema pronti.
- Finestra di manutenzione o uso di strumenti di replica continua (AWS DMS) per evitare downtime.
- Verifica della connettività di rete tra on-premise e cloud (VPN o Direct Connect attiva).

**Dipendenza dal passo precedente:** Dipende dal Passo 5 perché i dati possono essere caricati solo dopo che lo schema di destinazione è stato creato. Caricare dati senza lo schema corrispondente causerebbe errori di vincoli e tipi.

**Comandi da eseguire:**
```bash
# Backup completo coerente dell'on-premise
mysqldump --single-transaction --quick --routines \
  -u root -p appdb | gzip > appdb_full_$(date +%F).sql.gz

# Trasferimento sicuro verso un'istanza bastion nel cloud
scp appdb_full_*.sql.gz ec2-user@<BASTION_IP>:/data/

# Caricamento nel database cloud
gunzip < appdb_full_*.sql.gz | mysql -h <RDS_ENDPOINT> -u admin -p appdb

# Verifica del conteggio righe per le tabelle critiche
mysql -h <RDS_ENDPOINT> -u admin -p -e \
  "SELECT table_name, table_rows FROM information_schema.tables \
   WHERE table_schema='appdb';"
```

**Output atteso:** Tutti i dati di produzione caricati nel database cloud, con conteggi delle righe che corrispondono a quelli dell'origine. Questa è la prima sincronizzazione di massa.

**Nota di rollback:** Prima del caricamento, creare uno snapshot del database cloud vuoto:
```bash
aws rds create-db-snapshot --db-instance-identifier prod-app-db \
  --db-snapshot-identifier pre-data-load
```
In caso di corruzione del carico, ripristinare lo snapshot. **Importante:** l'origine on-premise rimane intatta e autoritativa in questa fase, quindi nessun dato viene perso. Non scrivere mai sul cloud da utenti reali finché non si arriva al cutover.

---

## Passo 7 — Configurazione della Replica Continua (CDC)

**Prerequisiti:**
- Completamento del Passo 6 con il carico bulk iniziale eseguito.
- Binary logging abilitato sul database on-premise (`log_bin = ON`).
- AWS DMS o uno strumento di Change Data Capture configurato.

**Dipendenza dal passo precedente:** Dipende dal Passo 6 perché la replica continua (CDC) parte dal punto in cui si è concluso il carico bulk: il task DMS usa la posizione del binlog registrata al momento del dump per applicare solo le modifiche incrementali successive, evitando duplicazioni o perdite.

**Comandi da eseguire:**
```bash
# Creazione degli endpoint di origine e destinazione in DMS
aws dms create-endpoint --endpoint-identifier src-onprem \
  --endpoint-type source --engine-name mysql \
  --server-name <ONPREM_IP> --port 3306 \
  --username repl --password <PWD>

aws dms create-endpoint --endpoint-identifier tgt-rds \
  --endpoint-type target --engine-name mysql \
  --server-name <RDS_ENDPOINT> --port 3306 \
  --username admin --password <PWD>

# Creazione e avvio del task di replica CDC
aws dms create-replication-task \
  --replication-task-identifier cdc-task \
  --migration-type cdc \
  --table-mappings file://table-mappings.json

aws dms start-replication-task --replication-task-arn <ARN> \
  --start-replication-task-type start-replication

# Monitoraggio del lag di replica
aws dms describe-replication-tasks --query \
  'ReplicationTasks[].ReplicationTaskStats'
```

**Output atteso:** Un task CDC attivo che mantiene il database cloud sincronizzato con l'on-premise in tempo quasi reale, con un lag misurabile e prossimo allo zero.

**Nota di rollback:** Per annullare la replica:
```bash
aws dms stop-replication-task --replication-task-arn <ARN>
aws dms delete-replication-task --replication-task-arn <ARN>
```
Se il rollback è necessario, l'on-premise resta la fonte di verità. Poiché la replica è unidirezionale (onprem → cloud), fermarla non danneggia i dati di origine. Riportare il database cloud allo snapshot `pre-data-load` se i dati replicati risultano incoerenti.

---

## Passo 8 — Deployment dell'Applicazione nell'Ambiente Cloud

**Prerequisiti:**
- Completamento del Passo 7 con la replica dati attiva e sincronizzata.
- Artefatti applicativi (immagini container o pacchetti) pubblicati nel registry.
- Variabili d'ambiente e secret puntati al database cloud (via Secrets Manager dal Passo 3).

**Dipendenza dal passo precedente:** Dipende dal Passo 7 perché l'applicazione deployata nel cloud deve connettersi a un database che contiene dati attuali e sincronizzati. Se la replica continua non fosse attiva, l'applicazione cloud opererebbe su dati obsoleti rispetto alla produzione on-premise.

**Comandi da eseguire:**
```bash
# Push dell'immagine nel registry
docker tag app:latest <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com/app:v1
aws ecr get-login-password | docker login --username AWS \
  --password-stdin <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com
docker push <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com/app:v1

# Aggiornamento del servizio ECS con la nuova task definition
aws ecs register-task-definition --cli-input-json file://taskdef.json
aws ecs update-service --cluster prod-app-cluster \
  --service app-service --task-definition app:1 --desired-count 3

# Verifica del rollout
aws ecs wait services-stable --cluster prod-app-cluster --services app-service
```

**Output atteso:** L'applicazione in esecuzione nel cloud, connessa al database replicato, ma non ancora esposta agli utenti finali (il traffico pubblico è ancora servito dall'on-premise).

**Nota di rollback:** Scalare a zero il servizio cloud senza toccare l'on-premise:
```bash
aws ecs update-service --cluster prod-app-cluster \
  --service app-service --desired-count 0
```
Dato che il traffico di produzione non è ancora stato spostato, fermare l'applicazione cloud non ha impatto sugli utenti. Conservare la task definition precedente per re-deploy rapido.

---

## Passo 9 — Test di Validazione e Smoke Test nell'Ambiente Cloud

**Prerequisiti:**
- Completamento del Passo 8 con l'applicazione cloud in esecuzione.
- Suite di test automatizzati (smoke test, test di integrazione, test di carico).
- Un endpoint di test interno o un record DNS temporaneo per raggiungere l'ambiente cloud.

**Dipendenza dal passo precedente:** Dipende dal Passo 8 perché i test di validazione possono essere eseguiti solo contro un'applicazione effettivamente deployata e funzionante nel cloud. I test verificano che il deployment del passo precedente sia corretto end-to-end.

**Comandi da eseguire:**
```bash
# Health check di base
curl -fsS https://cloud-staging.example.com/healthz

# Esecuzione della suite di smoke test
pytest tests/smoke/ --base-url=https://cloud-staging.example.com \
  --junitxml=smoke-results.xml

# Test di carico per validare la capacità
k6 run --vus 100 --duration 5m loadtest.js

# Verifica della coerenza dei dati tra onprem e cloud
python3 scripts/data_consistency_check.py \
  --source <ONPREM> --target <RDS_ENDPOINT>
```

**Output atteso:** Tutti i test superati: funzionalità corrette, performance entro i SLA, e coerenza dei dati confermata tra origine e destinazione. Eventuali discrepanze devono essere risolte prima di procedere.

**Nota di rollback:** I test sono non distruttivi (in sola lettura o con dati di test isolati). Se i test falliscono, **non si procede al cutover**: si rimane nello stato in cui l'on-premise serve il traffico. Correggere i problemi e ripetere dal Passo 8 se necessario. Nessun rollback infrastrutturale è richiesto, ma documentare i fallimenti.

---

## Passo 10 — Cutover del Traffico (Switch DNS / Load Balancer)

**Prerequisiti:**
- Completamento del Passo 9 con tutti i test di validazione superati.
- TTL DNS ridotto a un valore basso (60 secondi) almeno 24-48 ore prima.
- Approvazione formale degli stakeholder e finestra di manutenzione attiva.
- Lag di replica CDC verificato prossimo a zero.

**Dipendenza dal passo precedente:** Dipende dal Passo 9 perché il cutover del traffico verso il cloud deve avvenire solo dopo che la validazione completa ha dimostrato che l'ambiente cloud è funzionante e i dati sono coerenti. Spostare il traffico senza la validazione del passo precedente esporrebbe gli utenti a un sistema non verificato.

**Comandi da eseguire:**
```bash
# Mettere l'applicazione on-premise in modalità sola lettura per coerenza finale
ssh onprem-app "touch /opt/app/MAINTENANCE_READONLY"

# Attendere che il lag di replica raggiunga lo zero
aws dms describe-replication-tasks --query \
  'ReplicationTasks[].ReplicationTaskStats.FullLoadProgressPercent'

# Aggiornare il record DNS per puntare al load balancer cloud (Route 53)
aws route53 change-resource-record-sets \
  --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns-cutover.json

# Verifica della propagazione
dig +short app.example.com
curl -fsS https://app.example.com/healthz
```

**Output atteso:** Il traffico degli utenti reali viene servito dall'ambiente cloud. Il DNS punta al load balancer cloud e l'applicazione risponde correttamente.

**Nota di rollback:** Questo è il punto più critico. Il rollback consiste nel ripristinare il record DNS verso l'on-premise:
```bash
aws route53 change-resource-record-sets \
  --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns-rollback.json
ssh onprem-app "rm /opt/app/MAINTENANCE_READONLY"
```
Poiché l'on-premise è rimasto in modalità sola lettura (non spento), può tornare operativo rapidamente. **Attenzione:** qualsiasi scrittura avvenuta nel cloud dopo il cutover dovrà essere riconciliata manualmente verso l'on-premise se si esegue il rollback. Per questo si raccomanda di osservare attentamente per un periodo prima di considerare il cutover definitivo.

---

## Passo 11 — Monitoraggio Intensivo Post-Cutover (Hypercare)

**Prerequisiti:**
- Completamento del Passo 10 con il traffico spostato sul cloud.
- Dashboard di monitoraggio (CloudWatch, Grafana) configurate.
- Allarmi su latenza, tasso di errore, saturazione di CPU/memoria e lag del database.
- Team di reperibilità (on-call) attivo per la finestra di hypercare.

**Dipendenza dal passo precedente:** Dipende dal Passo 10 perché il monitoraggio post-cutover ha senso solo dopo che il traffico di produzione è effettivamente sull'ambiente cloud. È in questa fase che si osserva il comportamento reale sotto carico produttivo, confermando il successo del cutover del passo precedente.

**Comandi da eseguire:**
```bash
# Creazione di allarmi critici
aws cloudwatch put-metric-alarm --alarm-name high-5xx-rate \
  --metric-name HTTPCode_Target_5XX_Count --namespace AWS/ApplicationELB \
  --threshold 10 --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 --period 60 \
  --alarm-actions <SNS_TOPIC_ARN>

# Osservazione in tempo reale dei log applicativi
aws logs tail /ecs/app-service --follow

# Confronto delle metriche chiave con la baseline on-premise
aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB \
  --metric-name TargetResponseTime --start-time <T0> --end-time <T1> \
  --period 300 --statistics Average
```

**Output atteso:** Metriche stabili e dentro i parametri attesi: tasso di errore basso, latenza in linea con i SLA, nessun allarme critico. Il periodo di hypercare dura tipicamente da 24 a 72 ore.

**Nota di rollback:** Durante questa finestra, mantenere viva la possibilità di rollback descritta nel Passo 10 (DNS verso on-premise, replica inversa pronta). Se le metriche superano le soglie critiche e non sono risolvibili rapidamente, eseguire il rollback del DNS. **Mantenere l'infrastruttura on-premise accesa e in standby** per l'intera durata dell'hypercare: non smantellarla prematuramente.

---

## Passo 12 — Decommissionamento dell'On-Premise e Ottimizzazione Finale

**Prerequisiti:**
- Completamento del Passo 11 con un periodo di hypercare stabile e senza incidenti critici.
- Backup finale completo dell'ambiente on-premise archiviato in luogo sicuro.
- Approvazione formale per il decommissionamento da parte del business e della sicurezza.
- Verifica che tutti i flussi di dati, batch e integrazioni siano migrati.

**Dipendenza dal passo precedente:** Dipende dal Passo 11 perché il decommissionamento dell'on-premise può avvenire solo dopo un periodo di monitoraggio (hypercare) che abbia confermato la piena stabilità e affidabilità dell'ambiente cloud. Smantellare l'on-premise prima di tale conferma eliminerebbe l'unica via di rollback sicura.

**Comandi da eseguire:**
```bash
# Backup finale dell'on-premise prima dello spegnimento
mysqldump --single-transaction --routines -u root -p appdb \
  | gzip > final_onprem_backup_$(date +%F).sql.gz
aws s3 cp final_onprem_backup_*.sql.gz s3://archive-bucket/onprem-final/

# Arresto del task di replica CDC (non più necessario)
aws dms stop-replication-task --replication-task-arn <ARN>
aws dms delete-replication-task --replication-task-arn <ARN>

# Spegnimento graduale dei servizi on-premise (prima stop, poi destroy)
ssh onprem-app "sudo systemctl stop app.service"
ssh onprem-db "sudo systemctl stop mysql.service"

# Ottimizzazione cloud: revisione del rightsizing e abilitazione autoscaling
aws application-autoscaling register-scalable-target \
  --service-namespace ecs --resource-id service/prod-app-cluster/app-service \
  --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 3 --max-capacity 20

# Reimpostazione del TTL DNS a un valore normale
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns-normal-ttl.json
```

**Output atteso:** Ambiente on-premise spento (ma con backup archiviato), risorse cloud ottimizzate per costi e performance, autoscaling attivo, e replica disattivata. La migrazione è completata.

**Nota di rollback:** Questo è l'ultimo punto in cui un rollback all'on-premise è praticabile, ma solo se non si è ancora proceduto allo smantellamento fisico/hardware. Si raccomanda di **non distruggere fisicamente** l'hardware on-premise né cancellare i backup per un periodo di "raffreddamento" (tipicamente 30 giorni). In caso di necessità estrema, ripristinare il `final_onprem_backup` su nuovi server e ripuntare il DNS. Dopo il periodo di raffreddamento, e con conferma definitiva di stabilità, l'hardware può essere dismesso e le risorse di replica eliminate definitivamente.

---

## Conclusioni e Buone Pratiche Trasversali

Questo runbook ha descritto una migrazione progressiva e a rischio controllato, in cui l'ambiente on-premise rimane la fonte di verità fino al cutover (Passo 10) e in standby fino al decommissionamento finale (Passo 12). Alcuni principi trasversali da rispettare in tutti i passi:

1. **Reversibilità:** ogni passo è stato progettato con una via di rollback chiara. Non procedere mai a un passo successivo se quello corrente non è verificato.
2. **Documentazione:** archiviare output, log ed evidenze di ogni passo in un repository condiviso per audit e per facilitare eventuali rollback.
3. **Comunicazione:** mantenere informati gli stakeholder prima, durante e dopo ogni fase critica, soprattutto attorno al cutover.
4. **Sicurezza:** applicare il principio del privilegio minimo, gestire i secret centralmente e abilitare l'audit logging fin dal Passo 3.
5. **Idempotenza:** privilegiare strumenti come Terraform e DMS che consentono operazioni ripetibili e deterministiche, riducendo l'errore umano.
6. **Test prima della produzione:** eseguire l'intero runbook in staging prima di applicarlo in produzione.

Seguendo questi 12 passi in sequenza, rispettando le dipendenze esplicite e mantenendo sempre attiva la possibilità di rollback, la migrazione di un'applicazione web di produzione dall'on-premise al cloud può essere completata minimizzando i rischi e i tempi di inattività.
