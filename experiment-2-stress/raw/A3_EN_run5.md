# Runbook per la migrazione di un'applicazione web di produzione da data center on-premise al cloud

## Introduzione e premesse generali

Questo runbook descrive una procedura operativa completa e sequenziale per migrare un'applicazione web di produzione (un'applicazione a tre livelli: bilanciatore di carico / web server, livello applicativo e database relazionale) da un data center on-premise verso un provider di cloud pubblico (gli esempi useranno terminologia generica compatibile con AWS, ma i concetti si applicano anche a Azure e Google Cloud Platform). Il runbook è organizzato in 12 passi sequenziali numerati. Ogni passo contiene quattro sezioni obbligatorie: **Prerequisiti**, **Comandi da eseguire**, **Nota di rollback** e **Dipendenza dal passo precedente**. Questa struttura completa viene mantenuta in tutti e 12 i passi.

Convenzioni utilizzate in questo documento:

- I comandi vanno eseguiti da un host bastion o da una macchina di amministrazione con le credenziali corrette caricate.
- Le variabili tra parentesi graffe (es. `${APP_NAME}`) vanno sostituite con i valori reali del vostro ambiente.
- Tutte le operazioni distruttive richiedono l'approvazione esplicita del change manager.
- Ogni passo presuppone l'esistenza di una finestra di manutenzione concordata e di un canale di comunicazione attivo (war room) con il team coinvolto.

Prima di iniziare, definite alcune variabili globali che verranno riutilizzate nei comandi:

```bash
export APP_NAME="myapp"
export ENVIRONMENT="prod"
export CLOUD_REGION="eu-west-1"
export ONPREM_DB_HOST="db01.onprem.local"
export CLOUD_DB_HOST="myapp-prod.cluster-xxxx.eu-west-1.rds.amazonaws.com"
export STATE_BUCKET="myapp-terraform-state"
export RUNBOOK_LOG="/var/log/migration/${APP_NAME}-$(date +%Y%m%d).log"
mkdir -p /var/log/migration
```

---

## Passo 1 — Inventario, baseline e congelamento delle modifiche (change freeze)

**Prerequisiti.** Accesso in lettura a tutti i sistemi on-premise coinvolti (web server, application server, database, bilanciatori, storage condiviso). Disponibilità della documentazione di architettura aggiornata o, in mancanza, di strumenti di discovery. Un repository Git per versionare l'inventario e i file di configurazione. Approvazione del change advisory board per istituire un blocco delle modifiche (change freeze) sull'applicazione per tutta la durata della migrazione.

**Comandi da eseguire.**

```bash
# Raccolta inventario dei pacchetti installati su ciascun nodo
ssh app01.onprem.local "dpkg -l > /tmp/packages-app01.txt"
ssh web01.onprem.local "dpkg -l > /tmp/packages-web01.txt"

# Cattura della configurazione di rete e delle porte in ascolto
for h in web01 app01 db01; do
  ssh ${h}.onprem.local "ss -tulpn; ip addr; cat /etc/hosts" > inventory-${h}.txt
done

# Snapshot della baseline prestazionale (richieste/sec, latenza, CPU)
ssh web01.onprem.local "uptime; vmstat 1 5" >> baseline-perf.txt

# Versionamento dell'inventario
git init migration-inventory && cd migration-inventory
cp ../inventory-*.txt ../baseline-perf.txt .
git add . && git commit -m "Baseline e inventario pre-migrazione"
```

**Nota di rollback.** Questo passo è puramente in sola lettura e non modifica i sistemi di produzione. Il "rollback" consiste semplicemente nel revocare il change freeze tramite il sistema di ticketing e nell'archiviare l'inventario raccolto. Nessuna operazione tecnica di ripristino è necessaria.

**Dipendenza dal passo precedente.** Questo è il passo iniziale e non dipende da alcun passo precedente; tuttavia, costituisce il prerequisito assoluto per tutti i passi successivi, poiché senza un inventario accurato e un change freeze non è possibile garantire la riproducibilità della migrazione.

---

## Passo 2 — Provisioning della rete e dell'account cloud (landing zone)

**Prerequisiti.** Completamento del Passo 1 con inventario approvato. Un account cloud (o subscription/project) dedicato all'ambiente di produzione, con limiti di budget e billing alerts configurati. Credenziali IAM con privilegi sufficienti per creare risorse di rete. Terraform (o l'IaC di vostra scelta) installato sulla macchina di amministrazione. Decisione concordata sul piano di indirizzamento IP che NON deve sovrapporsi alla rete on-premise (per consentire la futura connettività ibrida).

**Comandi da eseguire.**

```bash
# Inizializzazione del backend remoto per lo stato di Terraform
terraform init -backend-config="bucket=${STATE_BUCKET}" \
  -backend-config="region=${CLOUD_REGION}"

# Pianificazione della landing zone: VPC, subnet pubbliche/private, route table
terraform plan -target=module.network -out=network.plan

# Verifica del piano da parte di un secondo operatore (four-eyes principle)
terraform show network.plan | tee network-plan-review.txt

# Applicazione dopo approvazione
terraform apply network.plan
```

**Nota di rollback.** Poiché in questo passo non viene migrato alcun dato né reindirizzato traffico, il rollback è sicuro: eseguire `terraform destroy -target=module.network` per eliminare le risorse di rete appena create. Conservare il file di stato (`terraform.tfstate`) prima del destroy. Nessun impatto sull'ambiente on-premise.

**Dipendenza dal passo precedente.** Dipende dal Passo 1 perché il piano di indirizzamento e il dimensionamento delle subnet si basano sull'inventario di rete e sulla baseline di traffico raccolti precedentemente. Senza l'inventario delle porte e dei flussi non è possibile dimensionare correttamente i security group.

---

## Passo 3 — Connettività ibrida tra on-premise e cloud (VPN/Direct Connect)

**Prerequisiti.** Completamento del Passo 2 (VPC e subnet esistenti). Accesso amministrativo al firewall/router perimetrale on-premise. Indirizzo IP pubblico statico del gateway on-premise. Chiave pre-condivisa (PSK) o certificati per il tunnel IPsec. Coordinamento con il team di rete per eventuali modifiche alle ACL perimetrali.

**Comandi da eseguire.**

```bash
# Creazione del Virtual Private Gateway e del Customer Gateway via IaC
terraform plan -target=module.hybrid_connectivity -out=vpn.plan
terraform apply vpn.plan

# Verifica dello stato del tunnel dal lato cloud
aws ec2 describe-vpn-connections \
  --filters "Name=tag:Name,Values=${APP_NAME}-vpn" \
  --query "VpnConnections[].VgwTelemetry"

# Test di connettività dal cloud verso il database on-premise
ssh bastion.cloud "nc -vz ${ONPREM_DB_HOST} 5432"

# Test inverso dall'on-premise verso una subnet privata cloud
ssh app01.onprem.local "ping -c 4 10.20.1.10"
```

**Nota di rollback.** Per il rollback, abbattere il tunnel con `terraform destroy -target=module.hybrid_connectivity` e ripristinare le ACL perimetrali on-premise alla configurazione precedente (di cui dovete aver salvato un backup prima di questo passo). Il traffico di produzione continua a fluire interamente on-premise, quindi non vi è alcun impatto sugli utenti finali.

**Dipendenza dal passo precedente.** Dipende dal Passo 2 perché il tunnel IPsec termina sulla VPC e sul Virtual Private Gateway creati in quel passo; senza la rete di destinazione il tunnel non può essere stabilito né le route propagate.

---

## Passo 4 — Replica del livello dati: setup del database di destinazione

**Prerequisiti.** Completamento del Passo 3 (connettività ibrida funzionante e testata). Versione e parametri del database on-premise documentati (motore, versione, parametri di tuning, charset, collation). Stima della dimensione del dataset e del transaction rate. Finestra di banda disponibile sulla VPN sufficiente per la replica iniziale, oppure decisione di usare un trasferimento offline (snapshot) per il seeding iniziale.

**Comandi da eseguire.**

```bash
# Provisioning dell'istanza di database gestita nel cloud
terraform plan -target=module.database -out=db.plan
terraform apply db.plan

# Esportazione dello schema dal database on-premise (solo struttura)
ssh ${ONPREM_DB_HOST} "pg_dump -s -U admin ${APP_NAME} > /tmp/schema.sql"
scp ${ONPREM_DB_HOST}:/tmp/schema.sql .

# Importazione dello schema nel database cloud
psql -h ${CLOUD_DB_HOST} -U admin -d ${APP_NAME} -f schema.sql

# Verifica della corrispondenza degli oggetti dello schema
psql -h ${CLOUD_DB_HOST} -U admin -d ${APP_NAME} \
  -c "\dt" > cloud-tables.txt
ssh ${ONPREM_DB_HOST} "psql -U admin -d ${APP_NAME} -c '\dt'" > onprem-tables.txt
diff onprem-tables.txt cloud-tables.txt
```

**Nota di rollback.** Il database cloud è in questa fase vuoto o contiene solo lo schema, e non riceve traffico di produzione. Per il rollback, eseguire `terraform destroy -target=module.database`. Il database on-premise rimane la sorgente autoritativa e non viene toccato. Assicurarsi di mantenere uno snapshot finale del database cloud prima della distruzione qualora occorra l'analisi forense.

**Dipendenza dal passo precedente.** Dipende dal Passo 3 perché lo schema viene trasferito e i successivi test di replica avvengono attraverso il tunnel ibrido; senza connettività privata tra i due ambienti non sarebbe possibile né esportare in sicurezza i dati né configurare la replica continua.

---

## Passo 5 — Replica continua dei dati (CDC) e sincronizzazione

**Prerequisiti.** Completamento del Passo 4 (schema presente nel database cloud). Abilitazione della replica logica o del Change Data Capture sul database on-premise (es. `wal_level=logical` per PostgreSQL, binlog in formato ROW per MySQL). Utente di replica con i privilegi necessari. Strumento di replica scelto (es. AWS DMS, pglogical, Debezium) provisionato e raggiungibile.

**Comandi da eseguire.**

```bash
# Creazione della pubblicazione sul database sorgente on-premise (PostgreSQL)
ssh ${ONPREM_DB_HOST} "psql -U admin -d ${APP_NAME} \
  -c \"CREATE PUBLICATION mig_pub FOR ALL TABLES;\""

# Creazione della subscription sul database cloud
psql -h ${CLOUD_DB_HOST} -U admin -d ${APP_NAME} -c \
  "CREATE SUBSCRIPTION mig_sub \
   CONNECTION 'host=${ONPREM_DB_HOST} dbname=${APP_NAME} user=replicator' \
   PUBLICATION mig_pub;"

# Monitoraggio del ritardo di replica (lag)
watch -n 10 "psql -h ${CLOUD_DB_HOST} -U admin -d ${APP_NAME} \
  -c 'SELECT now() - latest_end_time AS lag FROM pg_stat_subscription;'"
```

**Nota di rollback.** Per il rollback, eliminare la subscription nel cloud (`DROP SUBSCRIPTION mig_sub;`) e la pubblicazione on-premise (`DROP PUBLICATION mig_pub;`). Ripristinare `wal_level` al valore originale on-premise solo durante una finestra pianificata, poiché richiede il riavvio del database. La produzione continua a girare sull'on-premise; la replica è unidirezionale e in sola lettura sul lato cloud, quindi nessun dato di produzione è a rischio.

**Dipendenza dal passo precedente.** Dipende dal Passo 4 perché la replica continua può popolare solo uno schema già esistente e compatibile nel database di destinazione; senza lo schema importato e verificato la subscription fallirebbe immediatamente.

---

## Passo 6 — Creazione delle immagini e provisioning del livello applicativo cloud

**Prerequisiti.** Completamento del Passo 5 (replica dati attiva e con lag stabile). Pipeline CI/CD in grado di produrre artefatti deployabili (immagini container o AMI). Registro container o repository di immagini nel cloud. Le configurazioni applicative (file di ambiente, secret) parametrizzate e gestite in un secret manager, NON hardcoded nelle immagini.

**Comandi da eseguire.**

```bash
# Build dell'immagine container dell'applicazione
docker build -t ${APP_NAME}:${BUILD_TAG} .

# Push verso il registry cloud
aws ecr get-login-password --region ${CLOUD_REGION} | \
  docker login --username AWS --password-stdin ${ECR_URI}
docker tag ${APP_NAME}:${BUILD_TAG} ${ECR_URI}/${APP_NAME}:${BUILD_TAG}
docker push ${ECR_URI}/${APP_NAME}:${BUILD_TAG}

# Provisioning del livello applicativo (ECS/Kubernetes) via IaC
terraform plan -target=module.app_tier -out=app.plan
terraform apply app.plan

# I task applicativi puntano ancora al DB cloud in replica (sola lettura)
kubectl get pods -n ${APP_NAME}-${ENVIRONMENT}
```

**Nota di rollback.** Il livello applicativo cloud non è ancora esposto agli utenti finali (nessun record DNS pubblico punta a esso). Per il rollback, scalare a zero i task (`kubectl scale deployment/${APP_NAME} --replicas=0`) o eseguire `terraform destroy -target=module.app_tier`. Le immagini possono rimanere nel registry senza alcun costo significativo. Nessun impatto sulla produzione on-premise.

**Dipendenza dal passo precedente.** Dipende dal Passo 5 perché le istanze applicative nel cloud, per essere validate in modo realistico, devono connettersi a un database già popolato e mantenuto sincronizzato dalla replica continua; un'applicazione senza un dataset coerente non potrebbe essere testata in modo significativo.

---

## Passo 7 — Validazione funzionale e di carico nell'ambiente cloud (in parallelo)

**Prerequisiti.** Completamento del Passo 6 (livello applicativo cloud in esecuzione). Una suite di test funzionali end-to-end e uno strumento di load testing (es. k6, JMeter, Locust). Un endpoint interno (non pubblico) per raggiungere l'applicazione cloud, ad esempio tramite il bilanciatore interno o un hostname di staging. Criteri di accettazione quantitativi definiti (latenza p95, error rate, throughput).

**Comandi da eseguire.**

```bash
# Esecuzione della suite di test funzionali contro l'endpoint cloud interno
export TARGET_URL="https://internal-${APP_NAME}.cloud.local"
pytest tests/e2e --base-url=${TARGET_URL} --junitxml=results-e2e.xml

# Test di carico con confronto rispetto alla baseline del Passo 1
k6 run --vus 200 --duration 15m load-test.js | tee loadtest-cloud.txt

# Confronto delle metriche con la baseline on-premise
diff <(grep p95 baseline-perf.txt) <(grep p95 loadtest-cloud.txt)
```

**Nota di rollback.** Questo passo è non distruttivo per la produzione: i test girano contro l'ambiente cloud isolato. Se i test falliscono, il "rollback" consiste nel non procedere al cutover, correggere i difetti rilevati e ripetere la validazione. La produzione resta interamente on-premise. Documentare ogni fallimento nel sistema di ticketing prima di procedere oltre.

**Dipendenza dal passo precedente.** Dipende dal Passo 6 perché i test funzionali e di carico possono essere eseguiti solo contro un livello applicativo già provisionato e in esecuzione nel cloud; senza l'applicazione deployata non esiste alcun target da validare.

---

## Passo 8 — Preparazione del cutover: DNS a basso TTL e prove generali

**Prerequisiti.** Completamento del Passo 7 con esito positivo dei test secondo i criteri di accettazione. Accesso amministrativo alla zona DNS pubblica. Conoscenza dei TTL attuali dei record. Definizione della finestra di cutover concordata con il business. Un piano di comunicazione agli utenti per l'eventuale breve indisponibilità.

**Comandi da eseguire.**

```bash
# Riduzione del TTL del record dell'applicazione a 60 secondi (giorni prima)
aws route53 change-resource-record-sets \
  --hosted-zone-id ${ZONE_ID} \
  --change-batch file://lower-ttl.json

# Verifica della propagazione del nuovo TTL
dig +nocmd ${APP_NAME}.example.com +noall +answer

# Prova generale (dry-run) della procedura di cutover senza spostare il traffico
./cutover.sh --dry-run | tee cutover-dryrun.txt
```

**Nota di rollback.** La riduzione del TTL è di per sé reversibile e a basso rischio; per il rollback è sufficiente ripristinare il TTL al valore originale con un'analoga `change-resource-record-sets`. Poiché il record DNS continua a puntare all'on-premise, gli utenti non subiscono alcun impatto. La prova generale è un dry-run e non sposta traffico reale.

**Dipendenza dal passo precedente.** Dipende dal Passo 7 perché il cutover deve essere preparato solo dopo che la validazione funzionale e di carico ha confermato che l'ambiente cloud è in grado di sostenere il traffico di produzione; preparare il cutover prima della validazione introdurrebbe un rischio inaccettabile.

---

## Passo 9 — Cutover: passaggio in sola lettura, sincronizzazione finale e switch del database

**Prerequisiti.** Completamento del Passo 8 (TTL basso propagato, dry-run riuscito). Finestra di manutenzione attiva. War room operativa. Lag di replica prossimo a zero. Backup completo e verificato del database on-premise immediatamente prima del cutover.

**Comandi da eseguire.**

```bash
# 1. Mettere l'applicazione on-premise in modalità sola lettura/manutenzione
ssh app01.onprem.local "touch /var/www/${APP_NAME}/MAINTENANCE.flag"

# 2. Backup finale di sicurezza del DB on-premise
ssh ${ONPREM_DB_HOST} "pg_dump -Fc -U admin ${APP_NAME} \
  > /backup/${APP_NAME}-final-$(date +%s).dump"

# 3. Attendere che il lag di replica raggiunga lo zero
psql -h ${CLOUD_DB_HOST} -U admin -d ${APP_NAME} \
  -c "SELECT pg_last_wal_receive_lsn(), pg_last_wal_replay_lsn();"

# 4. Promuovere il database cloud a primario (stop replica)
psql -h ${CLOUD_DB_HOST} -U admin -d ${APP_NAME} -c "DROP SUBSCRIPTION mig_sub;"

# 5. Aggiornare le sequenze e verificare l'integrità referenziale
psql -h ${CLOUD_DB_HOST} -U admin -d ${APP_NAME} -f post-promotion-checks.sql
```

**Nota di rollback.** Questo è il primo passo con rischio elevato. Se la promozione fallisce o le verifiche post-promozione segnalano anomalie: NON aggiornare il DNS (Passo 10). Ricreare la subscription verso l'on-premise, rimuovere il flag di manutenzione (`rm MAINTENANCE.flag`) per riattivare l'applicazione on-premise in lettura/scrittura, e dichiarare il cutover fallito. Poiché il traffico utente non è ancora stato spostato sul cloud, l'on-premise resta pienamente operativo e nessuna scrittura cloud è andata in produzione.

**Dipendenza dal passo precedente.** Dipende dal Passo 8 perché il cutover può iniziare solo con un TTL DNS già abbassato e una prova generale superata; senza il TTL basso l'eventuale switch o l'eventuale rollback DNS del passo successivo richiederebbero ore di propagazione, ampliando enormemente la finestra di rischio.

---

## Passo 10 — Reindirizzamento del traffico: aggiornamento DNS verso il cloud

**Prerequisiti.** Completamento del Passo 9 (database cloud promosso a primario e verificato). Livello applicativo cloud connesso al database cloud in modalità lettura/scrittura. Monitoraggio attivo su error rate e latenza lato cloud. Approvazione esplicita del responsabile del cutover (go/no-go) basata sulle verifiche del Passo 9.

**Comandi da eseguire.**

```bash
# Far puntare i task applicativi cloud al DB in lettura/scrittura
kubectl set env deployment/${APP_NAME} DB_MODE=readwrite -n ${APP_NAME}-${ENVIRONMENT}
kubectl rollout status deployment/${APP_NAME} -n ${APP_NAME}-${ENVIRONMENT}

# Aggiornare il record DNS pubblico verso il bilanciatore cloud
aws route53 change-resource-record-sets \
  --hosted-zone-id ${ZONE_ID} \
  --change-batch file://switch-to-cloud.json

# Verifica della risoluzione DNS e del flusso di traffico
watch -n 5 "dig +short ${APP_NAME}.example.com; \
  curl -s -o /dev/null -w '%{http_code}' https://${APP_NAME}.example.com/health"
```

**Nota di rollback.** Rischio massimo. Se dopo lo switch il monitoraggio rileva errori critici: ripristinare immediatamente il record DNS verso l'on-premise con `change-resource-record-sets` (file `switch-to-onprem.json`). Grazie al TTL di 60 secondi, gran parte del traffico tornerà all'on-premise entro pochi minuti. ATTENZIONE: le scritture avvenute sul cloud dopo lo switch non saranno presenti on-premise; valutare se riconciliarle manualmente o se accettare la breve finestra. Documentare l'orario esatto dello switch per delimitare la finestra delle scritture divergenti.

**Dipendenza dal passo precedente.** Dipende dal Passo 9 perché il traffico può essere indirizzato al cloud solo dopo che il database cloud è stato promosso a primario in lettura/scrittura e verificato; reindirizzare il DNS verso un'applicazione il cui database è ancora in sola lettura provocherebbe il fallimento immediato di tutte le scritture.

---

## Passo 11 — Stabilizzazione, monitoraggio intensivo (hypercare) e validazione post-cutover

**Prerequisiti.** Completamento del Passo 10 (traffico servito dal cloud). Dashboard di osservabilità (metriche, log, tracce) operative. Soglie di alerting configurate. Team di hypercare disponibile per un periodo concordato (tipicamente 24-72 ore). Canale di feedback degli utenti monitorato.

**Comandi da eseguire.**

```bash
# Monitoraggio continuo degli indicatori chiave
watch -n 30 "aws cloudwatch get-metric-statistics \
  --namespace AWS/ApplicationELB --metric-name HTTPCode_Target_5XX_Count \
  --start-time $(date -u -d '5 min ago' +%FT%TZ) \
  --end-time $(date -u +%FT%TZ) --period 60 --statistics Sum"

# Confronto delle metriche di business con la baseline (ordini/min, login/min)
psql -h ${CLOUD_DB_HOST} -U admin -d ${APP_NAME} -f business-kpi-check.sql

# Verifica dell'integrità dei dati post-cutover (conteggi e checksum)
./data-integrity-check.sh --cloud ${CLOUD_DB_HOST} --report integrity-report.txt
```

**Nota di rollback.** In questa fase il rollback è oneroso ma ancora possibile entro la finestra di hypercare: comporterebbe la riconfigurazione di una replica inversa dal cloud verso l'on-premise per recuperare le scritture, seguita da un nuovo switch DNS verso l'on-premise. Data la complessità, il rollback va deciso solo per problemi gravi e irrisolvibili; per problemi minori è preferibile il "fix forward" (correzione sull'ambiente cloud). Mantenere intatti tutti i backup del Passo 9 e l'infrastruttura on-premise fino al termine dell'hypercare.

**Dipendenza dal passo precedente.** Dipende dal Passo 10 perché la stabilizzazione e il monitoraggio post-cutover hanno senso solo dopo che il traffico reale di produzione è stato effettivamente reindirizzato verso il cloud; senza traffico reale non sarebbe possibile validare il comportamento del sistema sotto carico produttivo.

---

## Passo 12 — Decommissioning dell'ambiente on-premise e chiusura del progetto

**Prerequisiti.** Completamento del Passo 11 con periodo di hypercare concluso senza incidenti critici e tutti i KPI nei limiti attesi. Approvazione formale del business e del change advisory board a dichiarare la migrazione conclusa. Backup finali dell'on-premise archiviati in posizione sicura e a lungo termine, con retention conforme alle policy di compliance. Aggiornamento completo della CMDB e della documentazione.

**Comandi da eseguire.**

```bash
# Archiviazione finale dei dati on-premise (cold storage)
ssh ${ONPREM_DB_HOST} "pg_dump -Fc -U admin ${APP_NAME} \
  > /backup/${APP_NAME}-decommission-$(date +%F).dump"
aws s3 cp /backup/${APP_NAME}-decommission-*.dump \
  s3://${APP_NAME}-archive/decommission/ --storage-class GLACIER

# Spegnimento controllato (NON eliminazione immediata) dei servizi on-premise
for h in web01 app01 db01; do
  ssh ${h}.onprem.local "sudo systemctl stop ${APP_NAME}"
done

# Rimozione della connettività ibrida non più necessaria
terraform destroy -target=module.hybrid_connectivity

# Chiusura del change e rilascio del change freeze
echo "Migrazione ${APP_NAME} completata il $(date)" >> ${RUNBOOK_LOG}
```

**Nota di rollback.** Adottare un decommissioning graduale: NON eliminare immediatamente i server e i dati on-premise, ma spegnerli e conservarli per un periodo di sicurezza (tipicamente 2-4 settimane) prima della cancellazione definitiva. Durante questo periodo, in caso di problema grave non previsto, è ancora possibile riaccendere i servizi on-premise e, dopo riconciliazione dei dati, riattivarli. Trascorso il periodo di grazia senza problemi, procedere all'eliminazione definitiva. La distruzione della VPN (`hybrid_connectivity`) va eseguita solo quando si è certi che nessuna riconciliazione residua sia più necessaria.

**Dipendenza dal passo precedente.** Dipende dal Passo 11 perché il decommissioning dell'on-premise può essere autorizzato solo dopo che il periodo di hypercare ha dimostrato la piena stabilità dell'ambiente cloud; smantellare l'ambiente sorgente prima di aver consolidato la fiducia nel nuovo ambiente eliminerebbe l'ultima possibilità di rollback sicuro.

---

## Considerazioni finali e checklist di chiusura

Al termine dei 12 passi, l'applicazione di produzione è interamente servita dal cloud e l'ambiente on-premise è stato decommissionato in modo controllato. Prima di dichiarare ufficialmente chiuso il progetto, completate la seguente checklist di chiusura:

- **Documentazione.** Tutti i file IaC, gli script di cutover, i runbook e i report di validazione sono versionati nel repository Git e collegati al ticket di change.
- **Osservabilità.** Dashboard, alert e log retention sono configurati nell'ambiente cloud secondo gli standard aziendali, non più puntati all'on-premise.
- **Sicurezza.** Le credenziali temporanee di migrazione (utente di replica, chiavi PSK della VPN, secret di staging) sono state revocate. È stata eseguita una revisione dei security group e delle policy IAM secondo il principio del minimo privilegio.
- **Costi.** I budget alert sono attivi e una prima review dei costi cloud effettivi è stata confrontata con la stima iniziale.
- **Backup e DR.** La strategia di backup e disaster recovery nativa cloud è operativa e testata con almeno un ripristino di prova.
- **Compliance.** I dati archiviati dell'on-premise rispettano le policy di retention e i requisiti normativi applicabili.
- **Lessons learned.** È stata condotta una retrospettiva con il team per documentare cosa ha funzionato e cosa migliorare nelle future migrazioni.

Questo runbook è stato progettato in modo che ogni passo sia reversibile fino al punto di non ritorno (lo switch DNS del Passo 10) e che le finestre di rischio siano ridotte al minimo grazie alla replica continua, ai TTL bassi e al periodo di hypercare prima del decommissioning. Mantenere sempre aggiornati i valori delle variabili, gli script di rollback e i contatti della war room, e non saltare mai la verifica del four-eyes principle sulle operazioni a rischio elevato.
