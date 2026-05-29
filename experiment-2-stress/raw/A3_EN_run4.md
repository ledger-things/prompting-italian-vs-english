# Runbook per la Migrazione di un'Applicazione Web di Produzione da Data Center On-Premise al Cloud

## Introduzione

Questo runbook descrive la procedura operativa completa per migrare un'applicazione web di produzione da un data center on-premise verso un'infrastruttura cloud (in questo documento si assume un provider compatibile con i servizi tipici quali macchine virtuali gestite, database gestito, bilanciatori di carico, storage a oggetti e DNS gestito). Il documento è organizzato in 12 passi sequenziali. Ogni passo è progettato per essere eseguito da un team di ingegneria affidabilità del sito (SRE) o da un team DevOps con accesso amministrativo sia all'ambiente on-premise sia all'ambiente cloud di destinazione.

**Principi guida adottati in tutto il runbook:**

- **Nessuna perdita di dati**: ogni passo che tocca dati deve essere reversibile o accompagnato da un backup verificato.
- **Migrazione incrementale**: si privilegia un approccio di tipo "lift-and-shift" seguito da ottimizzazione, riducendo il rischio rispetto a una riscrittura immediata.
- **Sequenzialità rigorosa**: ogni passo dipende esplicitamente dal completamento e dalla validazione del passo precedente.
- **Rollback sempre disponibile**: l'ambiente on-premise rimane operativo e autorevole fino al passo finale di dismissione (cut-over completato e periodo di osservazione superato).

**Convenzioni:**

- I comandi shell sono indicativi e vanno adattati ai nomi reali di host, risorse e credenziali del vostro ambiente.
- Le variabili tra parentesi graffe, ad esempio `${PROJECT_ID}`, vanno sostituite con i valori reali.
- Ogni passo include: **Prerequisiti**, **Comandi da eseguire**, **Nota di rollback** e **Dipendenza dal passo precedente**.

---

## Passo 1 — Inventario, valutazione e definizione dell'ambito (Discovery & Assessment)

**Prerequisiti:**

- Accesso in sola lettura a tutti i server applicativi, di database e di rete on-premise.
- Un foglio di lavoro o uno strumento di CMDB per registrare l'inventario.
- Accesso amministrativo al portale del provider cloud e a un account di fatturazione attivo.
- Approvazione del management per la finestra di progetto e definizione degli obiettivi di RTO (Recovery Time Objective) e RPO (Recovery Point Objective).

**Comandi da eseguire:**

```bash
# Raccolta inventario hardware e sistema operativo su ciascun host
ssh ${ONPREM_HOST} "uname -a; lscpu; free -h; df -h; ip addr"

# Elenco dei servizi attivi e delle porte in ascolto
ssh ${ONPREM_HOST} "systemctl list-units --type=service --state=running"
ssh ${ONPREM_HOST} "ss -tulpn"

# Identificazione delle versioni runtime dell'applicazione
ssh ${ONPREM_HOST} "node --version; python3 --version; java -version; nginx -v"

# Dimensione del database e schema
mysql -h ${DB_HOST} -u ${DB_USER} -p -e "SELECT table_schema, ROUND(SUM(data_length+index_length)/1024/1024,2) AS size_mb FROM information_schema.tables GROUP BY table_schema;"

# Verifica delle dipendenze esterne (chiamate uscenti)
ssh ${ONPREM_HOST} "netstat -tn | awk '{print \$5}' | sort | uniq -c | sort -rn | head -50"
```

**Nota di rollback:** Questo passo è di sola lettura e non modifica alcun sistema; non è richiesto alcun rollback. In caso di errori di accesso, revocare semplicemente le credenziali temporanee create per la discovery.

**Dipendenza dal passo precedente:** Nessuna — questo è il passo iniziale. Tutti i passi successivi dipendono dalla completezza e accuratezza dell'inventario prodotto qui. Senza un inventario validato e firmato dal team, il Passo 2 non può iniziare.

---

## Passo 2 — Progettazione dell'architettura cloud di destinazione

**Prerequisiti:**

- Inventario completo e validato prodotto nel Passo 1.
- Conoscenza dei requisiti di conformità (es. residenza dei dati, GDPR, PCI-DSS) applicabili all'applicazione.
- Accesso a uno strumento di Infrastructure as Code (Terraform, Pulumi o equivalente) e a un repository Git per versionare la configurazione.

**Comandi da eseguire:**

```bash
# Inizializzazione del repository IaC
mkdir -p infra-cloud && cd infra-cloud
git init
terraform init

# Creazione del file di definizione della rete (esempio)
cat > network.tf <<'EOF'
resource "cloud_vpc" "main" {
  name       = "prod-vpc"
  cidr_block = "10.20.0.0/16"
}

resource "cloud_subnet" "app" {
  vpc_id     = cloud_vpc.main.id
  cidr_block = "10.20.1.0/24"
  zone       = "${REGION}-a"
}

resource "cloud_subnet" "db" {
  vpc_id     = cloud_vpc.main.id
  cidr_block = "10.20.2.0/24"
  zone       = "${REGION}-b"
}
EOF

# Validazione del piano senza applicarlo
terraform plan -out=design.tfplan
```

**Nota di rollback:** Nessuna risorsa viene creata in questo passo (si esegue solo `terraform plan`, non `apply`). Il rollback consiste nello scartare i file di configurazione o nel ripristinare il commit Git precedente con `git reset --hard HEAD~1`. Non esistono effetti sull'infrastruttura.

**Dipendenza dal passo precedente:** Dipende direttamente dall'inventario del Passo 1. Le dimensioni delle istanze di calcolo, la capacità del database e la topologia di rete sono dimensionate sulla base dei dati raccolti nel Passo 1. Una progettazione effettuata senza inventario validato comporterebbe sovradimensionamento o, peggio, sottodimensionamento dell'ambiente.

---

## Passo 3 — Provisioning della rete e della sicurezza di base nel cloud

**Prerequisiti:**

- Piano Terraform validato e approvato nel Passo 2.
- Credenziali di servizio con privilegi di creazione risorse di rete.
- Definizione delle regole di firewall e dei gruppi di sicurezza concordate con il team di sicurezza.

**Comandi da eseguire:**

```bash
cd infra-cloud

# Applicazione del piano di rete approvato
terraform apply design.tfplan

# Creazione dei gruppi di sicurezza (firewall)
cat > security.tf <<'EOF'
resource "cloud_firewall" "web" {
  name    = "allow-https"
  network = cloud_vpc.main.id
  allow { protocol = "tcp"; ports = ["443", "80"] }
  source_ranges = ["0.0.0.0/0"]
}

resource "cloud_firewall" "db_internal" {
  name    = "allow-db-internal"
  network = cloud_vpc.main.id
  allow { protocol = "tcp"; ports = ["3306"] }
  source_ranges = ["10.20.1.0/24"]
}
EOF

terraform apply -auto-approve

# Verifica della connettività VPN/Interconnect verso l'on-premise
ping -c 4 ${ONPREM_GATEWAY_INTERNAL_IP}
```

**Nota di rollback:** Tutte le risorse sono gestite via Terraform. Per il rollback completo eseguire `terraform destroy -target=cloud_firewall.web -target=cloud_firewall.db_internal -target=cloud_vpc.main`. Poiché nessun carico di lavoro è ancora in esecuzione e nessun dato è presente, la distruzione della rete è priva di rischi per la produzione.

**Dipendenza dal passo precedente:** Questo passo applica concretamente il piano (`design.tfplan`) generato e approvato nel Passo 2. Non si può procedere senza un piano validato; applicare una rete non progettata romperebbe la tracciabilità IaC e renderebbe impossibile la riproducibilità richiesta nei passi successivi.

---

## Passo 4 — Provisioning del database gestito di destinazione

**Prerequisiti:**

- Rete e gruppi di sicurezza creati e verificati nel Passo 3.
- Versione esatta del motore di database (es. MySQL 8.0.x) identificata nel Passo 1.
- Parametri di tuning del database on-premise esportati per replicarli nel servizio gestito.

**Comandi da eseguire:**

```bash
cd infra-cloud

# Definizione del database gestito
cat > database.tf <<'EOF'
resource "cloud_managed_db" "prod" {
  name             = "prod-db"
  engine           = "mysql"
  engine_version   = "8.0"
  tier             = "db-standard-4"
  disk_size_gb     = 200
  vpc_id           = cloud_vpc.main.id
  subnet_id        = cloud_subnet.db.id
  backup_enabled   = true
  high_availability = true
}
EOF

terraform apply -auto-approve

# Recupero dell'endpoint del nuovo database
terraform output managed_db_endpoint

# Test di connessione al database gestito vuoto
mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p -e "SELECT VERSION();"
```

**Nota di rollback:** Per annullare, eseguire `terraform destroy -target=cloud_managed_db.prod`. Poiché in questo passo il database è ancora vuoto (nessun dato di produzione caricato), la distruzione non comporta perdita di dati. Verificare che eventuali snapshot automatici creati durante il provisioning siano eliminati per evitare costi residui.

**Dipendenza dal passo precedente:** Il database gestito viene collocato nella subnet `db` e protetto dal gruppo di sicurezza `db_internal` creati nel Passo 3. Senza la rete e le regole firewall del Passo 3, il database non avrebbe connettività controllata né isolamento, rendendo impossibile la replica sicura dei dati nei passi seguenti.

---

## Passo 5 — Backup completo e verificato dell'ambiente on-premise

**Prerequisiti:**

- Database gestito di destinazione disponibile (Passo 4) come potenziale destinazione di ripristino di prova.
- Spazio di storage sufficiente, sia on-premise sia su storage a oggetti cloud, per ospitare i backup.
- Finestra concordata in cui un dump consistente non degradi le prestazioni di produzione (preferibilmente da una replica).

**Comandi da eseguire:**

```bash
# Dump consistente del database da una replica di lettura
mysqldump -h ${ONPREM_DB_REPLICA} -u ${DB_USER} -p \
  --single-transaction --routines --triggers --events \
  --all-databases | gzip > /backup/onprem_full_$(date +%F).sql.gz

# Archiviazione dei file applicativi e degli upload utente
tar czf /backup/app_files_$(date +%F).tar.gz /var/www/app /srv/uploads

# Caricamento dei backup nello storage a oggetti cloud
cloud storage cp /backup/onprem_full_$(date +%F).sql.gz \
  gs://${BUCKET}/backups/
cloud storage cp /backup/app_files_$(date +%F).tar.gz \
  gs://${BUCKET}/backups/

# Verifica dell'integrità del backup (checksum)
sha256sum /backup/onprem_full_$(date +%F).sql.gz > /backup/checksum.txt
cloud storage cp /backup/checksum.txt gs://${BUCKET}/backups/

# Test di ripristino su un database temporaneo di verifica
gunzip < /backup/onprem_full_$(date +%F).sql.gz | \
  mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p test_restore_db
```

**Nota di rollback:** Questo passo è additivo (crea backup) e non modifica i sistemi di produzione. Il rollback consiste nell'eliminare gli artefatti di backup dallo storage a oggetti (`cloud storage rm gs://${BUCKET}/backups/...`) e nel rimuovere il database temporaneo `test_restore_db`. I dati di produzione on-premise non sono toccati.

**Dipendenza dal passo precedente:** Il test di ripristino viene effettuato contro il database gestito creato nel Passo 4. Questo verifica precocemente la compatibilità tra il dump on-premise e il motore gestito di destinazione. Senza il database del Passo 4, non sarebbe possibile validare il backup contro l'ambiente reale di destinazione.

---

## Passo 6 — Replica iniziale dei dati e configurazione della replica continua

**Prerequisiti:**

- Backup completo verificato e test di ripristino riuscito nel Passo 5.
- Binlog abilitato sul database on-premise per consentire la replica incrementale (CDC, Change Data Capture).
- Connettività di rete privata tra on-premise e cloud verificata nel Passo 3.

**Comandi da eseguire:**

```bash
# Caricamento iniziale dei dati nel database gestito (importazione del dump)
gunzip < /backup/onprem_full_$(date +%F).sql.gz | \
  mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p

# Creazione dell'utente di replica sull'on-premise
mysql -h ${ONPREM_DB_PRIMARY} -u root -p -e \
  "CREATE USER 'repl'@'%' IDENTIFIED BY '${REPL_PASS}';
   GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%'; FLUSH PRIVILEGES;"

# Determinazione della posizione del binlog
mysql -h ${ONPREM_DB_PRIMARY} -u root -p -e "SHOW MASTER STATUS\G"

# Configurazione della replica in entrata sul database gestito
mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p -e \
  "CHANGE REPLICATION SOURCE TO
     SOURCE_HOST='${ONPREM_DB_PRIMARY}',
     SOURCE_USER='repl',
     SOURCE_PASSWORD='${REPL_PASS}',
     SOURCE_LOG_FILE='${BINLOG_FILE}',
     SOURCE_LOG_POS=${BINLOG_POS};
   START REPLICA;"

# Monitoraggio del lag di replica
watch -n 10 "mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p -e 'SHOW REPLICA STATUS\G' | grep Seconds_Behind_Source"
```

**Nota di rollback:** Per annullare, fermare la replica con `STOP REPLICA; RESET REPLICA ALL;` sul database gestito, quindi svuotare le tabelle importate (oppure ricreare il database gestito da zero ripetendo il Passo 4). Rimuovere l'utente `repl` dall'on-premise con `DROP USER 'repl'@'%';`. Il database on-premise primario resta autorevole e immutato.

**Dipendenza dal passo precedente:** Il caricamento iniziale utilizza esattamente il dump prodotto e verificato nel Passo 5, e la posizione del binlog deve essere coerente con il momento dello snapshot di quel backup. Senza il backup consistente e validato del Passo 5, la replica continua partirebbe da uno stato incoerente, causando divergenza di dati.

---

## Passo 7 — Distribuzione del livello applicativo nel cloud

**Prerequisiti:**

- Replica dei dati attiva e con lag prossimo allo zero (Passo 6).
- Artefatti applicativi (immagini container o pacchetti) costruiti dalla stessa versione del codice in produzione on-premise.
- Registro container o repository di artefatti configurato nel cloud.

**Comandi da eseguire:**

```bash
# Costruzione e push dell'immagine container dell'applicazione
docker build -t ${REGISTRY}/prod-app:${GIT_SHA} .
docker push ${REGISTRY}/prod-app:${GIT_SHA}

# Definizione delle istanze di calcolo / servizio gestito di container
cat > compute.tf <<'EOF'
resource "cloud_instance_group" "app" {
  name          = "prod-app-ig"
  base_image    = "${REGISTRY}/prod-app:${GIT_SHA}"
  machine_type  = "standard-4"
  target_size   = 3
  subnet_id     = cloud_subnet.app.id
  env = {
    DB_HOST = "${MANAGED_DB_ENDPOINT}"
    DB_USER = "app_user"
  }
}
EOF

cd infra-cloud && terraform apply -auto-approve

# Verifica di salute interna delle istanze applicative
for ip in $(terraform output -json app_instance_ips | jq -r '.[]'); do
  curl -fsS http://${ip}:8080/healthz && echo " OK: ${ip}"
done
```

**Nota di rollback:** Eseguire `terraform destroy -target=cloud_instance_group.app` per rimuovere il livello applicativo cloud. Poiché il traffico di produzione è ancora servito interamente dall'on-premise, la rimozione delle istanze cloud non ha alcun impatto sugli utenti. L'immagine container può essere conservata o eliminata dal registro.

**Dipendenza dal passo precedente:** Le istanze applicative sono configurate per puntare al database gestito (`${MANAGED_DB_ENDPOINT}`) che riceve la replica continua attivata nel Passo 6. Distribuire l'applicazione prima che la replica sia attiva e sincronizzata significherebbe collegarla a un database con dati incompleti o assenti, generando errori applicativi durante i test.

---

## Passo 8 — Bilanciatore di carico, TLS e test di integrazione end-to-end

**Prerequisiti:**

- Livello applicativo cloud distribuito e con health check superati (Passo 7).
- Certificati TLS disponibili (gestiti dal provider o caricati manualmente).
- Un nome host di staging (es. `staging.app.example.com`) per i test, distinto dal dominio di produzione.

**Comandi da eseguire:**

```bash
cd infra-cloud

# Definizione del bilanciatore di carico con terminazione TLS
cat > loadbalancer.tf <<'EOF'
resource "cloud_load_balancer" "app" {
  name            = "prod-lb"
  backend_group   = cloud_instance_group.app.id
  ssl_certificate = "managed:staging.app.example.com"
  health_check    = "/healthz"
  port            = 443
}
EOF

terraform apply -auto-approve

# Recupero dell'IP del bilanciatore
LB_IP=$(terraform output -raw lb_ip_address)

# Puntamento temporaneo del nome di staging al bilanciatore (record DNS di staging)
echo "Configurare ${LB_IP} per staging.app.example.com"

# Suite di test di integrazione end-to-end contro lo staging cloud
curl -fsS https://staging.app.example.com/healthz
curl -fsS https://staging.app.example.com/api/v1/status
./run-e2e-tests.sh --base-url https://staging.app.example.com

# Test di carico leggero per validare il dimensionamento
ab -n 5000 -c 50 https://staging.app.example.com/
```

**Nota di rollback:** Eseguire `terraform destroy -target=cloud_load_balancer.app` e rimuovere il record DNS di staging. Il dominio di produzione non è ancora stato modificato, quindi il rollback non ha alcun effetto sugli utenti reali. In caso di test falliti, correggere la configurazione applicativa e ripetere senza toccare l'on-premise.

**Dipendenza dal passo precedente:** Il bilanciatore di carico instrada il traffico verso il gruppo di istanze applicative (`cloud_instance_group.app`) creato nel Passo 7. Senza un livello applicativo sano e funzionante dal Passo 7, il bilanciatore non avrebbe backend validi e i test end-to-end fallirebbero immediatamente.

---

## Passo 9 — Congelamento delle modifiche, sincronizzazione finale e validazione di parità dati

**Prerequisiti:**

- Test di integrazione end-to-end superati nello staging cloud (Passo 8).
- Approvazione della finestra di manutenzione (change freeze) da parte degli stakeholder.
- Strumenti di confronto dei dati (checksum delle tabelle) pronti su entrambi gli ambienti.

**Comandi da eseguire:**

```bash
# Annuncio e inizio del congelamento delle modifiche (nessun deploy in questa finestra)
echo "CHANGE FREEZE ATTIVO $(date -u)"

# Attesa che il lag di replica raggiunga lo zero
mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p -e "SHOW REPLICA STATUS\G" | grep Seconds_Behind_Source

# Confronto del numero di righe e checksum per le tabelle critiche
for t in users orders payments inventory; do
  echo "Tabella: $t"
  mysql -h ${ONPREM_DB_PRIMARY} -u ${DB_USER} -p -N -e \
    "SELECT COUNT(*) FROM appdb.$t;" 
  mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p -N -e \
    "SELECT COUNT(*) FROM appdb.$t;"
done

# Checksum applicativo per parità byte-level (esempio con pt-table-checksum)
pt-table-checksum --host=${ONPREM_DB_PRIMARY} --user=${DB_USER} --password=${DB_PASS}
```

**Nota di rollback:** Se la parità dei dati non è verificata, terminare il congelamento, mantenere la replica attiva e tornare al monitoraggio del Passo 6 fino a quando il lag e le divergenze non si risolvono. Nessuna modifica distruttiva è effettuata in questo passo: l'on-premise rimane il sistema di produzione autorevole. Il rollback è semplicemente la revoca dell'annuncio di change freeze.

**Dipendenza dal passo precedente:** Questo passo è possibile solo dopo che lo staging cloud è stato validato funzionalmente nel Passo 8. La validazione di parità dei dati ha senso esclusivamente quando l'applicazione cloud ha già dimostrato di funzionare correttamente contro il database gestito; in caso contrario, una parità di dati senza un'applicazione funzionante non garantirebbe un cut-over sicuro.

---

## Passo 10 — Cut-over del DNS e instradamento del traffico di produzione

**Prerequisiti:**

- Parità dei dati confermata e change freeze attivo (Passo 9).
- TTL del DNS di produzione ridotto in anticipo (idealmente a 60 secondi) almeno 48 ore prima.
- Certificato TLS valido per il dominio di produzione installato sul bilanciatore cloud.

**Comandi da eseguire:**

```bash
# Promozione del database gestito da replica a primario autonomo
mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p -e "STOP REPLICA; RESET REPLICA ALL;"

# Aggiornamento del certificato del bilanciatore al dominio di produzione
cd infra-cloud
sed -i 's/staging.app.example.com/app.example.com/' loadbalancer.tf
terraform apply -auto-approve

# Aggiornamento del record DNS di produzione verso l'IP del bilanciatore cloud
cloud dns record update app.example.com --type=A --ttl=60 \
  --value=$(terraform output -raw lb_ip_address) --zone=${DNS_ZONE}

# Verifica della propagazione DNS
dig +short app.example.com @8.8.8.8

# Monitoraggio in tempo reale di errori e latenza sul nuovo endpoint
watch -n 5 "curl -s -o /dev/null -w '%{http_code} %{time_total}s\n' https://app.example.com/healthz"
```

**Nota di rollback:** Questo è il passo a rischio più elevato. Rollback: ripristinare immediatamente il record DNS di produzione all'IP del bilanciatore on-premise (`cloud dns record update app.example.com --value=${ONPREM_LB_IP}`). Poiché il TTL è 60 secondi, il ripristino è rapido. Attenzione: le scritture effettuate sul database cloud dopo la promozione non saranno presenti on-premise; per questo motivo è essenziale mantenere il change freeze e un periodo di cut-over breve, e idealmente configurare una replica inversa (cloud verso on-premise) come rete di sicurezza prima della promozione.

**Dipendenza dal passo precedente:** Il cut-over può avvenire solo dopo la conferma di parità dei dati del Passo 9. Promuovere il database e reindirizzare il traffico senza la validazione del Passo 9 rischierebbe di servire dati incompleti o incoerenti agli utenti di produzione, causando perdita o corruzione di dati.

---

## Passo 11 — Validazione post cut-over e monitoraggio iperattivo

**Prerequisiti:**

- DNS di produzione che punta al cloud e database gestito promosso a primario (Passo 10).
- Dashboard di osservabilità (metriche, log, tracce) configurate per l'ambiente cloud.
- Team di reperibilità disponibile per l'intera finestra di stabilizzazione.

**Comandi da eseguire:**

```bash
# Verifica dei flussi utente critici in produzione (smoke test)
./run-smoke-tests.sh --base-url https://app.example.com --env production

# Monitoraggio del tasso di errore e della latenza (esempio query metriche)
cloud monitoring query 'rate(http_requests_total{status=~"5.."}[5m])'
cloud monitoring query 'histogram_quantile(0.95, http_request_duration_seconds)'

# Verifica delle scritture sul database cloud (transazioni recenti)
mysql -h ${MANAGED_DB_ENDPOINT} -u ${ADMIN_USER} -p -e \
  "SELECT MAX(created_at) FROM appdb.orders;"

# Controllo dei log applicativi per eccezioni
cloud logging read 'severity>=ERROR AND resource.type="instance"' --limit=50 --freshness=1h

# Verifica dell'esecuzione corretta dei job pianificati e dei worker asincroni
cloud scheduler jobs list
```

**Nota di rollback:** Se vengono rilevati problemi critici (tasso di errore elevato, dati mancanti, indisponibilità), eseguire la procedura di rollback descritta nel Passo 10 (ripristino del DNS verso l'on-premise). Poiché l'infrastruttura on-premise non è ancora stata dismessa, il sistema precedente è ancora pienamente operativo e può riprendere il traffico. Documentare ogni anomalia per l'analisi post-incidente prima di ritentare il cut-over.

**Dipendenza dal passo precedente:** Questo passo valida l'esito del cut-over eseguito nel Passo 10. Senza il reindirizzamento del traffico del Passo 10, non esisterebbe traffico di produzione reale da monitorare nel cloud; la validazione sarebbe priva di significato. Il periodo di osservazione (raccomandato: da 24 a 72 ore) deve concludersi positivamente prima di procedere al Passo 12.

---

## Passo 12 — Dismissione dell'ambiente on-premise e chiusura della migrazione

**Prerequisiti:**

- Periodo di osservazione post cut-over (da 24 a 72 ore minimo) completato con successo nel Passo 11, senza rollback.
- Approvazione formale degli stakeholder per la dismissione (point of no return).
- Backup finale dell'on-premise archiviato in modo immutabile e con conservazione a lungo termine.

**Comandi da eseguire:**

```bash
# Backup finale di sicurezza dell'on-premise prima della dismissione
mysqldump -h ${ONPREM_DB_PRIMARY} -u ${DB_USER} -p --single-transaction \
  --all-databases | gzip > /backup/onprem_final.sql.gz
cloud storage cp /backup/onprem_final.sql.gz gs://${BUCKET}/archive/ \
  --storage-class=ARCHIVE

# Disabilitazione dei servizi applicativi on-premise (senza distruzione immediata)
ssh ${ONPREM_HOST} "sudo systemctl stop app.service nginx.service"
ssh ${ONPREM_HOST} "sudo systemctl disable app.service nginx.service"

# Rimozione dell'utente di replica e revoca degli accessi temporanei
mysql -h ${ONPREM_DB_PRIMARY} -u root -p -e "DROP USER IF EXISTS 'repl'@'%';"

# Aumento del TTL del DNS di produzione a un valore normale (es. 3600)
cloud dns record update app.example.com --type=A --ttl=3600 \
  --value=$(cd infra-cloud && terraform output -raw lb_ip_address) --zone=${DNS_ZONE}

# Aggiornamento della CMDB e chiusura del change ticket
echo "Migrazione completata $(date -u). On-premise dismesso." 
```

**Nota di rollback:** Questo è l'ultimo passo e rappresenta il punto di non ritorno definitivo. Si raccomanda di **non** distruggere fisicamente l'hardware on-premise né cancellare i dati per un periodo di salvaguardia (suggerito: da 2 a 4 settimane) durante il quale i servizi sono solo arrestati e disabilitati, ma ripristinabili con `systemctl start`. Il backup finale archiviato consente, in caso estremo, una ricostruzione. Trascorso il periodo di salvaguardia senza incidenti, l'hardware può essere disattivato in via definitiva.

**Dipendenza dal passo precedente:** La dismissione può avvenire esclusivamente dopo che il Passo 11 ha confermato, per l'intero periodo di osservazione, la piena stabilità e correttezza dell'ambiente cloud. Dismettere l'on-premise prima di tale conferma eliminerebbe l'unica opzione di rollback sicura, trasformando qualsiasi problema cloud non rilevato in un incidente irreversibile.

---

## Conclusione

Questo runbook descrive una migrazione cloud sicura e incrementale strutturata in 12 passi sequenziali, ciascuno dotato di prerequisiti, comandi operativi, nota di rollback e dipendenza esplicita dal passo precedente. La filosofia centrale è la **reversibilità fino all'ultimo momento utile**: l'ambiente on-premise rimane il sistema autorevole fino al cut-over del DNS (Passo 10) e rimane recuperabile fino alla dismissione finale (Passo 12).

**Raccomandazioni finali:**

- **Provare l'intera sequenza in un ambiente di pre-produzione** prima di applicarla alla produzione reale. Un'esecuzione di prova rivela dipendenze nascoste e tempi reali di replica.
- **Definire criteri di "go/no-go" misurabili** per ogni passo (es. lag di replica < 1s, tasso errori < 0,1%, parità righe = 100%) anziché basarsi su valutazioni soggettive.
- **Mantenere un registro di esecuzione (runbook log)** con timestamp di inizio/fine e responsabile per ciascun passo, utile per audit e analisi post mortem.
- **Comunicare proattivamente** con gli utenti finali riguardo a eventuali finestre di manutenzione, anche se la strategia adottata mira a un downtime prossimo allo zero.
- **Conservare i backup in classi di storage immutabili** per soddisfare requisiti di conformità e per garantire la disponibilità di un'opzione di ripristino di ultima istanza.

Seguendo rigorosamente la sequenzialità descritta — dove ogni passo non inizia finché il precedente non è completato e validato — il rischio complessivo della migrazione viene ridotto al minimo e ogni fase rimane controllata, osservabile e, fino al Passo 12, reversibile.
