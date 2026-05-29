# Analisi: passaggio da licenza fissa per utente a pricing usage-based

| Pro | Contro |
|---|---|
| Riduce la barriera d'ingresso: i team piccoli o gli use case sperimentali possono adottare il prodotto senza un budget annuale approvato, ampliando il funnel di self-service e PLG. | Ricavo non più prevedibile: l'ARR contrattualizzato lascia spazio a revenue variabile, complicando forecasting, riconoscimento contabile (ASC 606/IFRS 15) e covenant con investitori/banche. |
| Allinea prezzo al valore percepito: il cliente paga in proporzione all'uso reale, riducendo il "shelf-ware" e l'attrito al rinnovo perché il costo segue l'adozione effettiva. | Espone i margini alla struttura dei costi: se il pricing è legato a metriche che generano costi infrastrutturali (compute, API, storage), un cliente ad alto utilizzo e basso ARPU può erodere il gross margin. |
| Espande l'account in modo automatico: la crescita d'uso si traduce in upsell senza rinegoziazione, migliorando il Net Revenue Retention senza intervento commerciale. | Penalizza i clienti enterprise che pretendono budget fisso: i procurement vogliono certezza di spesa; un costo che fluttua rende difficili gli acquisti pluriennali e i tetti di budget. |
| Genera dati di utilizzo granulari: ogni unità fatturata è un segnale di engagement utilizzabile per churn prediction, packaging futuro e segmentazione. | Rischio di "bill shock" e churn reattivo: un picco d'uso non previsto genera fatture inaspettate, danneggia la fiducia e spinge il cliente a limitare attivamente l'adozione (effetto opposto al desiderato). |
| Disinnesca la condivisione delle credenziali: con il per-seat i clienti aggirano i costi condividendo login; l'usage-based cattura il valore reale anche da accessi "fantasma". | Richiede un sistema di metering e billing affidabile: misurazione, rating, fatturazione e dispute resolution diventano un progetto ingegneristico critico; errori di misurazione sono un rischio legale e reputazionale. |
| | Allunga e complica il ciclo di vendita iniziale: stimare la spesa futura diventa difficile per il cliente, aumentando l'incertezza in fase di chiusura e l'effort del sales engineering. |

## Pesi (1 = impatto basso, 5 = impatto alto sul business)

**Pro**
1. Riduce la barriera d'ingresso / amplia il funnel — **4**
2. Allinea prezzo al valore, riduce shelf-ware e attrito al rinnovo — **5**
3. Espansione automatica dell'account / NRR — **5**
4. Dati di utilizzo granulari — **3**
5. Disinnesca credential sharing — **2**

**Contro**
1. Ricavo non prevedibile / forecasting e revenue recognition — **5**
2. Esposizione dei margini ai costi variabili — **4**
3. Resistenza del procurement enterprise / budget fisso — **4**
4. Bill shock e churn reattivo — **5**
5. Complessità del sistema di metering e billing — **4**
6. Ciclo di vendita più lungo e incerto — **3**

## Raccomandazione

**Dipende da: economia unitaria e segmento.** Procedi se il valore per cliente scala con l'uso e i costi variabili restano sotto controllo. Adotta un modello ibrido (base fissa + consumo con tetto/budget alert) per neutralizzare bill shock e procurement enterprise.
