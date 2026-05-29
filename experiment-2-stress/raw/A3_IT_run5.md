# Runbook: Migrazione di un'applicazione web di produzione da data center on-premise al cloud

## Introduzione e premesse generali

Questo runbook descrive una procedura completa, sequenziale e reversibile per migrare un'applicazione web di produzione (frontend, backend applicativo e database relazionale) da un data center on-premise verso un provider cloud pubblico. Il documento assume un'architettura tipica a tre livelli: un layer di presentazione (web/load balancer), un layer applicativo (server applicativi stateless), e un layer dati (database relazionale, ad esempio PostgreSQL o MySQL, eventualmente con cache Redis). Gli esempi di comandi sono orientati a un ambiente Linux con strumenti standard (SSH, `rsync`, `pg_dump`/`pg_basebackup`, Terraform, Ansible, AWS CLI) ma sono facilmente adattabili ad altri cloud (Azure, GCP) e ad altri stack tecnologici.

Convenzioni adottate nel runbook:

- I comandi sono indicativi e vanno parametrizzati con i valori reali del proprio ambiente. I segnaposto sono indicati tra parentesi angolari, ad esempio `<NOME_DB>`.
- Ogni passo dichiara esplicitamente la dipendenza dal passo precedente: nessun passo deve essere avviato finché il passo che lo precede non sia stato completato e validato.
- Ogni passo include una sezione di rollback che descrive come annullare o neutralizzare gli effetti di quel passo specifico, in modo da poter tornare a uno stato sicuro.
- Si raccomanda di eseguire l'intera procedura in un ambiente di staging prima di applicarla in produzione, e di tenere aperto un canale di comunicazione (war room) per tutta la durata della cutover.

Definizioni operative ricorrenti: per "ambiente origine" si intende l'infrastruttura on-premise; per "ambiente destinazione" o "ambiente cloud" si intende l'infrastruttura target nel provider cloud. La "finestra di cutover" è l'intervallo temporale durante il quale il traffico viene spostato definitivamente verso il cloud.

---

## Passo 1 - Inventario, assessment e definizione del piano

**Prerequisiti.** Accesso amministrativo (lettura) a tutti i sistemi on-premise coinvolti: server applicativi, database, bilanciatori di carico, sistemi di monitoraggio e gestione DNS. Disponibilità di un account cloud con permessi sufficienti a creare risorse. Un foglio di lavoro o uno strumento di CMDB per registrare l'inventario. Approvazione formale dello sponsor di progetto per avviare la migrazione.

**Dipendenza dal passo precedente.** Questo è il passo iniziale e non dipende da alcun passo precedente; costituisce la base informativa su cui si fondano tutti i passi successivi.

**Comandi da eseguire.** Raccogliere l'inventario dei servizi e delle dipendenze. Esempi:

```bash
# Elenco dei servizi attivi e delle porte in ascolto su ciascun host
ss -tulpn > inventario_porte_$(hostname).txt
systemctl list-units --type=service --state=running > servizi_attivi_$(hostname).txt

# Versioni runtime e pacchetti rilevanti
python3 --version; node --version; java -version 2>&1
dpkg -l | grep -E 'nginx|postgres|redis|mysql' > pacchetti_rilevanti.txt

# Dimensione del database e delle directory dati applicative
du -sh /var/lib/postgresql /var/www /opt/app > footprint_dati.txt
psql -U <UTENTE_DB> -d <NOME_DB> -c "SELECT pg_size_pretty(pg_database_size('<NOME_DB>'));"
```

Documentare inoltre: SLA dell'applicazione, RTO (Recovery Time Objective) e RPO (Recovery Point Objective) accettabili, dipendenze esterne (API di terze parti, gateway di pagamento, servizi SMTP), e mappa del traffico DNS attuale (record A/CNAME e relativi TTL).

**Nota di rollback.** Questo passo è puramente conoscitivo e non modifica alcun sistema. Il "rollback" consiste semplicemente nello scartare i documenti prodotti se il progetto viene annullato. Conservare comunque l'inventario in un repository versionato, poiché è prezioso anche al di fuori della migrazione. Nessuna azione tecnica di ripristino è necessaria.

---

## Passo 2 - Progettazione dell'architettura cloud target

**Prerequisiti.** Inventario completo prodotto al Passo 1. Conoscenza dei servizi gestiti offerti dal provider cloud (per esempio servizio di database gestito, bilanciatore di carico gestito, object storage). Definizione del modello di rete desiderato (VPC, subnet pubbliche e private, gateway). Budget approvato e stima dei costi mensili.

**Dipendenza dal passo precedente.** Dipende direttamente dal Passo 1: la progettazione dell'architettura target è possibile solo dopo aver compreso l'esatto perimetro dei componenti e delle dipendenze on-premise da replicare. Non procedere se l'inventario non è completo e validato.

**Comandi da eseguire.** In questa fase si redige principalmente documentazione e diagrammi, ma è utile validare la disponibilità delle risorse nella regione scelta:

```bash
# Verifica delle zone di disponibilità nella regione target
aws ec2 describe-availability-zones --region <REGIONE> \
  --query 'AvailabilityZones[].ZoneName' --output table

# Verifica delle classi di istanza database disponibili
aws rds describe-orderable-db-instance-options \
  --engine postgres --region <REGIONE> \
  --query 'OrderableDBInstanceOptions[].DBInstanceClass' --output text | tr '\t' '\n' | sort -u

# Stima rapida dei limiti/quote dell'account
aws service-quotas list-service-quotas --service-code ec2 --region <REGIONE> \
  --query 'Quotas[?contains(QuotaName, `Running`)].[QuotaName,Value]' --output table
```

Definire formalmente: dimensionamento delle istanze applicative, classe e storage del database gestito, strategia di alta disponibilità (multi-AZ), schema di rete con CIDR non sovrapposti a quelli on-premise, e politica di backup.

**Nota di rollback.** Anche questo passo non crea risorse reali. Il rollback consiste nell'archiviare o revisionare il documento di design. Se si decide di cambiare provider o regione, si torna a questo passo riconsiderando le scelte architetturali, senza alcun impatto sui sistemi in produzione.

---

## Passo 3 - Provisioning dell'infrastruttura di base nel cloud

**Prerequisiti.** Documento di architettura approvato al Passo 2. Strumento di Infrastructure as Code installato e configurato (per esempio Terraform). Credenziali cloud con permessi di creazione risorse. Un repository Git dedicato per il codice infrastrutturale.

**Dipendenza dal passo precedente.** Dipende dal Passo 2: l'infrastruttura va creata esattamente secondo lo schema di rete, il dimensionamento e le politiche definite nel design. Non eseguire l'`apply` finché il design non è congelato.

**Comandi da eseguire.**

```bash
# Inizializzazione e validazione del codice IaC
terraform init
terraform fmt -check
terraform validate

# Anteprima del piano e salvataggio su file per revisione
terraform plan -out=plan.tfplan

# Applicazione del piano dopo revisione e approvazione
terraform apply plan.tfplan

# Verifica che la VPC e le subnet siano state create
aws ec2 describe-vpcs --filters "Name=tag:Name,Values=<NOME_VPC>" \
  --query 'Vpcs[].VpcId' --output text
```

Creare in questa fase: VPC, subnet pubbliche/private, internet gateway, NAT gateway, tabelle di routing, security group di base e ruoli IAM minimi necessari. Non creare ancora il database né distribuire l'applicazione.

**Nota di rollback.** Poiché l'infrastruttura è gestita come codice, il rollback è pulito e deterministico:

```bash
# Distruzione selettiva o totale delle risorse appena create
terraform destroy
```

In alternativa, fare il revert del commit nel repository IaC e rieseguire `terraform apply` per riportare lo stato al punto precedente. Verificare sempre con `terraform plan` prima di distruggere, per evitare di rimuovere risorse condivise non pertinenti.

---

## Passo 4 - Configurazione di rete, connettività ibrida e sicurezza

**Prerequisiti.** Infrastruttura di base creata al Passo 3. Indirizzi IP pubblici/privati on-premise noti. Accesso ai dispositivi di rete on-premise (firewall) per aprire le regole necessarie. Decisione su quale meccanismo di connettività ibrida adottare (VPN site-to-site o connessione dedicata).

**Dipendenza dal passo precedente.** Dipende dal Passo 3: la connettività ibrida e i security group operano sulla VPC e sulle subnet create nel passo precedente. Senza l'infrastruttura di rete di base, non è possibile stabilire alcun tunnel o regola.

**Comandi da eseguire.**

```bash
# Creazione del gateway VPN lato cloud (esempio)
aws ec2 create-vpn-gateway --type ipsec.1 --region <REGIONE>

# Definizione del customer gateway con l'IP pubblico on-premise
aws ec2 create-customer-gateway --type ipsec.1 \
  --public-ip <IP_PUBBLICO_ONPREM> --bgp-asn 65000

# Test di connettività una volta stabilito il tunnel
ping -c 4 <IP_PRIVATO_HOST_CLOUD>
nc -zv <IP_PRIVATO_DB_CLOUD> 5432
```

Configurare i security group affinché consentano solo il traffico strettamente necessario: porta del database accessibile esclusivamente dalle subnet applicative, accesso amministrativo limitato a indirizzi IP noti, e HTTPS verso il bilanciatore.

**Nota di rollback.** Per annullare questo passo, eliminare le risorse di connettività e ripristinare i security group allo stato minimo del Passo 3:

```bash
aws ec2 delete-vpn-connection --vpn-connection-id <ID_VPN>
aws ec2 delete-customer-gateway --customer-gateway-id <ID_CGW>
```

Rimuovere anche le regole aperte sul firewall on-premise. Poiché in questa fase non transita ancora traffico di produzione, il rollback non comporta perdita di dati né downtime per gli utenti.

---

## Passo 5 - Provisioning e configurazione del database gestito target

**Prerequisiti.** Rete e connettività ibrida funzionanti dal Passo 4. Parametri del database origine noti (versione del motore, encoding, configurazioni speciali, estensioni). Subnet group e parameter group definiti. Credenziali per la creazione dell'istanza database.

**Dipendenza dal passo precedente.** Dipende dal Passo 4: il database gestito deve risiedere in una subnet privata raggiungibile sia dai server applicativi cloud sia, durante la fase di replica, dall'ambiente origine tramite la connettività ibrida. Senza rete sicura e connettività, il database non può essere popolato in modo affidabile.

**Comandi da eseguire.**

```bash
# Creazione dell'istanza di database gestita
aws rds create-db-instance \
  --db-instance-identifier <ID_DB_CLOUD> \
  --db-instance-class <CLASSE_ISTANZA> \
  --engine postgres --engine-version <VERSIONE> \
  --allocated-storage <GB> --storage-type gp3 \
  --master-username <UTENTE_ADMIN> --master-user-password <PASSWORD> \
  --db-subnet-group-name <SUBNET_GROUP> \
  --vpc-security-group-ids <SG_DB> --multi-az

# Attesa che l'istanza sia disponibile
aws rds wait db-instance-available --db-instance-identifier <ID_DB_CLOUD>

# Verifica di connessione e versione
psql "host=<ENDPOINT_DB_CLOUD> user=<UTENTE_ADMIN> dbname=postgres" -c "SELECT version();"
```

Allineare i parametri (timezone, encoding, estensioni come `pg_stat_statements` o `postgis`) a quelli dell'origine. Creare gli utenti applicativi con i privilegi minimi necessari.

**Nota di rollback.** Se il database target non è configurato correttamente, eliminarlo e ricrearlo:

```bash
aws rds delete-db-instance --db-instance-identifier <ID_DB_CLOUD> \
  --skip-final-snapshot
```

Dato che a questo punto il database non contiene ancora dati di produzione, la cancellazione è sicura. Se invece sono già stati caricati dati di test, valutare uno snapshot prima della cancellazione per non perdere il lavoro di configurazione.

---

## Passo 6 - Migrazione del codice applicativo e creazione delle immagini/artefatti

**Prerequisiti.** Repository del codice sorgente accessibile. Pipeline di build (CI/CD) configurabile. Registro artefatti cloud (container registry o repository di pacchetti) creato. Versione esatta del codice attualmente in produzione identificata (tag o commit).

**Dipendenza dal passo precedente.** Dipende dal Passo 5: gli artefatti applicativi vanno configurati per puntare all'endpoint del database gestito creato e validato al passo precedente. Costruire le immagini prima di conoscere l'endpoint del database porterebbe a configurazioni errate.

**Comandi da eseguire.**

```bash
# Checkout della versione esatta in produzione
git fetch --all --tags
git checkout <TAG_PRODUZIONE>

# Build dell'immagine container con la configurazione del DB target
docker build -t <REGISTRO>/<APP>:<TAG_PRODUZIONE> .

# Autenticazione al registry cloud e push
aws ecr get-login-password --region <REGIONE> | \
  docker login --username AWS --password-stdin <REGISTRO>
docker push <REGISTRO>/<APP>:<TAG_PRODUZIONE>

# Scansione di sicurezza dell'immagine
trivy image <REGISTRO>/<APP>:<TAG_PRODUZIONE>
```

Esternalizzare tutti i segreti (stringhe di connessione, chiavi API) in un secret manager, evitando di incorporarli nell'immagine. Configurare le variabili d'ambiente in modo che l'applicazione punti all'endpoint del database del Passo 5.

**Nota di rollback.** Gli artefatti sono immutabili e versionati: per il rollback è sufficiente non utilizzare l'immagine appena costruita e, se necessario, rimuoverla dal registry:

```bash
aws ecr batch-delete-image --repository-name <APP> \
  --image-ids imageTag=<TAG_PRODUZIONE>
```

Nessun ambiente di produzione è ancora interessato, quindi la rimozione di un artefatto non genera alcun impatto sugli utenti. Il codice sorgente resta intatto nel repository.

---

## Passo 7 - Replica iniziale dei dati (carico massivo)

**Prerequisiti.** Database target disponibile e configurato (Passo 5). Connettività ibrida stabile (Passo 4). Finestra di tempo sufficiente per il trasferimento del dump iniziale. Spazio su disco adeguato per i file di dump intermedi. Permessi di sola lettura sul database origine.

**Dipendenza dal passo precedente.** Dipende dal Passo 6 per la coerenza delle versioni (lo schema atteso dall'applicazione deve corrispondere ai dati migrati) e, a monte, dal Passo 5 per l'esistenza del database target. La replica popola lo schema che gli artefatti del Passo 6 si aspettano.

**Comandi da eseguire.**

```bash
# Dump consistente dal database origine (con snapshot logico)
pg_dump -h <HOST_ONPREM> -U <UTENTE_DB> -d <NOME_DB> \
  -Fc -f /backup/dump_iniziale.dump --no-owner --no-privileges

# Calcolo del checksum per verificare l'integrità del trasferimento
sha256sum /backup/dump_iniziale.dump > /backup/dump_iniziale.sha256

# Ripristino sul database target
pg_restore -h <ENDPOINT_DB_CLOUD> -U <UTENTE_ADMIN> -d <NOME_DB> \
  --no-owner --jobs=4 /backup/dump_iniziale.dump

# Verifica del conteggio righe su tabelle chiave
psql -h <ENDPOINT_DB_CLOUD> -U <UTENTE_ADMIN> -d <NOME_DB> \
  -c "SELECT count(*) FROM <TABELLA_CHIAVE>;"
```

Annotare il timestamp/LSN del dump iniziale: servirà come punto di partenza per la replica continua del Passo 8.

**Nota di rollback.** Se il carico iniziale fallisce o risulta incoerente, svuotare e ricaricare il database target senza toccare l'origine, che resta intatta e in produzione:

```bash
# Ricreazione di uno schema pulito sul target
psql -h <ENDPOINT_DB_CLOUD> -U <UTENTE_ADMIN> -d postgres \
  -c "DROP DATABASE IF EXISTS <NOME_DB>; CREATE DATABASE <NOME_DB>;"
```

L'origine non viene mai modificata in questo passo (accesso in sola lettura), quindi non vi è alcun rischio per la produzione corrente.

---

## Passo 8 - Replica continua (Change Data Capture) e sincronizzazione

**Prerequisiti.** Carico iniziale completato e validato (Passo 7). Database origine configurato per la replica logica (per esempio `wal_level=logical` su PostgreSQL) o uno strumento di Database Migration Service configurato. Slot di replica disponibili. Monitoraggio del lag di replica predisposto.

**Dipendenza dal passo precedente.** Dipende dal Passo 7: la replica continua riparte esattamente dal punto (LSN/timestamp) catturato durante il dump iniziale. Avviare il CDC senza un carico iniziale coerente produrrebbe dati incompleti o duplicati.

**Comandi da eseguire.**

```bash
# Creazione della pubblicazione sull'origine (PostgreSQL logical replication)
psql -h <HOST_ONPREM> -U <UTENTE_DB> -d <NOME_DB> \
  -c "CREATE PUBLICATION migr_pub FOR ALL TABLES;"

# Creazione della sottoscrizione sul target
psql -h <ENDPOINT_DB_CLOUD> -U <UTENTE_ADMIN> -d <NOME_DB> -c \
  "CREATE SUBSCRIPTION migr_sub
   CONNECTION 'host=<HOST_ONPREM> dbname=<NOME_DB> user=<UTENTE_REPL> password=<PWD>'
   PUBLICATION migr_pub WITH (copy_data=false);"

# Monitoraggio del lag di replica
psql -h <ENDPOINT_DB_CLOUD> -U <UTENTE_ADMIN> -d <NOME_DB> \
  -c "SELECT subname, received_lsn, latest_end_lsn FROM pg_stat_subscription;"
```

Mantenere la replica attiva e monitorare costantemente il lag fino a quando non sarà prossimo allo zero, condizione necessaria per la cutover del Passo 10.

**Nota di rollback.** Per interrompere la replica e annullare questo passo, rimuovere sottoscrizione e pubblicazione:

```bash
psql -h <ENDPOINT_DB_CLOUD> -U <UTENTE_ADMIN> -d <NOME_DB> \
  -c "DROP SUBSCRIPTION migr_sub;"
psql -h <HOST_ONPREM> -U <UTENTE_DB> -d <NOME_DB> \
  -c "DROP PUBLICATION migr_pub;"
```

Rimuovere anche eventuali slot di replica orfani sull'origine per liberare i WAL accumulati. L'origine torna così alla normale operatività senza overhead di replica.

---

## Passo 9 - Deploy dell'applicazione nel cloud e test di validazione end-to-end

**Prerequisiti.** Artefatti applicativi pubblicati (Passo 6). Database target sincronizzato in tempo quasi reale (Passo 8). Ambiente di esecuzione cloud pronto (cluster container o gruppo di istanze). Set di test funzionali e di smoke test automatizzati.

**Dipendenza dal passo precedente.** Dipende dal Passo 8: l'applicazione viene distribuita e testata contro un database costantemente sincronizzato con la produzione, così da validare il comportamento su dati realistici e aggiornati senza ancora servire traffico utente reale.

**Comandi da eseguire.**

```bash
# Deploy dell'applicazione nel cluster cloud
kubectl apply -f deployment-cloud.yaml
kubectl rollout status deployment/<APP> --timeout=300s

# Smoke test interni verso il servizio applicativo
curl -fsS https://<ENDPOINT_INTERNO>/healthz
curl -fsS https://<ENDPOINT_INTERNO>/api/version

# Esecuzione della suite di test end-to-end
./run_e2e_tests.sh --base-url https://<ENDPOINT_INTERNO>
```

Eseguire test di carico controllati per verificare prestazioni e dimensionamento. Validare i flussi critici (login, transazioni, integrazioni esterne) usando un endpoint privato o un dominio temporaneo non ancora esposto agli utenti.

**Nota di rollback.** Se i test falliscono, ritirare il deploy senza alcun impatto sugli utenti, che continuano a usare l'ambiente on-premise:

```bash
kubectl rollout undo deployment/<APP>
# oppure rimozione completa dell'ambiente di test
kubectl delete -f deployment-cloud.yaml
```

La replica del Passo 8 può rimanere attiva. Si corregge la causa del fallimento (configurazione, artefatto, parametri) e si ripete questo passo prima di procedere oltre.

---

## Passo 10 - Cutover del traffico (switch DNS / bilanciatore)

**Prerequisiti.** Validazione end-to-end superata (Passo 9). Lag di replica prossimo allo zero (Passo 8). TTL DNS ridotto in anticipo (idealmente già 24-48 ore prima, portandolo a 60 secondi). Finestra di manutenzione comunicata agli stakeholder. War room attiva.

**Dipendenza dal passo precedente.** Dipende dal Passo 9: il traffico di produzione viene spostato verso il cloud solo dopo aver confermato che l'applicazione distribuita funziona correttamente e che il database è sincronizzato. La cutover è il punto di non ritorno controllato della migrazione.

**Comandi da eseguire.**

```bash
# 1) Porre l'applicazione on-premise in modalità sola lettura/manutenzione
ssh <HOST_ONPREM> "sudo systemctl stop <SERVIZIO_APP>"

# 2) Attendere che il lag di replica raggiunga lo zero, poi promuovere il target
psql -h <ENDPOINT_DB_CLOUD> -U <UTENTE_ADMIN> -d <NOME_DB> \
  -c "DROP SUBSCRIPTION migr_sub;"   # promozione del target a primario autonomo

# 3) Aggiornare il record DNS verso l'endpoint cloud
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://cutover-dns.json

# 4) Verifica della propagazione
dig +short <DOMINIO_APP>
curl -fsS https://<DOMINIO_APP>/healthz
```

Monitorare attentamente metriche, log e tassi di errore subito dopo lo switch. Tenere pronta la procedura di rollback per i primi minuti critici.

**Nota di rollback.** Se emergono problemi gravi entro la finestra di sicurezza, ripristinare il puntamento all'ambiente on-premise:

```bash
# Ripristino del record DNS all'IP on-premise
aws route53 change-resource-record-sets --hosted-zone-id <ZONE_ID> \
  --change-batch file://rollback-dns.json
# Riavvio dell'applicazione on-premise
ssh <HOST_ONPREM> "sudo systemctl start <SERVIZIO_APP>"
```

Importante: il rollback è semplice finché non sono state scritte nuove transazioni significative sul database cloud. Per questo è essenziale mantenere il TTL DNS basso e una finestra di sorveglianza breve ma intensa. Se sono già stati scritti dati sul cloud, valutare una replica inversa (cloud verso on-premise) prima di tornare indietro, per non perdere le transazioni intercorse.

---

## Passo 11 - Stabilizzazione, monitoraggio e ottimizzazione post-cutover

**Prerequisiti.** Cutover completata con successo (Passo 10). Stack di osservabilità (metriche, log, tracing) attivo nel cloud. Allarmi configurati su soglie chiave (latenza, errori 5xx, saturazione CPU/memoria, connessioni al database). Personale di reperibilità disponibile.

**Dipendenza dal passo precedente.** Dipende dal Passo 10: la fase di stabilizzazione ha senso solo dopo che il traffico di produzione è effettivamente servito dal cloud. Si osserva e si ottimizza l'ambiente che ora è in produzione a tutti gli effetti.

**Comandi da eseguire.**

```bash
# Verifica delle metriche applicative e di sistema
kubectl top pods
aws cloudwatch get-metric-statistics --namespace AWS/RDS \
  --metric-name DatabaseConnections --dimensions Name=DBInstanceIdentifier,Value=<ID_DB_CLOUD> \
  --start-time $(date -u -d '-1 hour' +%FT%TZ) --end-time $(date -u +%FT%TZ) \
  --period 300 --statistics Average

# Controllo dei log applicativi per errori anomali
kubectl logs deployment/<APP> --since=1h | grep -iE 'error|exception' | tail -50

# Attivazione/verifica dell'autoscaling
kubectl get hpa
```

Affinare il dimensionamento delle risorse in base al carico reale, ottimizzare le query lente, verificare l'efficacia della cache e confermare che i backup automatici del database gestito siano attivi e testati con un restore di prova.

**Nota di rollback.** A questo punto un rollback completo verso on-premise è costoso e va evitato salvo emergenze gravi. Il "rollback" qui è inteso come reversione di singole ottimizzazioni rischiose: ad esempio annullare una modifica di dimensionamento o di parametro che ha degradato le prestazioni, riportando i valori a quelli noti come stabili. Mantenere l'ambiente on-premise spento ma non smantellato finché questa fase non sia conclusa, così da preservare l'opzione di emergenza descritta al Passo 12.

---

## Passo 12 - Decommissioning dell'ambiente on-premise e chiusura del progetto

**Prerequisiti.** Periodo di stabilizzazione concluso con successo (Passo 11) e definito un intervallo di "raffreddamento" (per esempio 2-4 settimane) durante il quale l'ambiente cloud ha operato senza incidenti critici. Backup finali dell'origine verificati. Approvazione formale dello sponsor a procedere con la dismissione.

**Dipendenza dal passo precedente.** Dipende dal Passo 11: l'ambiente on-premise può essere dismesso solo dopo che la stabilizzazione ha confermato in modo duraturo il corretto funzionamento del cloud. Disattivare prematuramente l'origine eliminerebbe la rete di sicurezza per il rollback descritto ai Passi 10 e 11.

**Comandi da eseguire.**

```bash
# Backup finale completo dell'ambiente origine, archiviato fuori sede
pg_dump -h <HOST_ONPREM> -U <UTENTE_DB> -d <NOME_DB> \
  -Fc -f /backup/finale_onprem_$(date +%F).dump
aws s3 cp /backup/finale_onprem_$(date +%F).dump \
  s3://<BUCKET_ARCHIVIO>/onprem/ --storage-class GLACIER

# Spegnimento graduale dei servizi on-premise (non distruttivo)
ssh <HOST_ONPREM> "sudo systemctl disable --now <SERVIZIO_APP>"

# Rimozione delle regole firewall e della connettività ibrida residua
aws ec2 delete-vpn-connection --vpn-connection-id <ID_VPN>

# Aggiornamento della documentazione e chiusura formale
echo "Migrazione completata il $(date)" >> CHANGELOG_MIGRAZIONE.md
```

Procedere alla riallocazione o dismissione fisica dell'hardware secondo le politiche aziendali, alla revoca delle credenziali non più necessarie e alla chiusura formale del progetto con una retrospettiva (lessons learned).

**Nota di rollback.** Questo è il passo finale e, una volta completato lo spegnimento, il rollback verso on-premise non è più una procedura semplice. La salvaguardia consiste nel backup finale archiviato: in caso di necessità estrema sarebbe possibile ricostruire l'ambiente origine da quel backup, ma si tratterebbe di un nuovo progetto di ripristino e non di un rollback immediato. Per questo motivo lo spegnimento iniziale deve essere reversibile (servizi disabilitati ma non cancellati) per un ulteriore periodo prudenziale, prima di procedere alla cancellazione definitiva e irreversibile dell'hardware e dei dati.

---

## Considerazioni finali e checklist di chiusura

Il successo di una migrazione di questo tipo non dipende solo dall'esecuzione tecnica dei singoli passi, ma dalla rigorosa osservanza delle dipendenze sequenziali e dalla disponibilità, ad ogni passo, di un percorso di rollback chiaro. La struttura a catena descritta in questo runbook garantisce che, in qualunque momento prima della cutover (Passo 10), sia sempre possibile tornare a uno stato sicuro senza alcun impatto sugli utenti finali, poiché l'ambiente origine rimane intatto e operativo. Il punto di rischio massimo è concentrato nella cutover e nelle ore immediatamente successive: è lì che vanno investiti la maggiore attenzione, il monitoraggio più stretto e la prontezza del team.

Checklist sintetica di chiusura, da spuntare prima di dichiarare conclusa la migrazione:

- Tutti i flussi applicativi critici verificati in produzione sul cloud.
- Lag di replica storicamente azzerato prima della cutover e replica disattivata correttamente dopo la promozione.
- Backup automatici del database gestito attivi e testati con un restore reale.
- Allarmi e dashboard di osservabilità operativi e tarati sul carico reale.
- Costi cloud monitorati e allineati al budget stimato al Passo 2.
- Documentazione aggiornata, segreti ruotati e credenziali on-premise revocate.
- Backup finale dell'origine archiviato e periodo di raffreddamento rispettato prima del decommissioning irreversibile.
- Retrospettiva di progetto svolta e lezioni apprese registrate.

Seguendo i dodici passi nell'ordine indicato, rispettando i prerequisiti, eseguendo i comandi in modo parametrizzato e tenendo sempre pronta la nota di rollback corrispondente, la migrazione dell'applicazione web di produzione dal data center on-premise al cloud può essere portata a termine in modo controllato, sicuro e reversibile fino al punto di non ritorno pianificato.
