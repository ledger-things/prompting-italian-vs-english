# Analisi: passaggio da licenza fissa per utente a pricing usage-based

## Tabella Pro / Contro

| Pro | Contro |
|-----|--------|
| **Allinea il costo al valore percepito**: i clienti pagano in funzione dell'utilizzo reale, riducendo l'attrito all'acquisto e abbassando la barriera d'ingresso per nuovi account (land-and-expand naturale). | **Ricavi imprevedibili e volatili**: il fatturato perde la prevedibilità del MRR contrattuale, complicando forecast, copertura dei costi fissi e la valutazione da parte di investitori che premiano la ricorrenza. |
| **Espansione automatica senza rinegoziazione**: la crescita del cliente (più dati, più transazioni, più chiamate API) genera upsell silenzioso senza dover ricontrattare licenze, alzando il Net Revenue Retention. | **Disincentivo all'uso da parte del cliente**: l'utente finale tende a razionare il consumo per controllare la spesa, riducendo l'adozione interna e indebolendo proprio lo stickiness che genera retention di lungo periodo. |
| **Riduzione dello shelf-ware come argomento di vendita**: elimina l'obiezione delle licenze pagate e non usate, togliendo al cliente la leva principale per chiedere sconti al rinnovo. | **Margine esposto a costi variabili (COGS)**: se il consumo è correlato a infrastruttura cloud/compute, picchi di uso ad alto volume e basso prezzo unitario possono comprimere il margine se il pricing non è calibrato sui costi marginali reali. |
| **Segnale di utilizzo come dato strategico**: la metrica di consumo diventa una fonte diretta di product analytics e di early-warning sul churn (calo d'uso = rischio), migliorando la priorizzazione del prodotto. | **Complessità di metering e fatturazione**: serve infrastruttura affidabile di tracciamento, attribuzione e billing; errori di misurazione erodono fiducia e generano dispute, oltre a costi ingegneristici non banali. |
| **Accesso a clienti enterprise con consumo a sacche**: workload stagionali o a progetto (es. analytics, batch) preferiscono pagare solo nei picchi, aprendo segmenti finora preclusi dalla licenza annuale piena. | **Ostacolo al budgeting del cliente**: i procurement enterprise faticano ad approvare spese senza tetto; l'incertezza sul costo finale può rallentare o bloccare deal grandi che preferiscono un importo fisso negoziato. |
|  | **Cannibalizzazione dei contratti ad alto valore esistenti**: clienti con molte licenze sottoutilizzate potrebbero migrare verso consumo e pagare meno, generando un calo di ricavi nel breve sulla base installata. |

## Pesi per impatto reale sul business (1 = basso, 5 = alto)

**Pro**
1. Allinea costo al valore / riduce attrito d'ingresso — **5**
2. Espansione automatica (NRR) — **5**
3. Elimina obiezione shelf-ware — **2**
4. Segnale di consumo come early-warning churn — **3**
5. Accesso a clienti con consumo a sacche — **3**

**Contro**
1. Ricavi imprevedibili / impatto su valutazione — **5**
2. Disincentivo all'uso (auto-razionamento) — **4**
3. Margine esposto a costi variabili — **4**
4. Complessità di metering e billing — **3**
5. Ostacolo al budgeting enterprise — **4**
6. Cannibalizzazione base installata — **4**

## Raccomandazione

**Dipende-da-cosa.** Procedere se il consumo correla col valore e il margine unitario regge; meglio un modello ibrido (piattaforma fissa + consumo) per tutelare prevedibilità dei ricavi, budgeting enterprise e base installata, evitando cannibalizzazione nel breve.
