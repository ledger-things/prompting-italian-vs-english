# Runbook per la Migrazione di un'Applicazione Web di Produzione da Data Center On-Premise al Cloud

## Introduzione

Questo runbook descrive un processo strutturato e sequenziale in 12 passi per migrare un'applicazione web di produzione da un data center on-premise verso un'infrastruttura cloud (gli esempi assumono AWS, ma i principi sono applicabili anche ad Azure o GCP con gli opportuni adattamenti). L'obiettivo è ridurre al minimo i tempi di inattività, preservare l'integrità dei dati e garantire la possibilità di un rollback controllato in ogni fase.

Ogni passo è progettato per essere eseguito solo dopo il completamento e la validazione del passo precedente. Si presume che l'applicazione di esempio sia una classica architettura a tre livelli: un livello di presentazione (web server Nginx), un livello applicativo (un'applicazione containerizzata), e un livello dati (un database relazionale PostgreSQL). Le convenzioni di nomenclatura e gli strumenti vanno adattati al proprio contesto.

> **Avvertenza sulla sicurezza:** Tutti i comandi mostrati sono indicativi. Verificare sempre i parametri prima dell'esecuzione in produzione. Non eseguire mai operazioni distruttive senza un backup verificato. Mantenere sempre un canale di comunicazione attivo con il team durante l'intera finestra di migrazione.

---

## Passo 1 — Inventario, valutazione e definizione dell'ambito (Assessment)

**Dipendenza dal passo precedente:** Nessuna. Questo è il passo iniziale e fondante; tutti i passi successivi dipendono dall'accuratezza dell'inventario qui prodotto.

**Prerequisiti:**
- Accesso amministrativo in sola lettura a tutti i server on-premise coinvolti.
- Accesso ai sistemi di monitoraggio esistenti (es. Prometheus, Nagios, Zabbix) per ricavare le metriche storiche di utilizzo.
- Un foglio di calcolo o uno strumento di Configuration Management Database (CMDB) per registrare gli asset.
- Approvazione formale degli stakeholder per avviare il progetto di migrazione.

**Attività e comandi da eseguire:**

Raccogliere l'inventario hardware e software di ogni nodo:

```bash
# Risorse CPU e memoria
lscpu
free -h
# Spazio su disco e filesystem montati
df -hT
lsblk
# Pacchetti installati (sistemi basati su Debian/Ubuntu)
dpkg -l > inventario_pacchetti_$(hostname).txt
# Servizi attivi
systemctl list-units --type=service --state=running
# Porte in ascolto e dipendenze di rete
ss -tulpn
```

Mappare le connessioni di rete in uscita e in ingresso per individuare le dipendenze esterne:

```bash
# Connessioni attive per identificare integrazioni esterne
netstat -an | grep ESTABLISHED
# Verifica delle risoluzioni DNS utilizzate dall'applicazione
grep -r "http" /etc/myapp/config/ | grep -oE "https?://[^/\"]+"
```

Documentare la versione del database e la sua dimensione:

```bash
psql -U postgres -c "SELECT version();"
psql -U postgres -c "SELECT pg_size_pretty(pg_database_size('myapp_prod'));"
```

**Nota di rollback:** Questo passo è puramente analitico e non apporta modifiche ai sistemi. Non è necessario alcun rollback. In caso di dati raccolti incompleti, ripetere semplicemente la raccolta. Conservare comunque una copia dell'inventario sotto controllo di versione (Git) per poter confrontare lo stato nel tempo.

---

## Passo 2 — Definizione dell'architettura cloud di destinazione e dimensionamento

**Dipendenza dal passo precedente:** Dipende direttamente dall'inventario del Passo 1. Senza la conoscenza precisa delle risorse on-premise e delle dipendenze, non è possibile dimensionare correttamente l'ambiente cloud né stimare i costi.

**Prerequisiti:**
- Inventario completo prodotto nel Passo 1.
- Un account cloud con i permessi necessari (IAM) per la pianificazione.
- Conoscenza dei requisiti di compliance (es. GDPR, residenza dei dati) che vincolano la scelta delle region.

**Attività e comandi da eseguire:**

Definire il diagramma architetturale di destinazione: VPC, subnet pubbliche e private, gateway, bilanciatore di carico, gruppi di sicurezza, istanze di calcolo e database gestito.

Esplorare i tipi di istanza disponibili e selezionare quelli adatti in base alle metriche del Passo 1:

```bash
# Elenco dei tipi di istanza con relative caratteristiche
aws ec2 describe-instance-types \
  --query "InstanceTypes[].{Tipo:InstanceType,vCPU:VCpuInfo.DefaultVCpus,MemMiB:MemoryInfo.SizeInMiB}" \
  --output table
# Verifica delle region disponibili (per la compliance)
aws ec2 describe-regions --output table
```

Stimare i costi tramite lo strumento di pricing:

```bash
# Esempio: recupero del prezzo on-demand di un tipo di istanza
aws pricing get-products \
  --service-code AmazonEC2 \
  --filters "Type=TERM_MATCH,Field=instanceType,Value=m5.large" \
  --region us-east-1
```

Definire l'Infrastructure as Code (IaC) iniziale in formato Terraform, mantenuto in un repository dedicato.

**Nota di rollback:** Nessuna risorsa viene ancora creata. Il rollback consiste semplicemente nel revisionare il progetto architetturale. Conservare il documento di design e gli artefatti IaC in Git, in modo da poter tornare a una versione precedente del design se la revisione tecnica lo richiede.

---

## Passo 3 — Provisioning della rete e dell'infrastruttura di base nel cloud

**Dipendenza dal passo precedente:** Dipende dal design architetturale e dal codice IaC iniziale prodotti nel Passo 2. La topologia di rete deve essere definita prima di poter creare qualsiasi risorsa computazionale o di dati.

**Prerequisiti:**
- Design architetturale approvato (Passo 2).
- Terraform installato e configurato con le credenziali del cloud.
- Un backend remoto per lo stato di Terraform (es. un bucket S3 con DynamoDB per il locking) già predisposto.

**Attività e comandi da eseguire:**

Inizializzare e validare il codice Terraform:

```bash
cd infrastructure/network/
terraform init
terraform validate
terraform fmt -check
```

Generare e revisionare il piano prima di applicarlo:

```bash
terraform plan -out=network.tfplan
```

Dopo la revisione, applicare il piano per creare VPC, subnet, route table, internet gateway e NAT gateway:

```bash
terraform apply network.tfplan
```

Verificare la creazione delle risorse:

```bash
aws ec2 describe-vpcs --filters "Name=tag:Project,Values=migrazione-myapp"
aws ec2 describe-subnets --filters "Name=tag:Project,Values=migrazione-myapp"
```

**Nota di rollback:** Poiché l'infrastruttura è gestita con Terraform, il rollback è deterministico. In caso di problemi, eseguire:

```bash
terraform destroy -target=module.network
```

Trattandosi di sole risorse di rete vuote (nessun dato), la distruzione è sicura. Verificare però che nessuna risorsa successiva sia già stata agganciata a questa rete prima di distruggerla.

---

## Passo 4 — Provisioning del database gestito di destinazione

**Dipendenza dal passo precedente:** Dipende dalla rete creata nel Passo 3. Il database gestito deve essere collocato all'interno delle subnet private della VPC appena creata e protetto dai relativi gruppi di sicurezza.

**Prerequisiti:**
- Rete funzionante e verificata (Passo 3).
- Un subnet group dedicato al database già definito nell'IaC.
- Le credenziali del database memorizzate in un gestore di segreti (es. AWS Secrets Manager), mai in chiaro nel codice.

**Attività e comandi da eseguire:**

Creare il segreto con le credenziali:

```bash
aws secretsmanager create-secret \
  --name myapp/prod/db \
  --secret-string '{"username":"app_user","password":"GENERATA_IN_MODO_SICURO"}'
```

Applicare il modulo Terraform per il database gestito:

```bash
cd infrastructure/database/
terraform init
terraform plan -out=db.tfplan
terraform apply db.tfplan
```

Verificare la disponibilità dell'istanza e testare la connettività dalla rete privata (da un host bastion o da un'istanza temporanea):

```bash
aws rds describe-db-instances \
  --query "DBInstances[].{ID:DBInstanceIdentifier,Stato:DBInstanceStatus,Endpoint:Endpoint.Address}" \
  --output table

# Test di connettività (da un host all'interno della VPC)
psql -h <endpoint-rds> -U app_user -d postgres -c "SELECT 1;"
```

**Nota di rollback:** Se il provisioning fallisce o la configurazione è errata, distruggere il database con `terraform destroy -target=module.database`. **Attenzione:** in questa fase il database è vuoto, quindi la distruzione non comporta perdita di dati. Verificare di non distruggere accidentalmente un'istanza già popolata. Prima di qualsiasi rollback distruttivo in fasi successive, creare sempre uno snapshot manuale.

---

## Passo 5 — Replica dello schema e migrazione iniziale dei dati (carico storico)

**Dipendenza dal passo precedente:** Dipende dal database gestito di destinazione operativo (Passo 4). Senza un endpoint di destinazione raggiungibile e con lo schema vuoto pronto, non è possibile trasferire i dati.

**Prerequisiti:**
- Database di destinazione attivo (Passo 4).
- Backup completo e verificato del database on-premise.
- Connettività di rete tra on-premise e cloud (VPN site-to-site o Direct Connect) già stabilita e testata.
- Finestra di tempo sufficiente per il trasferimento del dump iniziale.

**Attività e comandi da eseguire:**

Effettuare prima un backup completo del database on-premise:

```bash
pg_dump -U postgres -Fc -d myapp_prod -f /backups/myapp_prod_$(date +%F).dump
# Verifica dell'integrità del dump
pg_restore --list /backups/myapp_prod_$(date +%F).dump | head
```

Esportare lo schema e importarlo nella destinazione:

```bash
# Estrazione del solo schema
pg_dump -U postgres --schema-only -d myapp_prod -f schema.sql
# Applicazione dello schema sul database cloud
psql -h <endpoint-rds> -U app_user -d myapp_prod -f schema.sql
```

Caricare i dati storici (carico iniziale "bulk"):

```bash
pg_restore -h <endpoint-rds> -U app_user -d myapp_prod --data-only \
  --jobs=4 /backups/myapp_prod_$(date +%F).dump
```

Verificare la coerenza dei conteggi di riga tra origine e destinazione:

```bash
# Esempio di confronto del conteggio righe per una tabella chiave
psql -U postgres -d myapp_prod -c "SELECT count(*) FROM ordini;"
psql -h <endpoint-rds> -U app_user -d myapp_prod -c "SELECT count(*) FROM ordini;"
```

**Nota di rollback:** Se il caricamento fallisce o i conteggi non corrispondono, troncare i dati nel database cloud e ripetere l'importazione. Il database on-premise rimane la fonte di verità autorevole e non viene toccato in questa fase, quindi il rischio per la produzione è nullo. Conservare il dump per poter ripetere il processo. Non promuovere mai il database cloud finché la validazione dei dati non è completa.

---

## Passo 6 — Configurazione della replica continua (Change Data Capture)

**Dipendenza dal passo precedente:** Dipende dal carico iniziale dei dati completato nel Passo 5. La replica continua serve a sincronizzare le modifiche avvenute dopo lo snapshot iniziale, quindi richiede che lo stato di base sia già presente nella destinazione.

**Prerequisiti:**
- Carico iniziale completato e validato (Passo 5).
- Replica logica abilitata sul database di origine (`wal_level = logical`).
- Permessi di replica per l'utente dedicato.
- Strumento di replica scelto (es. AWS Database Migration Service oppure replica logica nativa di PostgreSQL).

**Attività e comandi da eseguire:**

Verificare e abilitare la replica logica sull'origine (richiede riavvio se modificato):

```bash
psql -U postgres -c "SHOW wal_level;"
# Se necessario, impostare in postgresql.conf: wal_level = logical, poi riavviare
```

Creare la pubblicazione sull'origine:

```bash
psql -U postgres -d myapp_prod -c "CREATE PUBLICATION migrazione_pub FOR ALL TABLES;"
```

Creare la sottoscrizione sulla destinazione:

```bash
psql -h <endpoint-rds> -U app_user -d myapp_prod -c \
"CREATE SUBSCRIPTION migrazione_sub \
 CONNECTION 'host=<ip-onprem> dbname=myapp_prod user=replica_user password=...' \
 PUBLICATION migrazione_pub WITH (copy_data = false);"
```

Monitorare il ritardo di replica (lag):

```bash
psql -U postgres -c "SELECT slot_name, active, restart_lsn FROM pg_replication_slots;"
psql -h <endpoint-rds> -U app_user -d myapp_prod -c \
"SELECT subname, received_lsn, latest_end_lsn FROM pg_stat_subscription;"
```

**Nota di rollback:** Per interrompere la replica senza impatti sull'origine, eliminare la sottoscrizione sulla destinazione e lo slot di replica sull'origine:

```bash
psql -h <endpoint-rds> -U app_user -d myapp_prod -c "DROP SUBSCRIPTION migrazione_sub;"
psql -U postgres -d myapp_prod -c "SELECT pg_drop_replication_slot('migrazione_sub');"
```

Questo riporta alla situazione del Passo 5 senza alcun impatto sui dati di produzione on-premise. Importante: rimuovere sempre gli slot di replica inattivi, perché altrimenti trattengono i segmenti WAL e possono saturare il disco dell'origine.

---

## Passo 7 — Costruzione e pubblicazione delle immagini applicative

**Dipendenza dal passo precedente:** Dipende dalla disponibilità del database replicato (Passi 5 e 6), poiché la build applicativa deve essere configurata per puntare, nei test successivi, all'endpoint del database cloud. La pipeline di build presuppone inoltre la rete e i registri creati nelle fasi precedenti.

**Prerequisiti:**
- Replica dei dati attiva (Passo 6).
- Un registro container nel cloud (es. Amazon ECR) creato.
- Codice sorgente dell'applicazione con un Dockerfile validato.
- Pipeline CI/CD configurata o accesso per build manuale.

**Attività e comandi da eseguire:**

Autenticarsi al registro container:

```bash
aws ecr get-login-password --region eu-west-1 | \
  docker login --username AWS --password-stdin <account>.dkr.ecr.eu-west-1.amazonaws.com
```

Costruire l'immagine e taggarla con la versione e il commit:

```bash
export VERSION=$(git rev-parse --short HEAD)
docker build -t myapp:$VERSION .
docker tag myapp:$VERSION <account>.dkr.ecr.eu-west-1.amazonaws.com/myapp:$VERSION
```

Eseguire una scansione di sicurezza dell'immagine prima della pubblicazione:

```bash
docker scout cves myapp:$VERSION
```

Pubblicare l'immagine sul registro:

```bash
docker push <account>.dkr.ecr.eu-west-1.amazonaws.com/myapp:$VERSION
```

Verificare la presenza nel registro:

```bash
aws ecr describe-images --repository-name myapp \
  --query "imageDetails[].imageTags" --output table
```

**Nota di rollback:** Le immagini sono immutabili e versionate. Il rollback consiste semplicemente nel non utilizzare il nuovo tag e nel mantenere il riferimento a un tag precedente valido. Per pulizia, è possibile eliminare un'immagine difettosa:

```bash
aws ecr batch-delete-image --repository-name myapp \
  --image-ids imageTag=$VERSION
```

Nessun impatto sulla produzione on-premise, che continua a funzionare con il proprio artefatto di deploy.

---

## Passo 8 — Deploy dell'applicazione nell'ambiente cloud (senza traffico produttivo)

**Dipendenza dal passo precedente:** Dipende dall'immagine applicativa pubblicata nel Passo 7 e dal database replicato dei Passi 5–6. Non è possibile distribuire l'applicazione senza un artefatto pubblicato e un backend dati raggiungibile.

**Prerequisiti:**
- Immagine pubblicata e scansionata (Passo 7).
- Manifest di deployment (es. definizioni ECS/Fargate o manifest Kubernetes) pronti.
- Secrets e variabili d'ambiente configurati nel gestore di segreti.

**Attività e comandi da eseguire:**

Distribuire il servizio applicativo (esempio con ECS):

```bash
# Aggiornamento della task definition con il nuovo tag immagine
aws ecs register-task-definition --cli-input-json file://task-definition.json
# Aggiornamento del servizio
aws ecs update-service --cluster myapp-cluster \
  --service myapp-service \
  --task-definition myapp:$VERSION \
  --desired-count 2
```

Verificare lo stato del rollout:

```bash
aws ecs describe-services --cluster myapp-cluster \
  --services myapp-service \
  --query "services[].deployments"
```

Eseguire uno smoke test interno verso l'endpoint privato dell'applicazione:

```bash
# Da un host all'interno della VPC
curl -sk https://<endpoint-interno>/healthz
curl -sk https://<endpoint-interno>/api/version
```

**Nota di rollback:** Riportare il servizio alla task definition precedente:

```bash
aws ecs update-service --cluster myapp-cluster \
  --service myapp-service \
  --task-definition myapp:<versione-precedente>
```

In alternativa, ridurre il `desired-count` a zero per fermare l'ambiente cloud. Poiché nessun traffico produttivo è ancora instradato qui, qualsiasi rollback è completamente trasparente per gli utenti finali.

---

## Passo 9 — Test funzionali, di carico e di sicurezza nell'ambiente cloud

**Dipendenza dal passo precedente:** Dipende dall'applicazione distribuita e funzionante nel Passo 8. I test richiedono un ambiente cloud completo e raggiungibile (anche se ancora non in produzione).

**Prerequisiti:**
- Applicazione distribuita e smoke test superato (Passo 8).
- Suite di test automatizzati (funzionali, integrazione).
- Strumento di test di carico (es. k6, JMeter, Locust).
- Baseline di performance ricavata dall'ambiente on-premise (dal Passo 1).

**Attività e comandi da eseguire:**

Eseguire la suite di test funzionali contro l'endpoint cloud:

```bash
export BASE_URL=https://<endpoint-cloud-staging>
npm run test:e2e
```

Eseguire un test di carico per confrontare le performance con la baseline:

```bash
k6 run --vus 100 --duration 10m load_test.js
```

Eseguire una verifica di sicurezza di base (configurazione TLS, header, porte esposte):

```bash
nmap -sV --script ssl-enum-ciphers -p 443 <endpoint-cloud>
curl -sI https://<endpoint-cloud> | grep -i "strict-transport-security"
```

Validare l'integrità dei dati replicati confrontando checksum o conteggi su tabelle critiche tra origine e destinazione.

**Nota di rollback:** Se i test rivelano regressioni di performance o funzionalità, non si procede alla fase di cutover. Si ritorna al Passo 7 o 8 per correggere build o configurazione. L'ambiente on-premise resta la produzione attiva, quindi non c'è alcun impatto utente. Documentare tutti i difetti in un registro e ripetere la validazione finché tutti i criteri di accettazione non sono soddisfatti.

---

## Passo 10 — Preparazione del cutover: DNS a bassa TTL, congelamento e finestra di manutenzione

**Dipendenza dal passo precedente:** Dipende dal superamento completo dei test del Passo 9. Il cutover può essere preparato solo dopo che l'ambiente cloud è stato validato come pronto per la produzione.

**Prerequisiti:**
- Tutti i test del Passo 9 superati e firmati dai responsabili.
- Comunicazione della finestra di manutenzione agli utenti e agli stakeholder.
- Accesso alla gestione DNS.
- Procedura di rollback documentata e provata in ambiente di staging.

**Attività e comandi da eseguire:**

Ridurre il TTL dei record DNS con largo anticipo (almeno 24–48 ore prima del cutover) per accelerare la propagazione successiva:

```bash
# Esempio con Route 53: impostare TTL a 60 secondi
aws route53 change-resource-record-sets --hosted-zone-id <zone-id> \
  --change-batch file://lower-ttl.json
# Verifica del TTL corrente
dig +nocmd app.example.com A +noall +answer
```

Stabilire un "code freeze": nessuna modifica al codice o ai dati al di fuori del processo di migrazione durante la finestra.

Preparare lo script di cutover e verificare che lo stato della replica abbia un lag prossimo allo zero:

```bash
psql -h <endpoint-rds> -U app_user -d myapp_prod -c \
"SELECT now() - pg_last_xact_replay_timestamp() AS lag_replica;"
```

**Nota di rollback:** A questo punto non è stata effettuata alcuna modifica irreversibile. Ripristinare il TTL ai valori originali se il cutover viene rimandato:

```bash
aws route53 change-resource-record-sets --hosted-zone-id <zone-id> \
  --change-batch file://restore-ttl.json
```

Annullare il code freeze e riprogrammare la finestra. La produzione on-premise rimane pienamente operativa.

---

## Passo 11 — Esecuzione del cutover: redirezione del traffico verso il cloud

**Dipendenza dal passo precedente:** Dipende dalla preparazione completata nel Passo 10 (TTL ridotto, code freeze attivo, lag di replica nullo). Questo è il passo critico in cui il traffico produttivo viene effettivamente spostato.

**Prerequisiti:**
- Finestra di manutenzione attiva.
- Lag di replica pari o prossimo a zero (verificato nel Passo 10).
- Team di migrazione e team di rollback in standby.
- Backup finale dell'origine appena prima del cutover.

**Attività e comandi da eseguire:**

Mettere l'applicazione on-premise in modalità di sola lettura o manutenzione per impedire nuove scritture:

```bash
# Esempio: attivazione della pagina di manutenzione su Nginx on-premise
touch /var/www/maintenance.flag
systemctl reload nginx
```

Attendere che la replica raggiunga la sincronizzazione completa (lag zero), poi promuovere il database cloud interrompendo la replica:

```bash
# Verifica finale del lag
psql -h <endpoint-rds> -U app_user -d myapp_prod -c \
"SELECT now() - pg_last_xact_replay_timestamp();"
# Promozione: interruzione della sottoscrizione di replica
psql -h <endpoint-rds> -U app_user -d myapp_prod -c "DROP SUBSCRIPTION migrazione_sub;"
```

Aggiornare il record DNS per puntare al bilanciatore di carico cloud:

```bash
aws route53 change-resource-record-sets --hosted-zone-id <zone-id> \
  --change-batch file://cutover-to-cloud.json
# Verifica della propagazione
dig +short app.example.com
```

Disattivare la modalità manutenzione e abilitare le scritture nel cloud.

**Nota di rollback:** Questo è il punto in cui il rollback è più delicato. Se entro la finestra emergono problemi gravi e nessuna scrittura è ancora avvenuta nel cloud, ripuntare immediatamente il DNS all'origine on-premise:

```bash
aws route53 change-resource-record-sets --hosted-zone-id <zone-id> \
  --change-batch file://rollback-to-onprem.json
rm /var/www/maintenance.flag
systemctl reload nginx
```

**Attenzione:** se invece sono già avvenute scritture sul database cloud, un rollback al database on-premise comporterebbe la perdita di quelle transazioni. In tal caso è necessaria una replica inversa (cloud → on-premise) per sincronizzare i dati prima di ripuntare il DNS. Per questo motivo la decisione di rollback va presa il prima possibile, idealmente prima di riabilitare le scritture.

---

## Passo 12 — Validazione post-migrazione, monitoraggio e dismissione dell'ambiente on-premise

**Dipendenza dal passo precedente:** Dipende dal cutover completato con successo nel Passo 11. La validazione finale e la dismissione possono avvenire solo dopo che il traffico produttivo è stabilmente servito dal cloud.

**Prerequisiti:**
- Cutover completato e traffico instradato verso il cloud (Passo 11).
- Sistemi di monitoraggio e alerting attivi sull'ambiente cloud.
- Periodo di osservazione concordato (in genere da alcuni giorni ad alcune settimane) prima della dismissione definitiva.

**Attività e comandi da eseguire:**

Validare il funzionamento end-to-end in produzione:

```bash
curl -s https://app.example.com/healthz
curl -s https://app.example.com/api/version
```

Monitorare metriche chiave (latenza, tasso di errore, utilizzo risorse) e confrontarle con la baseline on-premise:

```bash
aws cloudwatch get-metric-statistics \
  --namespace AWS/ApplicationELB \
  --metric-name TargetResponseTime \
  --start-time $(date -u -d '1 hour ago' +%FT%TZ) \
  --end-time $(date -u +%FT%TZ) \
  --period 300 --statistics Average
```

Verificare l'integrità completa dei dati con un confronto finale dei conteggi tra i due database. Conservare l'ambiente on-premise in stato di sola lettura per l'intero periodo di osservazione, come piano di rollback di emergenza.

Al termine del periodo di osservazione, e solo dopo conferma formale, procedere alla dismissione controllata:

```bash
# Snapshot finale dell'origine prima dello spegnimento, conservato per audit
pg_dump -U postgres -Fc -d myapp_prod -f /backups/finale_onprem.dump
# Spegnimento graduale dei servizi on-premise
systemctl stop myapp.service
systemctl stop nginx
```

**Nota di rollback:** Durante l'intero periodo di osservazione, l'ambiente on-premise rimane disponibile come ultima risorsa di rollback (con le avvertenze sulla sincronizzazione dei dati descritte nel Passo 11). Non eseguire la dismissione finale finché non si è certi della stabilità del cloud. Conservare gli snapshot finali e i backup per il periodo richiesto dalle policy di retention e di compliance, anche dopo lo spegnimento fisico dei server. La dismissione è l'unico passo irreversibile del runbook: eseguirla solo dopo molteplici conferme.

---

## Conclusioni

Questo runbook fornisce un percorso sequenziale e controllato per migrare un'applicazione web di produzione dal data center on-premise al cloud. La filosofia portante è la riduzione del rischio attraverso:

1. **Validazione progressiva:** ogni passo viene verificato prima di procedere al successivo, e ogni passo dipende esplicitamente dal completamento del precedente.
2. **Reversibilità:** fino al Passo 11 (cutover) e per gran parte del Passo 12, l'ambiente on-premise rimane la fonte di verità e consente un rollback sicuro.
3. **Automazione e ripetibilità:** l'uso di Infrastructure as Code e di immagini container immutabili rende l'intero processo deterministico e auditabile.
4. **Integrità dei dati:** il carico iniziale seguito dalla replica continua minimizza i tempi di inattività e garantisce la coerenza dei dati al momento del cutover.

Si raccomanda di eseguire una prova completa ("dry run") dell'intero processo in un ambiente di staging prima di applicarlo alla produzione, di mantenere una comunicazione costante tra tutti i team coinvolti e di documentare ogni deviazione dal piano. La migrazione al cloud non è solo un trasferimento tecnico, ma anche un'opportunità per rivedere le pratiche operative, la sicurezza e l'efficienza dei costi dell'applicazione.
