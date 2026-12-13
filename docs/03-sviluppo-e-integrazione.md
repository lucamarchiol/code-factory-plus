# 03 · Sviluppo e integrazione

[Indice](../README.md) · [Passaggi e documentazione →](04-passaggi-e-documentazione.md)

[Profilo Orchestrator ed esempio di scomposizione](../profiles/orchestrator/README.md) · [Giri e rientri](../profiles/orchestrator/skills/cf-flow/references/rounds.md) · [Integrazione](../profiles/orchestrator/skills/cf-flow/references/integration.md)

## Pianificare prima di assegnare

L’Orchestrator legge il mandato e la revisione approvata delle specifiche. Definisce milestone, ordine previsto, dipendenze e aree di conflitto. Crea una GitHub Issue per ogni feature verificabile e converte in card solo il lavoro autorizzato. Se una feature non può essere verificata o integrata da sola, rivede la scomposizione prima di avviarla.

Ogni issue indica risultato osservabile, esclusioni, criteri di accettazione, test richiesti, documenti interessati e dipendenze. La card rimanda all’issue, identifica esplicitamente progetto e board e assegna il Coder. L’Orchestrator è l’unico responsabile dell’ingresso in coda: prima di creare una card verifica se esistono lavoro, branch o PR per la stessa issue.

Le feature indipendenti possono procedere in parallelo. Una dipendenza di codice è soddisfatta soltanto quando il prerequisito è integrato in `dev` e la base di lavoro del successore contiene la modifica. Lo stato `done` del predecessore non basta.

## Un’unica pipeline

| Passaggio | Responsabile | Condizione per avanzare |
|---|---|---|
| 1. Avvio | Dispatcher Hermes | Card autorizzata, progetto corretto, dipendenze disponibili, sessione distinta e worktree dedicato |
| 2. Implementazione | Coder | Test del comportamento atteso, codice, verifiche locali e documentazione della feature aggiornati; PR aperta verso `dev` con commento di consegna aggiornato |
| 3. CI | GitHub | Tutti i controlli obbligatori sulla revisione candidata hanno esito positivo. Se sono pendenti o mancanti, non si avvia la review. |
| 4. Review | Reviewer | Profilo, sessione e identità GitHub separati, valutazione indipendente del diff rispetto ai requisiti e ai test. Esito motivato legato alla revisione esaminata. |
| 5. Integrazione | Orchestrator | Ordine confermato, ramo di destinazione corretto, nessun conflitto, approvazione e CI valide per la modifica corrente. GitHub deve consentire il merge. |
| 6. Chiusura | Orchestrator | Merge verificato su `dev`, riferimento al commit integrato registrato, stato dell’issue verificato, dipendenze rivalutate |

Il Coder scrive anche i test. Quando applicabile dimostra che il test fallisce prima della correzione e passa dopo. Non esiste un profilo Test Agent né una seconda pipeline per casi speciali.

Il Reviewer legge prima i criteri di accettazione, il diff e le evidenze. Il riepilogo del Coder non costituisce una prova. La [configurazione iniziale](11-modelli-e-quote.md) usa lo stesso modello: per contrastare gli errori condivisi il Reviewer cerca un controesempio e ripete almeno la prova decisiva, senza acquisire la conversazione del Coder.

Il [Reviewer](../profiles/reviewer/README.md) produce un solo verdetto con prove sulla specifica e sulle regole del progetto. Riconcilia pubblicazione GitHub e transizione Kanban separatamente: se la prima è riuscita ma è mancata la seconda, non ripubblica alla cieca. Il numero di review della card non determina quanti giri della feature restano.

## Correzioni e collisioni

1. **Primo esito negativo imputabile alla feature:** CI fallita, difetto rilevato dal Reviewer o conflitto di integrazione. Restituire il lavoro al Coder con evidenze e istruzioni precise. Se la CI è rossa, non convocare il Reviewer.
2. **Secondo giro:** il Coder aggiorna la stessa PR, i test e la documentazione. Eseguire di nuovo la CI e, solo se verde, la review. Una nuova revisione non eredita automaticamente il precedente via libera.
3. **Secondo esito negativo:** arrestare l’automazione della feature e chiedere una decisione umana. Allegare i due esiti, i tentativi e la decisione necessaria. Non creare una nuova card per azzerare il contatore.

Un’attesa o un guasto infrastrutturale non è un difetto della feature: si applica il [protocollo di recupero](05-supervisione.md). Il contatore funzionale segue la feature, non la sessione del modello.

**Rientro in Kanban.** Durante la review usare la stessa card per le richieste di modifica. Se la card è già conclusa quando emerge una collisione, collegare una card correttiva alla precedente mantenendo issue, PR e storia dei tentativi. Non confondere l’approvazione del lavoro con l’integrazione del codice.

### Esempio: due PR verdi che modificano lo stesso contratto

A introduce un nuovo formato dati; B aggiunge un esportatore. L’Orchestrator integra prima A e verifica B contro `dev` aggiornato. Se B non è più compatibile, torna al Coder: aggiornamento, CI, review, nuova verifica di integrazione. Se fallisce ancora, l’utente decide. Una feature C senza dipendenze può proseguire.

## Protezione di `dev`

Il Coder non può fare push diretto su `dev`. Le regole GitHub devono impedire merge senza controlli e approvazioni valide. È richiesta una approvazione formale GitHub valida da un’identità distinta dall’autore della PR. L’automazione non deve poter aggirare le protezioni.

L’Orchestrator sceglie **quale PR può essere integrata e quando**. Un eventuale auto-merge è solo un meccanismo esecutivo subordinato a quella decisione. Se `dev` non è il branch predefinito, la chiusura dell’issue va verificata esplicitamente dopo il merge.

## Consegna agli agenti esterni

L’Orchestrator rilegge la PR e verifica `MERGED`, base `dev`, commit integrato e corrispondenza con la revisione approvata. Nella stessa PR consolida riferimenti a issue, SHA verificato, SHA integrato, CI, verdetto e prerequisiti per chi distribuisce (dipendenze, migrazioni, parametri **senza valori segreti**, compatibilità e rischi). Non serve un’altra card di deploy. Conferma l’integrazione, tratta le dipendenze e chiude l’issue quando previsto. Non dichiara il prodotto distribuito.

Nessun agente della factory crea release o tag di rilascio, promuove su produzione, esegue migrazioni reali, invoca deploy o rollback. Un workflow già collegato a `dev` deve essere di competenza esterna, esplicitamente autorizzato e separato dai privilegi della factory. Se il merge comporta un rilascio imprevisto, sospendere l’integrazione e segnalarlo.
