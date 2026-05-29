# Runbook di Migrazione: Da Data Center On-Premise al Cloud

## Introduzione e contesto operativo

Questo runbook descrive la procedura completa per migrare un'applicazione web di produzione (composta da un frontend web, un livello applicativo, un database relazionale e una cache) da un data center on-premise verso un provider cloud pubblico. Il documento è pensato per essere eseguito da un team di Site Reliability Engineering (SRE) e DevOps durante una finestra di manutenzione concordata, con un periodo di esecuzione complessivo stimato tra 6 e 10 ore, più un periodo di osservazione post-migrazione di 72 ore.

L'architettura di riferimento di partenza (on-premise) è la seguente: un load balancer hardware, due web server (Nginx), tre application server (Java/Tomcat o equivalente), un database primario PostgreSQL con una replica in lettura, un nodo Redis per la cache di sessione, e uno storage NFS condiviso per gli asset statici e gli upload utente. L'architettura di destinazione (cloud) replica questi componenti con servizi gestiti dove possibile: un load balancer applicativo gestito, un gruppo di auto-scaling per i web/app server, un database relazionale gestito (RDS/Cloud SQL), un servizio di cache gestito (ElastiCache/Memorystore) e uno storage a oggetti (S3/GCS) per gli asset.

Prima di iniziare, è obbligatorio dichiarare una finestra di manutenzione, congelare i deploy applicativi (code freeze) almeno 48 ore prima, e nominare un Incident Commander che coordini la procedura e abbia l'autorità di invocare un rollback. Tutti i comandi presentati sono esemplificativi e vanno adattati alla nomenclatura specifica del proprio ambiente; i valori tra parentesi angolari come `<placeholder>` devono essere sostituiti con i valori reali. Conservate l'output di ogni comando in un log di esecuzione condiviso e taggate ogni passo con un timestamp.

Un principio fondamentale attraversa tutti i 12 passi: ogni passo dipende esplicitamente dal completamento e dalla validazione del passo precedente. Non procedete mai a un passo successivo se il criterio di accettazione (gate) del passo corrente non è stato soddisfatto. Ogni passo include i suoi prerequisiti, i comandi da eseguire, una nota di rollback e la dichiarazione della dipendenza dal passo che lo precede.

---

## Passo 1 — Inventario, baseline e congelamento dell'ambiente

**Prerequisiti.** Accesso amministrativo di sola lettura a tutti i sistemi on-premise. Strumenti di discovery installati (ad esempio `nmap`, `lsof`, il client del CMDB). Un repository Git inizializzato per conservare gli artefatti del runbook. Autorizzazione formale all'inizio della finestra e conferma del code freeze applicativo. Una dashboard di monitoraggio (Prometheus/Grafana o equivalente) accessibile per registrare le metriche di baseline.

**Dipendenza dal passo precedente.** Nessuna: questo è il passo iniziale e costituisce il fondamento su cui poggiano tutti i passi successivi. Tutti gli altri passi assumono che l'inventario qui prodotto sia completo e accurato.

**Comandi da eseguire.**

```bash
# Catalogare i servizi in ascolto su ciascun host applicativo
for host in web01 web02 app01 app02 app03; do
  echo "=== $host ==="
  ssh ops@$host "sudo ss -tlnp"
done | tee inventory/listening_ports.txt

# Catturare la versione e la configurazione del database
psql -h db-primary.onprem.local -U dba -c "SELECT version();" | tee inventory/db_version.txt
psql -h db-primary.onprem.local -U dba -c "\l+" | tee inventory/db_list.txt

# Calcolare la dimensione totale dei dati da migrare
ssh ops@db-primary.onprem.local "du -sh /var/lib/postgresql/data" | tee inventory/db_size.txt
ssh ops@nfs01 "du -sh /export/uploads" | tee inventory/uploads_size.txt

# Registrare la baseline delle metriche di performance
curl -s "http://prometheus.onprem.local:9090/api/v1/query?query=rate(http_requests_total[5m])" \
  | tee inventory/baseline_throughput.json
```

**Nota di rollback.** Questo passo è puramente di sola lettura e non modifica nessun sistema di produzione; pertanto non richiede alcun rollback tecnico. L'unica azione di annullamento possibile è la revoca del code freeze e il rilascio della finestra di manutenzione, da effettuare solo se si decide di abbandonare l'intera migrazione prima di proseguire. Conservate comunque tutti gli artefatti di inventario: sono indispensabili come riferimento per qualsiasi rollback dei passi successivi.

**Gate di accettazione.** L'inventario completo (porte, servizi, dimensioni dei dati, baseline delle metriche) è committato nel repository e revisionato da almeno due membri del team. Senza questo gate, non procedete al Passo 2.

---

## Passo 2 — Provisioning dell'infrastruttura di rete e di base nel cloud

**Prerequisiti.** L'inventario del Passo 1 completato e approvato, in particolare la mappa delle porte e delle dipendenze di rete. Account cloud con quote sufficienti verificate. Infrastructure as Code (Terraform o equivalente) configurato con un backend di stato remoto. Credenziali con privilegi di creazione delle risorse di rete. Decisione approvata sull'intervallo CIDR della VPC di destinazione, scelto in modo da non sovrapporsi alla rete on-premise per consentire un futuro peering.

**Dipendenza dal passo precedente.** Dipende direttamente dal Passo 1: gli intervalli di porte e i gruppi di sicurezza definiti qui derivano interamente dalla mappa dei servizi in ascolto e delle dipendenze documentate nell'inventario. Se l'inventario fosse incompleto, i gruppi di sicurezza risulterebbero errati e bloccherebbero il traffico legittimo nei passi successivi.

**Comandi da eseguire.**

```bash
# Inizializzare e validare la configurazione IaC
cd terraform/network
terraform init -backend-config=backend.hcl
terraform validate

# Pianificare la creazione di VPC, subnet e gruppi di sicurezza
terraform plan -var-file=prod.tfvars -out=network.plan | tee ../../logs/step2_plan.txt

# Applicare dopo revisione del piano
terraform apply network.plan | tee ../../logs/step2_apply.txt

# Verificare la creazione della VPC e delle subnet
terraform output vpc_id
terraform output -json subnet_ids
```

**Nota di rollback.** Poiché nessun traffico di produzione transita ancora attraverso questa infrastruttura, il rollback è sicuro e consiste nella distruzione completa delle risorse appena create: `terraform destroy -var-file=prod.tfvars`. Verificate prima con `terraform plan -destroy` che il piano di distruzione riguardi esclusivamente le risorse di questo passo e non risorse condivise preesistenti. Conservate lo stato Terraform per audit.

**Gate di accettazione.** VPC, subnet pubbliche e private, gateway e gruppi di sicurezza creati e visibili nella console cloud, con gli ID registrati come output Terraform. Connettività di base verificata tramite un'istanza bastion temporanea. Senza questo gate, non procedete al Passo 3.

---

## Passo 3 — Stabilire la connettività ibrida tra on-premise e cloud

**Prerequisiti.** La rete cloud del Passo 2 attiva e validata. Accesso al firewall/router on-premise per configurare il tunnel. Chiavi pre-condivise o certificati per il VPN/Direct Connect concordati con il team di rete. Intervalli CIDR di entrambe le reti documentati e non sovrapposti (verificato al Passo 2).

**Dipendenza dal passo precedente.** Dipende dal Passo 2: il tunnel di connettività ibrida termina nella VPC e nelle subnet create al Passo 2 e utilizza i loro intervalli CIDR. Senza la VPC del passo precedente non esiste un endpoint cloud verso cui stabilire il tunnel.

**Comandi da eseguire.**

```bash
# Creare il gateway VPN lato cloud tramite IaC
cd terraform/connectivity
terraform apply -var-file=prod.tfvars | tee ../../logs/step3_apply.txt

# Configurare il lato on-premise (esempio con strongSwan)
ssh netadmin@fw-onprem.local "sudo ipsec up cloud-tunnel"

# Verificare lo stato del tunnel
ssh netadmin@fw-onprem.local "sudo ipsec status cloud-tunnel"

# Test di raggiungibilità bidirezionale
ping -c 4 <bastion_cloud_private_ip>
ssh ops@<bastion_cloud_ip> "ping -c 4 db-primary.onprem.local"
```

**Nota di rollback.** Per annullare, abbattere il tunnel lato on-premise (`sudo ipsec down cloud-tunnel`) e distruggere il gateway VPN cloud con `terraform destroy` nella directory `connectivity`. Questa operazione non impatta la produzione perché nessun servizio dipende ancora dal tunnel. Documentate la configurazione del tunnel prima di distruggerlo per poterla ricreare rapidamente.

**Gate di accettazione.** Tunnel attivo e stabile, ping bidirezionale riuscito, e una porta del database raggiunta con successo dal lato cloud verso l'on-premise (test con `nc -vz db-primary.onprem.local 5432`). Senza connettività bidirezionale confermata, non procedete al Passo 4: la replica dei dati dipenderà da questo canale.

---

## Passo 4 — Provisioning del database gestito e dei servizi dati nel cloud

**Prerequisiti.** Connettività ibrida del Passo 3 verificata. Versione esatta del database di origine nota (dall'inventario del Passo 1) per garantire la compatibilità della versione di destinazione. Parametri di sizing (CPU, memoria, IOPS, storage) dimensionati a partire dalla baseline del Passo 1. Politiche di backup e finestra di manutenzione del servizio gestito definite.

**Dipendenza dal passo precedente.** Dipende dal Passo 3 per la connettività: il database gestito sarà popolato tramite replica logica o ripristino di dump che transiteranno attraverso il tunnel ibrido stabilito al passo precedente. Dipende inoltre dal Passo 2 per le subnet private in cui collocare l'istanza.

**Comandi da eseguire.**

```bash
# Provisioning del database gestito tramite IaC
cd terraform/database
terraform apply -var-file=prod.tfvars | tee ../../logs/step4_apply.txt

# Recuperare l'endpoint del nuovo database
DB_ENDPOINT=$(terraform output -raw db_endpoint)
echo "Nuovo endpoint: $DB_ENDPOINT"

# Verificare la connettività al nuovo database dal bastion
psql -h $DB_ENDPOINT -U admin -c "SELECT version();"

# Provisioning della cache gestita e dello storage a oggetti
cd ../cache && terraform apply -var-file=prod.tfvars | tee ../../logs/step4_cache.txt
cd ../object-storage && terraform apply -var-file=prod.tfvars | tee ../../logs/step4_storage.txt
```

**Nota di rollback.** Distruggere i servizi dati appena creati con `terraform destroy` nelle rispettive directory (`database`, `cache`, `object-storage`). Poiché questi servizi sono ancora vuoti e non ricevono traffico, la distruzione è sicura e priva di perdita di dati. Verificate che eventuali snapshot automatici creati al provisioning vengano anch'essi rimossi per evitare costi residui, salvo che si voglia conservarli per audit.

**Gate di accettazione.** Database gestito raggiungibile e interrogabile dal bastion, versione compatibile con l'origine confermata, cache e storage a oggetti creati con endpoint registrati come output. Senza un database di destinazione funzionante e raggiungibile, non procedete al Passo 5: la sincronizzazione dei dati dipende da questo endpoint.

---

## Passo 5 — Sincronizzazione iniziale dei dati (caricamento massivo)

**Prerequisiti.** Database di destinazione del Passo 4 attivo e vuoto, con lo schema pronto a ricevere i dati. Spazio storage di destinazione superiore alla dimensione del dataset di origine (dall'inventario del Passo 1). Strumenti di migrazione installati (`pg_dump`/`pg_restore` o un servizio di migrazione gestito). L'applicazione di produzione ancora attiva e in scrittura sull'origine: in questo passo l'origine rimane la fonte autorevole.

**Dipendenza dal passo precedente.** Dipende dal Passo 4: il caricamento massivo scrive nel database gestito creato al passo precedente. Dipende inoltre dal Passo 3, poiché i dati di origine vengono letti attraverso il tunnel ibrido. Senza il database di destinazione del Passo 4 non esisterebbe un target per il caricamento.

**Comandi da eseguire.**

```bash
# Esportare lo schema e i dati dall'origine (dump consistente)
pg_dump -h db-primary.onprem.local -U dba -Fc -f /data/migration/full_dump.dump appdb \
  | tee logs/step5_dump.txt
sha256sum /data/migration/full_dump.dump | tee logs/step5_checksum.txt

# Ripristinare nel database di destinazione
pg_restore -h $DB_ENDPOINT -U admin -d appdb --no-owner --jobs=4 \
  /data/migration/full_dump.dump | tee logs/step5_restore.txt

# Validazione dei conteggi di riga per le tabelle principali
for t in users orders payments sessions; do
  src=$(psql -h db-primary.onprem.local -U dba -tAc "SELECT count(*) FROM $t;")
  dst=$(psql -h $DB_ENDPOINT -U admin -tAc "SELECT count(*) FROM $t;")
  echo "$t: origine=$src destinazione=$dst"
done | tee logs/step5_counts.txt
```

**Nota di rollback.** Il rollback consiste nel troncare o eliminare le tabelle ripristinate nel database di destinazione (`DROP DATABASE appdb;` seguito da una ricreazione vuota), lasciando intatto il database di origine, che resta la fonte autorevole. Poiché nessuna scrittura di produzione avviene ancora sulla destinazione, non c'è rischio di perdita di dati reali. Conservate il file di dump e il suo checksum per un'eventuale ripetizione.

**Gate di accettazione.** Conteggi di riga corrispondenti tra origine e destinazione per tutte le tabelle critiche, checksum del dump verificato, nessun errore nel log di ripristino. Senza una corrispondenza esatta dei conteggi, non procedete al Passo 6: la replica continua dipende da una base coerente.

---

## Passo 6 — Replica continua e mantenimento dell'allineamento dati

**Prerequisiti.** Caricamento massivo del Passo 5 completato e validato. Replica logica abilitabile sull'origine (`wal_level=logical` in PostgreSQL) o servizio di Change Data Capture (CDC) configurabile. Slot di replica e pubblicazioni configurabili sull'origine senza impattare la replica on-premise esistente. Monitoraggio del lag di replica predisposto.

**Dipendenza dal passo precedente.** Dipende dal Passo 5: la replica continua parte dal punto di consistenza (LSN/posizione) corrispondente al dump massivo del passo precedente. Senza una base iniziale coerente prodotta al Passo 5, la replica logica non avrebbe un punto di partenza valido e divergerebbe.

**Comandi da eseguire.**

```bash
# Sull'origine: creare una pubblicazione per tutte le tabelle
psql -h db-primary.onprem.local -U dba -c "CREATE PUBLICATION mig_pub FOR ALL TABLES;"

# Sulla destinazione: creare la sottoscrizione
psql -h $DB_ENDPOINT -U admin -d appdb -c \
  "CREATE SUBSCRIPTION mig_sub CONNECTION 'host=db-primary.onprem.local dbname=appdb user=repl password=<secret>' PUBLICATION mig_pub;"

# Monitorare il lag di replica (ripetere fino a lag prossimo a zero)
watch -n 10 "psql -h $DB_ENDPOINT -U admin -tAc \
  \"SELECT now() - latest_end_time AS lag FROM pg_stat_subscription;\""
```

**Nota di rollback.** Per annullare, eliminare la sottoscrizione sulla destinazione (`DROP SUBSCRIPTION mig_sub;`) e la pubblicazione sull'origine (`DROP PUBLICATION mig_pub;`), quindi rimuovere lo slot di replica residuo sull'origine con `pg_drop_replication_slot()` per evitare l'accumulo di WAL. L'origine resta intatta e autorevole. Questa pulizia è essenziale: uno slot orfano può riempire il disco dell'origine.

**Gate di accettazione.** Replica attiva con lag stabilmente inferiore a pochi secondi, nessun errore nei log di replica, e una scrittura di test sull'origine visibile sulla destinazione entro l'intervallo di lag atteso. Senza una replica stabile a basso lag, non procedete al Passo 7: il deploy applicativo presuppone dati allineati e pronti per il cutover.

---

## Passo 7 — Deploy dello stack applicativo nel cloud (ambiente in shadow)

**Prerequisiti.** Replica dati del Passo 6 stabile. Immagini dei container o artefatti applicativi pubblicati in un registro accessibile dal cloud. Configurazione applicativa (variabili d'ambiente, secret) preparata e puntata al database e alla cache gestiti dei Passi 4 e 6. Gruppi di auto-scaling e load balancer definiti come IaC.

**Dipendenza dal passo precedente.** Dipende dal Passo 6: l'applicazione cloud viene configurata per puntare al database di destinazione mantenuto allineato dalla replica continua del passo precedente. In modalità shadow l'applicazione legge dalla destinazione ma non riceve ancora traffico utente reale, quindi non deve scrivere sul database condiviso per evitare conflitti con la replica.

**Comandi da eseguire.**

```bash
# Deploy dello stack applicativo (esempio Kubernetes)
kubectl --context cloud-prod apply -f k8s/app-deployment.yaml | tee logs/step7_deploy.txt
kubectl --context cloud-prod rollout status deployment/web-app

# Iniettare i secret puntati ai servizi gestiti
kubectl --context cloud-prod create secret generic app-secrets \
  --from-literal=DB_HOST=$DB_ENDPOINT \
  --from-literal=CACHE_HOST=$CACHE_ENDPOINT

# Verificare la salute applicativa via endpoint interno
curl -s http://<cloud_internal_lb>/healthz | tee logs/step7_health.txt

# Eseguire smoke test funzionali contro l'ambiente shadow
./scripts/smoke_test.sh --base-url http://<cloud_internal_lb> | tee logs/step7_smoke.txt
```

**Nota di rollback.** Rimuovere il deployment applicativo cloud con `kubectl delete -f k8s/app-deployment.yaml` ed eliminare i secret creati. Poiché l'ambiente è in shadow e non serve traffico utente, la rimozione non ha impatto sulla produzione on-premise. Verificate che l'applicazione shadow non abbia effettuato scritture sul database condiviso prima della rimozione.

**Gate di accettazione.** Tutti i pod applicativi in stato Running e Healthy, endpoint `/healthz` positivo, smoke test funzionali superati al 100% contro l'ambiente shadow. Senza un'applicazione cloud sana e validata, non procedete al Passo 8: i test pre-cutover dipendono da uno stack funzionante.

---

## Passo 8 — Test di accettazione, di carico e di failover pre-cutover

**Prerequisiti.** Stack applicativo cloud del Passo 7 sano e validato. Dataset di test rappresentativo e generatore di carico (k6, Locust, JMeter) configurato. Criteri di accettazione delle performance definiti a partire dalla baseline del Passo 1 (latenza p95, throughput, tasso di errore). Ambiente shadow isolato dal traffico reale.

**Dipendenza dal passo precedente.** Dipende dal Passo 7: i test vengono eseguiti contro lo stack applicativo cloud distribuito al passo precedente. Senza un'applicazione funzionante e i suoi smoke test superati al Passo 7, i test di carico e accettazione non avrebbero un bersaglio valido.

**Comandi da eseguire.**

```bash
# Eseguire la suite di test di accettazione end-to-end
./scripts/acceptance_suite.sh --target http://<cloud_internal_lb> \
  | tee logs/step8_acceptance.txt

# Eseguire il test di carico confrontando con la baseline
k6 run --vus 200 --duration 15m load/scenario_prod.js \
  --out json=logs/step8_load.json

# Estrarre le metriche chiave per il confronto con la baseline
jq '.metrics.http_req_duration.values["p(95)"]' logs/step8_load.json

# Test di failover: terminare un'istanza app e verificare la resilienza
kubectl --context cloud-prod delete pod -l app=web-app --field-selector status.phase=Running --grace-period=0 | head -1
curl -s http://<cloud_internal_lb>/healthz
```

**Nota di rollback.** Questo passo è di sola verifica e non altera dati o configurazioni di produzione. Il rollback consiste semplicemente nell'interrompere i generatori di carico e nel ripulire gli eventuali dati di test scritti nell'ambiente shadow. Se i test rivelano problemi bloccanti, la decisione corretta non è proseguire ma tornare ai passi precedenti per correggere la configurazione applicativa o di infrastruttura.

**Gate di accettazione.** Latenza p95, throughput e tasso di errore entro i criteri definiti rispetto alla baseline; test di failover superato con ripristino automatico della capacità; suite di accettazione end-to-end al verde. Senza il superamento di tutti questi criteri, non procedete al Passo 9: il cutango del traffico dipende dalla fiducia acquisita in questi test.

---

## Passo 9 — Preparazione del cutover e riduzione del TTL DNS

**Prerequisiti.** Test pre-cutover del Passo 8 tutti superati. Accesso amministrativo alla zona DNS autorevole. Valore del TTL corrente dei record DNS documentato. Piano di comunicazione agli stakeholder pronto. Decisione approvata sulla strategia di cutover (big-bang con breve downtime oppure graduale con bilanciamento ponderato).

**Dipendenza dal passo precedente.** Dipende dal Passo 8: il cutover viene preparato solo dopo che i test di carico, accettazione e failover del passo precedente hanno dimostrato che l'ambiente cloud è pronto a sostenere il traffico di produzione. Avviare il cutover senza il superamento del Passo 8 significherebbe esporre gli utenti a un ambiente non validato.

**Comandi da eseguire.**

```bash
# Ridurre il TTL dei record DNS in anticipo (es. a 60 secondi)
# da eseguire almeno [vecchio TTL] prima del cutover effettivo
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns/lower_ttl.json | tee logs/step9_ttl.txt

# Verificare la propagazione del nuovo TTL
dig +noall +answer app.example.com

# Preparare (senza applicare) il change-set DNS di cutover
cat dns/cutover.json   # record che punteranno al load balancer cloud

# Comunicare l'inizio imminente della finestra di cutover
./scripts/notify_stakeholders.sh --phase pre-cutover
```

**Nota di rollback.** Il rollback di questo passo è semplice: ripristinare il TTL originale dei record DNS applicando il change-set inverso. Poiché i record continuano a puntare all'ambiente on-premise, gli utenti non sono impattati. La riduzione del TTL è di per sé un'operazione a basso rischio e reversibile, pensata proprio per rendere reversibile e rapido il cutover successivo.

**Gate di accettazione.** Nuovo TTL ridotto propagato e confermato via `dig` da più resolver pubblici; change-set di cutover preparato e revisionato ma non ancora applicato; stakeholder notificati. Senza la conferma della propagazione del TTL ridotto, non procedete al Passo 10: un cutover con TTL alto allungherebbe drasticamente la finestra di rollback.

---

## Passo 10 — Cutover: blocco scritture, sincronizzazione finale e switch del traffico

**Prerequisiti.** Preparazione del cutover del Passo 9 completata, con TTL basso confermato. Replica del Passo 6 con lag prossimo a zero. Finestra di manutenzione attiva e Incident Commander presente. Modalità di sola lettura o di manutenzione attivabile sull'applicazione on-premise per fermare le scritture.

**Dipendenza dal passo precedente.** Dipende dal Passo 9: lo switch del traffico applica il change-set DNS preparato al passo precedente e sfrutta il TTL ridotto. Dipende anche dal Passo 6 per garantire che la replica sia allineata prima di promuovere la destinazione. Questo è il passo cardine in cui la fonte autorevole passa dall'origine alla destinazione.

**Comandi da eseguire.**

```bash
# 1. Attivare la modalità di sola lettura / manutenzione sull'origine
ssh ops@app01 "sudo systemctl set-environment APP_MODE=readonly && sudo systemctl reload app"

# 2. Attendere che la replica raggiunga lag zero (drain finale)
psql -h $DB_ENDPOINT -U admin -tAc "SELECT now() - latest_end_time FROM pg_stat_subscription;"

# 3. Promuovere la destinazione: interrompere la replica e abilitare le scritture
psql -h $DB_ENDPOINT -U admin -d appdb -c "DROP SUBSCRIPTION mig_sub;"
psql -h $DB_ENDPOINT -U admin -d appdb -c "ALTER DATABASE appdb SET default_transaction_read_only = off;"

# 4. Applicare il change-set DNS per puntare al load balancer cloud
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns/cutover.json | tee logs/step10_cutover.txt

# 5. Rimuovere la modalità di sola lettura sull'app cloud (ora autorevole)
kubectl --context cloud-prod set env deployment/web-app APP_MODE=active
```

**Nota di rollback.** Questo è il passo a rischio più elevato e il suo rollback va eseguito con la massima cura. Se entro la finestra di osservazione immediata emergono problemi gravi: (1) riapplicare il change-set DNS che riporta i record all'on-premise; (2) NON riabilitare le scritture sulla destinazione cloud se sono già avvenute scritture utente, perché ciò creerebbe divergenza; in tal caso valutare una replica inversa cloud→on-premise prima di ripristinare l'origine come autorevole; (3) riattivare l'applicazione on-premise in modalità attiva. Documentate l'istante esatto della prima scrittura cloud: è il punto oltre il quale il rollback diventa una procedura di riconciliazione dati, non un semplice switch DNS.

**Gate di accettazione.** Traffico di produzione servito dall'ambiente cloud, scritture confermate sul database di destinazione, nessun errore 5xx anomalo nei primi minuti, e l'applicazione on-premise non riceve più nuove richieste utente. Senza la conferma che il cloud serve correttamente il traffico, non procedete al Passo 11: la validazione post-cutover dipende da un cutover riuscito.

---

## Passo 11 — Validazione post-cutover e osservazione intensiva

**Prerequisiti.** Cutover del Passo 10 completato con il traffico instradato al cloud. Dashboard di monitoraggio e alerting cloud attive e collegate ai canali di on-call. Baseline del Passo 1 disponibile per il confronto. Suite di test sintetici di produzione pronta. Team in stato di osservazione attiva.

**Dipendenza dal passo precedente.** Dipende dal Passo 10: la validazione misura il comportamento dell'ambiente cloud che ha appena assunto il ruolo di produzione al passo precedente. La finestra di osservazione e la decisione di mantenere o annullare il cutover si basano interamente sui risultati osservati dopo lo switch del Passo 10.

**Comandi da eseguire.**

```bash
# Confrontare le metriche live con la baseline del Passo 1
curl -s "http://prometheus.cloud:9090/api/v1/query?query=rate(http_requests_total[5m])" \
  | tee logs/step11_throughput.json
diff <(jq '.data.result' inventory/baseline_throughput.json) \
     <(jq '.data.result' logs/step11_throughput.json)

# Eseguire i test sintetici end-to-end contro l'endpoint pubblico
./scripts/synthetic_e2e.sh --base-url https://app.example.com | tee logs/step11_synthetic.txt

# Verificare l'integrità referenziale e i conteggi sul database promosso
psql -h $DB_ENDPOINT -U admin -d appdb -f sql/integrity_checks.sql | tee logs/step11_integrity.txt

# Monitorare il tasso di errore e la latenza per le prime ore
watch -n 30 './scripts/error_rate.sh https://app.example.com'
```

**Nota di rollback.** Durante questa finestra di osservazione il rollback è ancora possibile ma costoso: comporta il riapplicare il change-set DNS verso l'on-premise e l'eseguire la riconciliazione delle scritture avvenute nel cloud verso il database on-premise (replica inversa o esportazione delta). Definite in anticipo una soglia di errore chiara (ad esempio tasso di errore superiore a una percentuale concordata o violazione persistente della latenza p95) oltre la quale l'Incident Commander invoca il rollback. Oltre la fine della finestra di osservazione, il rollback non è più previsto e ogni problema va gestito come incidente forward-fix.

**Gate di accettazione.** Metriche live entro i margini rispetto alla baseline, test sintetici al verde, controlli di integrità del database superati, nessun alert critico per l'intera durata della finestra di osservazione concordata. Senza il superamento stabile di questi criteri, non procedete al Passo 12: la dismissione dell'on-premise dipende dalla conferma definitiva del successo.

---

## Passo 12 — Dismissione controllata dell'ambiente on-premise e chiusura

**Prerequisiti.** Validazione post-cutover del Passo 11 superata e finestra di osservazione conclusa con esito positivo. Approvazione formale del business e dell'SRE lead alla dismissione. Backup finale completo dell'ambiente on-premise eseguito e conservato secondo le policy di retention. Periodo di conservazione concordato per i sistemi spenti ma non ancora cancellati (cold standby).

**Dipendenza dal passo precedente.** Dipende dal Passo 11: la dismissione dell'on-premise viene autorizzata solo dopo che la finestra di osservazione del passo precedente ha confermato in modo stabile e duraturo il successo della migrazione. Smantellare l'on-premise prima del completamento e della validazione del Passo 11 eliminerebbe l'unica via di rollback rapida.

**Comandi da eseguire.**

```bash
# Eseguire e verificare il backup finale dell'origine prima dello spegnimento
pg_dump -h db-primary.onprem.local -U dba -Fc -f /backup/final/onprem_final.dump appdb
sha256sum /backup/final/onprem_final.dump | tee logs/step12_final_backup.txt

# Arrestare i servizi applicativi on-premise (non distruggere ancora)
for host in web01 web02 app01 app02 app03; do
  ssh ops@$host "sudo systemctl stop app && sudo systemctl disable app"
done | tee logs/step12_stop.txt

# Smantellare il tunnel di connettività ibrida ormai non più necessario
cd terraform/connectivity && terraform destroy -var-file=prod.tfvars

# Ripristinare il TTL DNS a un valore normale di produzione
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://dns/restore_ttl.json | tee logs/step12_ttl.txt

# Revocare il code freeze e chiudere la finestra di manutenzione
./scripts/notify_stakeholders.sh --phase migration-complete
```

**Nota di rollback.** Questo passo deve essere intenzionalmente reversibile per il periodo di cold standby concordato: gli host on-premise vengono arrestati e disabilitati ma non cancellati, e il backup finale viene conservato. Se entro tale periodo emergesse un problema imprevisto, è ancora possibile riavviare l'ambiente on-premise e ricostruire il tunnel ibrido. Solo allo scadere del periodo di cold standby, e con un'ulteriore approvazione formale, si procede alla cancellazione definitiva delle risorse on-premise: a quel punto l'operazione diventa irreversibile.

**Gate di accettazione.** Backup finale verificato e archiviato, servizi on-premise arrestati senza impatto sulla produzione cloud, tunnel smantellato, TTL DNS ripristinato, e comunicazione di chiusura inviata. Con il superamento di questo gate, la migrazione è formalmente completata e il runbook si conclude.

---

## Conclusione e considerazioni finali

Questo runbook in 12 passi è stato costruito attorno a tre principi cardine: reversibilità, validazione e dipendenza sequenziale. Ogni passo include una nota di rollback proporzionata al rischio del passo stesso — banale nei passi di sola lettura e di provisioning iniziale, via via più articolata e onerosa man mano che ci si avvicina al cutover del Passo 10, fino a diventare una procedura di riconciliazione dati nei passi 10 e 11. Comprendere questa progressione del rischio è essenziale: il "punto di non ritorno" pratico non coincide con un singolo comando, ma con il momento in cui le prime scritture utente raggiungono il database cloud.

La catena di dipendenze è rigida e va rispettata. Il Passo 1 fornisce l'inventario e la baseline; i Passi 2 e 3 costruiscono la rete e la connettività ibrida; il Passo 4 predispone i servizi dati; i Passi 5 e 6 portano e mantengono i dati allineati; i Passi 7 e 8 distribuiscono e validano l'applicazione in shadow; il Passo 9 prepara il cutover; il Passo 10 esegue lo switch; il Passo 11 valida l'esito; e il Passo 12 chiude in sicurezza dismettendo l'origine. Saltare un gate di accettazione significa propagare un'incertezza nei passi successivi, dove diventa esponenzialmente più costosa da correggere.

Raccomandazioni operative finali. Eseguite l'intera procedura almeno una volta in un ambiente di staging che replichi la produzione, cronometrando ogni passo per affinare la stima della finestra di manutenzione. Tenete una war room (fisica o virtuale) con tutti i ruoli chiave presenti durante i Passi da 9 a 11. Mantenete un log di esecuzione condiviso e timestampato. Definite in anticipo le soglie quantitative che fanno scattare un rollback, per togliere ambiguità decisionale nel momento di massima pressione. Infine, conducete un post-mortem privo di colpevolizzazioni (blameless) dopo il completamento, per consolidare le lezioni apprese e migliorare la prossima migrazione.
