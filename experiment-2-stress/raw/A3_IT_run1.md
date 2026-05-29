# Runbook di Migrazione: da Data Center On-Premise al Cloud

## Premessa e convenzioni

Questo runbook descrive la migrazione di un'applicazione web di produzione composta da un livello di front-end (server web Nginx), un livello applicativo (servizio basato su container), un database relazionale (PostgreSQL) e un livello di cache/coda (Redis). L'ambiente di destinazione è un cloud provider generico (i comandi mostrano `aws` come esempio, ma la struttura è trasferibile su Azure o GCP adattando i comandi CLI). Il principio guida è la **migrazione a rischio decrescente**: ogni passo prepara, valida e rende reversibile il successivo, evitando il "big bang" che rende impossibile il rollback.

Convenzioni adottate in tutto il documento:

- I comandi sono indicativi e vanno parametrizzati con i valori reali dell'ambiente (sostituire i segnaposto tra parentesi angolari, es. `<ID_VPC>`).
- Ogni passo dichiara esplicitamente la **dipendenza dal passo precedente**: un passo non può iniziare finché i criteri di uscita del passo precedente non sono soddisfatti e registrati nel ticket di change management.
- La finestra di manutenzione concordata è denominata `T0` (inizio cutover). Tutti i passi da 1 a 7 avvengono **prima** di `T0` senza impatto sul traffico di produzione; i passi 8-10 avvengono **durante** la finestra; i passi 11-12 avvengono **dopo**.
- Ogni rollback presuppone che l'ambiente on-premise resti integro e operativo fino al passo 12. Non si dismette nulla on-premise prima della stabilizzazione finale.

---

## Passo 1 — Inventario, baseline e congelamento dello scope

**Dipendenza dal passo precedente:** nessuna (passo iniziale). Questo passo costituisce il punto zero su cui tutti i passi successivi si fondano; senza una baseline approvata, nessun passo successivo può partire.

**Prerequisiti:**

- Accesso in sola lettura a tutti i nodi on-premise (front-end, app, database, cache).
- Un repository Git o uno strumento di documentazione dove versionare l'inventario.
- Approvazione formale del change advisory board (CAB) per avviare il progetto.
- Strumenti di osservazione già attivi (Prometheus/Grafana o equivalente) per catturare le metriche di riferimento.

**Comandi da eseguire:**

```bash
# Inventario dei pacchetti e delle versioni sul nodo applicativo
ssh app-onprem "dpkg -l > /tmp/pkg_inventory.txt && uname -a >> /tmp/pkg_inventory.txt"
scp app-onprem:/tmp/pkg_inventory.txt ./baseline/app_pkg_inventory.txt

# Versione del database e dimensione
ssh db-onprem "psql -U postgres -c 'SELECT version();' && \
  psql -U postgres -c \"SELECT pg_size_pretty(pg_database_size('appdb'));\"" \
  | tee ./baseline/db_version_size.txt

# Snapshot delle metriche di carico (richiede 7 giorni di storico)
curl -s 'http://prometheus.onprem:9090/api/v1/query_range?query=rate(http_requests_total[5m])&start=<START>&end=<END>&step=300' \
  > ./baseline/traffic_baseline.json

# Mappatura delle integrazioni esterne in uscita
ss -tunp | grep ESTAB > ./baseline/egress_connections.txt
```

**Nota di rollback:** questo passo è puramente conoscitivo e non modifica alcun sistema, quindi non richiede un rollback tecnico. Il "rollback" consiste nel sospendere il progetto e archiviare la baseline. Tuttavia, conservare la baseline è critico: tutti i criteri di successo dei passi futuri (latenza, throughput, dimensione dati) si misurano rispetto a questi numeri. Se la baseline è incompleta, ogni rollback successivo perde il proprio riferimento oggettivo.

**Criterio di uscita:** inventario completo committato nel repository, baseline delle metriche approvata dal CAB.

---

## Passo 2 — Progettazione e provisioning della rete di destinazione (landing zone)

**Dipendenza dal passo precedente:** richiede l'inventario delle integrazioni in uscita (`egress_connections.txt`) e la baseline di traffico prodotti al Passo 1, perché il dimensionamento delle subnet, le regole di sicurezza e la capacità del gateway dipendono direttamente dai flussi mappati. Non avviare il provisioning di rete senza la mappa delle dipendenze approvata.

**Prerequisiti:**

- Account cloud configurato con separazione tra ambienti (almeno `staging` e `production`).
- IAM/identità con privilegi di creazione rete ma seguendo il principio del minimo privilegio.
- Spazio di indirizzamento IP riservato che non collida con la rete on-premise (essenziale per la futura connettività ibrida).
- Strumento di Infrastructure as Code (Terraform consigliato) inizializzato.

**Comandi da eseguire:**

```bash
# Inizializzazione dello stato IaC
terraform init -backend-config="bucket=<TF_STATE_BUCKET>"

# Pianificazione della landing zone: VPC, subnet pubbliche/private, route table, NAT
terraform plan -var-file=environments/production.tfvars -out=network.plan

# Applicazione previa revisione
terraform apply network.plan

# Verifica della creazione del VPC
aws ec2 describe-vpcs --filters "Name=tag:Project,Values=migration" \
  --query 'Vpcs[].VpcId' --output text
```

**Nota di rollback:** la rete è creata interamente via IaC, quindi il rollback è deterministico:

```bash
terraform destroy -var-file=environments/production.tfvars -target=module.network
```

Poiché in questo passo non vi è ancora alcun dato né traffico di produzione, la distruzione della rete è priva di rischi per l'utenza. Verificare però che nessuna risorsa successiva sia già stata agganciata al VPC prima di distruggerlo, altrimenti il `destroy` fallirà per dipendenze pendenti.

**Criterio di uscita:** VPC, subnet, NAT gateway e route table creati e validati; ID delle risorse esportati come output Terraform per i passi successivi.

---

## Passo 3 — Connettività ibrida sicura tra on-premise e cloud

**Dipendenza dal passo precedente:** richiede il VPC e le subnet creati al Passo 2; il tunnel VPN o l'interconnessione dedicata si attestano sulle route table appena predisposte. Senza una rete di destinazione esistente non c'è alcun endpoint a cui collegare il tunnel.

**Prerequisiti:**

- Apparato VPN on-premise (o router perimetrale) con IP pubblico statico.
- Accordo con il team di rete on-premise sulle rotte da pubblicare.
- Finestra concordata per modifiche al firewall perimetrale on-premise.

**Comandi da eseguire:**

```bash
# Creazione del customer gateway lato cloud
aws ec2 create-customer-gateway --type ipsec.1 \
  --public-ip <IP_PUBBLICO_ONPREM> --bgp-asn 65000

# Creazione del virtual private gateway e associazione al VPC
aws ec2 create-vpn-gateway --type ipsec.1
aws ec2 attach-vpn-gateway --vpn-gateway-id <VGW_ID> --vpc-id <ID_VPC>

# Creazione della connessione VPN
aws ec2 create-vpn-connection --type ipsec.1 \
  --customer-gateway-id <CGW_ID> --vpn-gateway-id <VGW_ID>

# Test di raggiungibilità dopo la configurazione del tunnel lato on-prem
ping -c 4 <IP_PRIVATO_RISORSA_CLOUD>
traceroute <IP_PRIVATO_RISORSA_CLOUD>
```

**Nota di rollback:** il rollback consiste nello smontare la connessione VPN e ripristinare le regole di firewall on-premise allo stato precedente:

```bash
aws ec2 delete-vpn-connection --vpn-connection-id <VPN_ID>
aws ec2 detach-vpn-gateway --vpn-gateway-id <VGW_ID> --vpc-id <ID_VPC>
```

Ripristinare contestualmente la configurazione del firewall on-premise dal backup preso prima della modifica. Poiché in questa fase non passa ancora traffico di replica dati, lo smontaggio del tunnel non compromette l'integrità dei dati: interrompe solo la futura sincronizzazione.

**Criterio di uscita:** tunnel attivo e stabile (stato `UP` da entrambi i lati), latenza misurata e annotata, raggiungibilità bidirezionale verificata su una risorsa di test.

---

## Passo 4 — Replica e provisioning del livello dati nel cloud

**Dipendenza dal passo precedente:** richiede la connettività ibrida del Passo 3 perché la replica logica del database scorre attraverso il tunnel sicuro. Senza il canale privato, la replica esporrebbe dati sensibili su rete pubblica e violerebbe i requisiti di conformità.

**Prerequisiti:**

- Database gestito di destinazione (es. RDS PostgreSQL) creato con la **stessa versione maggiore** rilevata nella baseline del Passo 1.
- Utente di replica configurato on-premise con i privilegi `REPLICATION`.
- `wal_level = logical` abilitato sul database on-premise (richiede riavvio pianificato anticipato).
- Spazio sufficiente sul target stimato dalla dimensione registrata al Passo 1, con margine del 30%.

**Comandi da eseguire:**

```bash
# Sul database on-premise: creazione della publication
psql -U postgres -d appdb -c "CREATE PUBLICATION mig_pub FOR ALL TABLES;"

# Caricamento dello schema iniziale sul target via tunnel
pg_dump -s -U postgres -h db-onprem appdb | \
  psql -h <ENDPOINT_RDS> -U appadmin -d appdb

# Sul database target: creazione della subscription
psql -h <ENDPOINT_RDS> -U appadmin -d appdb -c \
  "CREATE SUBSCRIPTION mig_sub \
   CONNECTION 'host=db-onprem dbname=appdb user=replica password=<PWD>' \
   PUBLICATION mig_pub;"

# Monitoraggio del lag di replica
psql -h <ENDPOINT_RDS> -U appadmin -d appdb -c \
  "SELECT subname, received_lsn, latest_end_lsn FROM pg_stat_subscription;"
```

**Nota di rollback:** il rollback rimuove la replica senza toccare la sorgente di produzione:

```bash
psql -h <ENDPOINT_RDS> -U appadmin -d appdb -c "DROP SUBSCRIPTION mig_sub;"
psql -U postgres -d appdb -c "DROP PUBLICATION mig_pub;"
```

Il database on-premise rimane l'unica fonte autorevole (source of truth) durante tutta questa fase: la replica è unidirezionale (on-prem → cloud) e in sola lettura sul target, quindi annullarla non causa perdita di dati. Verificare che nessuna scrittura applicativa sia stata indirizzata al target prima del cutover, altrimenti il rollback richiede la riconciliazione manuale di quelle scritture.

**Criterio di uscita:** schema completo replicato, lag di replica stabile e prossimo allo zero, conteggio righe delle tabelle principali confrontato e coincidente tra sorgente e destinazione.

---

## Passo 5 — Containerizzazione e pubblicazione delle immagini applicative

**Dipendenza dal passo precedente:** richiede l'endpoint del database di destinazione creato al Passo 4, perché le immagini applicative vengono configurate (tramite variabili d'ambiente e secret) per puntare al nuovo livello dati durante i test. Senza un target dati raggiungibile, la validazione dell'immagine nel cloud non sarebbe rappresentativa.

**Prerequisiti:**

- Codice sorgente dell'applicazione con `Dockerfile` validato.
- Registry di container nel cloud (es. ECR) creato e accessibile.
- Pipeline CI configurata con accesso al registry.
- Gestore di secret (es. Secrets Manager) per credenziali database e chiavi API.

**Comandi da eseguire:**

```bash
# Build dell'immagine con tag immutabile basato sul commit
docker build -t app:$(git rev-parse --short HEAD) .

# Autenticazione al registry cloud
aws ecr get-login-password | docker login --username AWS \
  --password-stdin <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com

# Tag e push
docker tag app:$(git rev-parse --short HEAD) \
  <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com/app:$(git rev-parse --short HEAD)
docker push <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com/app:$(git rev-parse --short HEAD)

# Scansione vulnerabilità dell'immagine
aws ecr start-image-scan --repository-name app \
  --image-id imageTag=$(git rev-parse --short HEAD)
```

**Nota di rollback:** le immagini nel registry sono artefatti immutabili e versionati; il rollback consiste semplicemente nel non utilizzarle e, se necessario, nel ripristinare un tag precedente. Non c'è alcun impatto runtime perché in questo passo l'immagine non è ancora in esecuzione su traffico di produzione. Mantenere sempre almeno le ultime tre versioni nel registry per garantire un rollback applicativo rapido nei passi successivi:

```bash
# Riferimento al tag precedente noto-buono in caso di rollback futuro
aws ecr describe-images --repository-name app \
  --query 'sort_by(imageDetails,&imagePushedAt)[-3:].imageTags'
```

**Criterio di uscita:** immagine costruita, scansionata senza vulnerabilità critiche, pubblicata nel registry e taggata in modo immutabile.

---

## Passo 6 — Provisioning del livello applicativo e di cache nel cloud

**Dipendenza dal passo precedente:** richiede l'immagine pubblicata nel registry al Passo 5; l'orchestratore (ECS/Kubernetes) deve poter scaricare un'immagine esistente per istanziare i task. Senza un artefatto pubblicato, il deployment fallirebbe al pull.

**Prerequisiti:**

- Cluster di orchestrazione (ECS o EKS) predisposto nelle subnet private del Passo 2.
- Istanza di cache gestita (es. ElastiCache Redis) creata.
- Secret popolati nel gestore di secret (Passo 5).
- Definizione del servizio/deployment versionata in IaC.

**Comandi da eseguire:**

```bash
# Registrazione della task definition che referenzia l'immagine del Passo 5
aws ecs register-task-definition --cli-input-json file://taskdef.json

# Creazione del servizio con repliche multiple nelle subnet private
aws ecs create-service --cluster prod-cluster --service-name app-svc \
  --task-definition app:1 --desired-count 3 \
  --network-configuration "awsvpcConfiguration={subnets=[<SUBNET_A>,<SUBNET_B>],securityGroups=[<SG_APP>]}"

# Verifica della cache
redis-cli -h <ENDPOINT_ELASTICACHE> ping

# Verifica dello stato dei task
aws ecs describe-services --cluster prod-cluster --services app-svc \
  --query 'services[].runningCount'
```

**Nota di rollback:** il rollback riduce a zero le repliche e, se necessario, elimina il servizio:

```bash
aws ecs update-service --cluster prod-cluster --service-name app-svc --desired-count 0
aws ecs delete-service --cluster prod-cluster --service app-svc --force
```

In questa fase il servizio applicativo nel cloud è in esecuzione ma **non riceve ancora traffico di produzione** (il bilanciatore non è stato spostato): è in uno stato di "warm standby" che legge dalla replica dati. Annullarlo non ha quindi impatto sugli utenti. Il livello on-premise continua a servire tutto il traffico.

**Criterio di uscita:** numero desiderato di task in stato `RUNNING`, health check applicativi positivi, connettività verso database e cache verificata dai container.

---

## Passo 7 — Validazione funzionale e prove di carico sull'ambiente cloud

**Dipendenza dal passo precedente:** richiede il livello applicativo e di cache in esecuzione dal Passo 6; non si può collaudare ciò che non è stato istanziato. Le prove si eseguono contro gli endpoint privati dei task creati al passo precedente.

**Prerequisiti:**

- Endpoint di test interno (bilanciatore non pubblico) verso il servizio cloud.
- Suite di test end-to-end e script di carico (es. k6 o JMeter).
- Baseline di traffico e latenza dal Passo 1 come termine di paragone.
- Dati di test rappresentativi (provenienti dalla replica del Passo 4).

**Comandi da eseguire:**

```bash
# Smoke test dei percorsi critici
curl -fsS https://<ENDPOINT_INTERNO>/health
curl -fsS https://<ENDPOINT_INTERNO>/api/v1/status

# Prova di carico comparativa rispetto alla baseline del Passo 1
k6 run --vus 200 --duration 15m loadtest.js

# Verifica della latenza p95 contro la baseline
curl -s 'http://prometheus.cloud:9090/api/v1/query?query=histogram_quantile(0.95,rate(http_request_duration_seconds_bucket[5m]))'
```

**Nota di rollback:** questo passo non altera lo stato di produzione; il "rollback" è semplicemente la decisione di non procedere al cutover (Passo 8) se i criteri non sono soddisfatti. In caso di esito negativo, si torna ai passi 5 o 6 per correggere immagine o configurazione, lasciando intatta la produzione on-premise. È fondamentale **non** procedere alla finestra di cutover finché la latenza p95 e il tasso di errore nel cloud non sono pari o migliori della baseline.

**Criterio di uscita:** tutti i test funzionali superati, latenza p95 e throughput entro o migliori della baseline del Passo 1, nessun errore 5xx oltre la soglia concordata. Go/no-go formale del CAB per il cutover.

---

## Passo 8 — Freeze, sincronizzazione finale e cutover del traffico (inizio finestra T0)

**Dipendenza dal passo precedente:** richiede il go formale ottenuto al Passo 7. Il cutover è autorizzato solo dopo la validazione completa; iniziarlo senza l'esito positivo dei test di carico significherebbe spostare utenti reali su un ambiente non verificato.

**Prerequisiti:**

- Finestra di manutenzione comunicata agli utenti.
- Pagina di manutenzione pronta per essere attivata se necessario.
- Lag di replica del Passo 4 confermato prossimo allo zero.
- TTL DNS già ridotto a un valore basso (es. 60s) almeno 48 ore prima.

**Comandi da eseguire:**

```bash
# 1. Attivare la modalità di sola lettura/manutenzione on-premise per fermare le scritture
ssh app-onprem "touch /var/www/app/MAINTENANCE_LOCK"

# 2. Attendere che la replica raggiunga la sorgente (lag = 0)
psql -h <ENDPOINT_RDS> -U appadmin -d appdb -c \
  "SELECT received_lsn = latest_end_lsn AS in_sync FROM pg_stat_subscription;"

# 3. Promuovere il database cloud a master rompendo la replica
psql -h <ENDPOINT_RDS> -U appadmin -d appdb -c "DROP SUBSCRIPTION mig_sub;"
psql -h <ENDPOINT_RDS> -U appadmin -d appdb -c \
  "SELECT setval(pg_get_serial_sequence('orders','id'), (SELECT MAX(id) FROM orders));"

# 4. Spostare il traffico aggiornando il record DNS verso il bilanciatore cloud
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns-cutover.json
```

**Nota di rollback:** questo è il passo più delicato. Il rollback consiste in:

```bash
# Ripristinare il record DNS verso l'on-premise
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns-rollback.json
# Rimuovere il lock di manutenzione on-premise
ssh app-onprem "rm /var/www/app/MAINTENANCE_LOCK"
```

Punto critico: il rollback DNS è sicuro **solo finché non sono state effettuate scritture sul database cloud**. Una volta che gli utenti scrivono sul nuovo master, tornare all'on-premise comporterebbe la perdita di quelle scritture. Per questo il passo prevede una finestra di osservazione immediata (vedi Passo 9) prima di considerare il cutover irreversibile. Mantenere il database on-premise integro e congelato in sola lettura come rete di sicurezza.

**Criterio di uscita:** record DNS propagato verso il cloud, database cloud promosso a master e scrivibile, lock di scrittura on-premise attivo, prime richieste servite dal cloud.

---

## Passo 9 — Verifica intensiva post-cutover e finestra di osservazione

**Dipendenza dal passo precedente:** richiede il cutover del traffico completato al Passo 8. Non c'è nulla da osservare in produzione cloud finché il traffico non vi è stato instradato. Questa finestra è il gate che decide se il cutover diventa permanente o se si attiva il rollback del Passo 8.

**Prerequisiti:**

- Dashboard di osservabilità cloud attive (errori, latenza, saturazione).
- Canale di comunicazione dedicato (war room) aperto con tutti i team.
- Set di transazioni sintetiche canary che esercitano i percorsi critici.

**Comandi da eseguire:**

```bash
# Monitoraggio in tempo reale del tasso di errore
watch -n 10 "curl -s 'http://prometheus.cloud:9090/api/v1/query?query=sum(rate(http_requests_total{status=~\"5..\"}[1m]))'"

# Transazioni canary sui percorsi business critici
./scripts/canary_transactions.sh --target https://app.example.com

# Verifica della scrittura reale sul nuovo database master
psql -h <ENDPOINT_RDS> -U appadmin -d appdb -c \
  "SELECT count(*) FROM orders WHERE created_at > now() - interval '15 minutes';"

# Conferma di propagazione DNS globale
for r in 8.8.8.8 1.1.1.1; do dig @$r app.example.com +short; done
```

**Nota di rollback:** finché in questa finestra **non** si registrano scritture utente significative sul database cloud, il rollback resta quello del Passo 8 (ripristino DNS + rimozione lock on-premise). Una volta accumulate scritture, il rollback non è più un semplice ritorno al DNS, ma richiede la procedura inversa di replica (cloud → on-prem) prima del cambio DNS, operazione lenta. Definire in anticipo una **soglia temporale di non ritorno** (es. 30 minuti di traffico stabile) oltre la quale si dichiara il cutover irreversibile e si procede oltre. Documentare la decisione go/no-go nel ticket.

**Criterio di uscita:** tasso di errore entro la soglia, transazioni canary tutte positive, scritture confermate sul master cloud, decisione formale di rendere permanente il cutover.

---

## Passo 10 — Riconfigurazione delle integrazioni esterne e dei job pianificati

**Dipendenza dal passo precedente:** richiede la conferma del cutover stabile ottenuta al Passo 9. Si ripuntano sistemi terzi e job batch verso il cloud solo dopo aver stabilito che l'ambiente cloud è la nuova sorgente autorevole; farlo prima significherebbe rischiare di indirizzare integrazioni verso un ambiente potenzialmente in rollback.

**Prerequisiti:**

- Elenco delle integrazioni in entrata/uscita dal Passo 1.
- Accesso amministrativo ai sistemi terzi (webhook, gateway di pagamento, SMTP, code esterne).
- Job pianificati (cron/batch) identificati e migrati su uno scheduler cloud.

**Comandi da eseguire:**

```bash
# Aggiornare gli endpoint webhook presso i fornitori esterni (esempio via API)
curl -X PATCH https://provider.example/api/webhooks/<ID> \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"url":"https://app.example.com/webhooks/inbound"}'

# Migrare i job pianificati su scheduler cloud (EventBridge)
aws events put-rule --name nightly-batch --schedule-expression "cron(0 2 * * ? *)"
aws events put-targets --rule nightly-batch \
  --targets "Id"="1","Arn"="<ARN_TASK>"

# Disattivare i cron equivalenti on-premise per evitare doppia esecuzione
ssh app-onprem "crontab -l | sed 's/^/#/' | crontab -"

# Verificare la ricezione di un evento di test da ciascun fornitore
tail -f /var/log/app/webhooks.log
```

**Nota di rollback:** mantenere documentati gli endpoint originali di ciascun fornitore per poterli ripristinare. Il rollback consiste nel ripuntare i webhook all'on-premise e nel riabilitare i cron on-premise (`crontab -l | sed 's/^#//' | crontab -`). Rischio specifico di questo passo: la **doppia esecuzione** dei job batch se non si disattivano i cron on-premise; verificare esplicitamente che ogni job giri in un solo ambiente alla volta per evitare doppie scritture o doppi addebiti. Le integrazioni di pagamento vanno ripuntate per ultime e con un test transazionale controllato.

**Criterio di uscita:** tutti i webhook ricevuti correttamente dal cloud, job pianificati eseguiti una sola volta nel cloud, cron on-premise disattivati, test di integrazione end-to-end positivi per ogni fornitore.

---

## Passo 11 — Stabilizzazione, ottimizzazione e hardening dell'ambiente cloud

**Dipendenza dal passo precedente:** richiede integrazioni e job riconfigurati al Passo 10. L'ottimizzazione (autoscaling, tuning, sicurezza) ha senso solo quando l'intero flusso applicativo, comprese le integrazioni esterne, opera nel cloud; intervenire prima darebbe metriche non rappresentative del carico reale completo.

**Prerequisiti:**

- Almeno 24-72 ore di traffico di produzione reale sul cloud.
- Metriche di costo e prestazioni raccolte post-cutover.
- Policy di backup automatizzato configurate sul database gestito.

**Comandi da eseguire:**

```bash
# Configurare l'autoscaling del servizio in base al carico reale
aws application-autoscaling register-scalable-target \
  --service-namespace ecs --resource-id service/prod-cluster/app-svc \
  --scalable-dimension ecs:service:DesiredCount --min-capacity 3 --max-capacity 12

aws application-autoscaling put-scaling-policy --policy-name cpu-target \
  --service-namespace ecs --resource-id service/prod-cluster/app-svc \
  --scalable-dimension ecs:service:DesiredCount \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration file://scaling.json

# Verificare e attivare i backup automatici e i point-in-time recovery
aws rds modify-db-instance --db-instance-identifier appdb \
  --backup-retention-period 14 --apply-immediately

# Hardening: restringere i security group ai soli flussi necessari
aws ec2 revoke-security-group-ingress --group-id <SG_APP> --protocol tcp \
  --port 22 --cidr 0.0.0.0/0

# Abilitare il logging di audit e la cifratura a riposo (verifica)
aws rds describe-db-instances --db-instance-identifier appdb \
  --query 'DBInstances[].StorageEncrypted'
```

**Nota di rollback:** ogni modifica di ottimizzazione è singolarmente reversibile e a basso rischio perché applicata su un ambiente già stabile. Per l'autoscaling, in caso di comportamento anomalo, si fissa un `desired-count` statico; per le regole di sicurezza, si ripristinano dal versionamento IaC. Importante: a questo punto il rollback all'on-premise **non è più previsto** come strategia, poiché il database cloud è la sorgente autorevole da giorni; eventuali problemi si risolvono *forward* (correzione nel cloud), non tornando indietro. Mantenere comunque i backup on-premise congelati fino al completamento del Passo 12.

**Criterio di uscita:** autoscaling validato sotto carico, backup automatici funzionanti con un restore di prova riuscito, security group ristretti, cifratura e audit log attivi, costi entro le previsioni.

---

## Passo 12 — Decommissioning controllato dell'on-premise e chiusura del progetto

**Dipendenza dal passo precedente:** richiede l'ambiente cloud stabilizzato, ottimizzato e con backup verificati al Passo 11. Il decommissioning è l'unico passo irreversibile sull'infrastruttura legacy e può avvenire solo dopo un periodo di stabilità documentato; smantellare prima eliminerebbe la rete di sicurezza che ha protetto tutti i passi precedenti.

**Prerequisiti:**

- Periodo di stabilità concordato trascorso (tipicamente 2-4 settimane di produzione cloud senza incidenti maggiori).
- Backup finale completo dell'on-premise archiviato in storage immutabile e a lungo termine.
- Approvazione formale del CAB e degli stakeholder per il decommissioning.
- Verifica che nessuna dipendenza residua punti ancora all'on-premise.

**Comandi da eseguire:**

```bash
# Backup finale archiviato off-site prima di qualunque spegnimento
ssh db-onprem "pg_dump -U postgres -Fc appdb" > ./archive/appdb_final_$(date +%F).dump
aws s3 cp ./archive/appdb_final_$(date +%F).dump \
  s3://<ARCHIVE_BUCKET>/onprem-final/ --storage-class GLACIER

# Verifica finale che nessun traffico raggiunga più l'on-premise
ssh app-onprem "ss -tn state established '( dport = :443 or sport = :443 )' | wc -l"

# Spegnimento graduale dei servizi on-premise (non distruzione immediata)
ssh app-onprem "systemctl stop nginx app.service"
ssh db-onprem "systemctl stop postgresql"

# Periodo di quarantena: i server restano spenti ma non cancellati per N giorni
# Trascorsa la quarantena, dismissione definitiva tramite procedura del data center
```

**Nota di rollback:** questo passo introduce uno **spegnimento graduale con quarantena** proprio per preservare una possibilità di rollback estremo. Finché i server on-premise sono spenti ma non cancellati e il backup finale è disponibile, si può teoricamente riaccenderli o ripristinare i dati in caso di problema grave emerso tardivamente. Solo dopo il periodo di quarantena (es. 30 giorni) senza incidenti si procede alla cancellazione fisica/logica definitiva, che è irreversibile. Conservare comunque il backup archiviato in Glacier secondo le policy di retention legale anche dopo lo smantellamento dell'hardware.

**Criterio di uscita:** backup finale archiviato e verificato, servizi on-premise spenti senza impatto sul cloud, periodo di quarantena pianificato, documentazione di chiusura progetto completata e firmata, lezioni apprese registrate.

---

## Riepilogo della catena di dipendenze

La forza di questo runbook risiede nel suo concatenamento esplicito, che garantisce reversibilità a ogni stadio:

1. **Inventario/baseline** → fornisce i numeri di riferimento per ogni validazione.
2. **Rete** → dimensionata sui flussi del Passo 1.
3. **Connettività ibrida** → attestata sulla rete del Passo 2.
4. **Replica dati** → scorre nel tunnel del Passo 3.
5. **Immagini applicative** → configurate verso il dato del Passo 4.
6. **Livello app/cache** → istanzia l'immagine del Passo 5.
7. **Validazione/carico** → collauda il servizio del Passo 6.
8. **Cutover** → autorizzato dal go del Passo 7.
9. **Osservazione** → verifica il cutover del Passo 8.
10. **Integrazioni** → ripuntate dopo la conferma del Passo 9.
11. **Stabilizzazione** → ottimizza il flusso completo del Passo 10.
12. **Decommissioning** → eseguito solo dopo la stabilità del Passo 11.

I passi 1-7 sono interamente reversibili senza alcun impatto sugli utenti, perché la produzione on-premise serve tutto il traffico. Il Passo 8 è il punto di transizione, reversibile via DNS finché non si accumulano scritture sul cloud. Dal Passo 9 in poi, superata la soglia di non ritorno, la strategia diventa "fix forward". Il Passo 12 è l'unico realmente distruttivo e adotta una quarantena proprio per estendere il più possibile la finestra di reversibilità.

Questo approccio a rischio decrescente, con un rollback definito a ogni passo e una dipendenza esplicita dal passo precedente, è ciò che distingue una migrazione controllata da un cutover "big bang" non recuperabile. Ogni team coinvolto deve avere chiari sia il criterio di uscita del proprio passo sia la procedura di rollback prima di autorizzare l'inizio del passo successivo.
