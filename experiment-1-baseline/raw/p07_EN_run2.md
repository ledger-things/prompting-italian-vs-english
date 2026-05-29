# Analisi: passaggio da licenza fissa per utente a pricing usage-based

## Tabella Pro / Con

| Pro | Con |
|-----|-----|
| **Abbatte la barriera all'adozione**: il cliente non paga più per seat inattivi (es. utenti stagionali o saltuari), riducendo l'attrito iniziale e ampliando il funnel verso PMI e team che prima rinunciavano per costo fisso. | **Volatilità e imprevedibilità del fatturato**: l'ARR diventa più difficile da forecastare, peggiorando i multipli di valutazione (gli investitori premiano la prevedibilità) e complicando la pianificazione di cassa e l'allocazione delle risorse. |
| **Allinea ricavi al valore percepito (espansione naturale)**: i ricavi crescono organicamente con l'uso del cliente, generando net revenue retention >100% senza azioni commerciali, e premia i clienti che crescono insieme al prodotto. | **Disincentivo all'uso = cannibalizzazione del valore**: i clienti potrebbero limitare deliberatamente l'utilizzo per contenere i costi (rate-limiting interno), riducendo engagement, stickiness e probabilità di rinnovo proprio sugli account più sensibili. |
| **Land-and-expand più rapido**: consente entry point a basso costo che bypassano i cicli di approvvigamento enterprise, facendo entrare il prodotto "sotto il radar" del procurement e creando dipendenza prima della negoziazione del contratto grande. | **Costo del cliente accoppiato al costo del servizio**: se i costi infrastrutturali (compute, API, storage) scalano con l'uso, un pricing mal calibrato può comprimere o azzerare il margine sui clienti ad alto consumo, invertendo l'economia unitaria. |
| **Difendibilità competitiva del pricing**: il consumo reale è difficile da replicare per un concorrente in fase di confronto offerte, e rende le comparazioni "per seat" della concorrenza meno rilevanti, spostando la conversazione sul valore. | **Frizione operativa e fiducia**: richiede metering accurato, fatturazione complessa e trasparenza; errori di misurazione o "bill shock" a fine mese erodono la fiducia e generano dispute, churn e carico sul customer success. |
| **Migliore segnale di Product-Market Fit**: i dati di consumo granulari rivelano quali feature generano valore reale, guidando roadmap e packaging con un'evidenza che il modello a seat nasconde. | **Cicli di vendita e budget enterprise**: molte aziende preferiscono costi fissi e prevedibili a fini di budget; un modello variabile può essere escluso dal procurement o richiedere comunque commit minimi che annullano i vantaggi. |

## Pesi per impatto reale sul business (1 = basso, 5 = alto)

**Pro**
- Abbatte la barriera all'adozione — **4**
- Allinea ricavi al valore (espansione naturale) — **5**
- Land-and-expand più rapido — **4**
- Difendibilità competitiva del pricing — **2**
- Migliore segnale di PMF — **3**

**Con**
- Volatilità e imprevedibilità del fatturato — **5**
- Disincentivo all'uso / cannibalizzazione — **4**
- Costo accoppiato al costo del servizio (margini) — **5**
- Frizione operativa e fiducia (bill shock) — **3**
- Cicli di vendita e budget enterprise — **3**

## Raccomandazione

Dipende dall'economia unitaria. Procedere solo con un modello ibrido: base fissa minima (prevedibilità e margine garantiti) più consumo a scaglioni, con tetti anti-bill-shock. Adottare puro usage-based solo se i costi marginali sono bassi e l'espansione è dimostrata.
