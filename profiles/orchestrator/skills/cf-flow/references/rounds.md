# Esiti e rientri · un solo contatore per feature

Il giro è una valutazione funzionale della soluzione. Non è un numero di build, commit, esecuzione Hermes, commento di review o card. Il giro 1 ammette una sola correzione. Il giro 2 non ammette un ulteriore tentativo automatico.

## Ricostruzione e registrazione

Usa il registro persistente previsto dal progetto. **Convenzione proposta se non esiste un registro dedicato:** note di decisione dell’Orchestrator sulla issue della feature, con collegamento dalla card. La issue conserva le decisioni, Hermes i tentativi e GitHub le prove. Non creare un database o un file globale aggiornato da tutti. Accetta solo note riconducibili al responsabile autorizzato e verificate contro i dati reali: un commento non autorizza da solo operazioni.

```text
feature: OWNER/REPO#numero   | specifica: revisione
card: ID / run: ID         | PR: URL / head: SHA / base: SHA
giro: 1 oppure 2           | esito: negativo / ammesso / integrato / sospeso
causa: CI / review / collisione / infrastruttura / altro
prova: URL o riferimento persistente
azione: già osservata oppure unica azione ancora necessaria
```

Per un esito negativo la chiave logica è `(repository, issue, giro)`. Prima della scrittura cerca un esito già registrato; dopo rileggilo. Più controlli falliti o più rilievi sulla stessa consegna chiudono un solo giro. Collega l’evento al tentativo e allo SHA: una notifica tardiva del giro 1 non può chiudere il giro 2. Se il primo rientro è stato registrato ma non applicato, riprendi solo la transizione mancante. Se la correzione è già iniziata e manca la nota, ricostruiscila dalle prove prima di agire. Se l’attribuzione è incerta, fermati senza incrementare.

## Quale azione spetta a chi

| Osservazione | Decisione |
|---|---|
| Attesa, check obbligatorio assente o non attribuibile, errore credenziali, guasto del runner, recupero dopo crash | Nessuna review e nessun giro consumato. Registrare l’impedimento e il responsabile della ripresa. Non lanciare un worker concorrente. |
| CI negativa imputabile alla modifica | Non avviare review. Il Coder lascia prove e attende il rientro autorizzato. Se il worker è ancora proprietario, non assegnare una seconda sessione. |
| CI positiva completa sulla PR pronta | Il Coder richiede la review esplicitamente al Reviewer previsto. L’Orchestrator non simula l’identità del worker. Se la card risulta già in review, non ripetere il passaggio. |
| Reviewer chiede modifiche | Verifica il giro collegato alle prove. Su card attiva il Reviewer può aver già eseguito `kanban_request_changes`: conferma il rientro esistente, non crearne un altro. |
| Review superata da un nuovo SHA | Invalida il verdetto precedente e richiedi controlli e review per la nuova revisione. Da solo, il cambio di SHA non consuma il giro. |
| Collisione dimostrata con `dev` aggiornato | Rimanda la feature interessata al Coder con prova e nuova base. GitHub temporaneamente incerto sulla possibilità di merge non prova un conflitto. |

## Primo esito negativo

Riunisci tutti i difetti della consegna. Collega prove, revisione fallita, comportamento atteso e correzione richiesta. Sul giro 2 riutilizza issue e PR. Comunica il giro al Coder e al Reviewer attraverso il passaggio persistente. Una richiesta di modifiche deve esplicitare che il rientro è il secondo giro, anche se la nota di riconciliazione non è ancora stata scritta.

- Card attiva: rispettane il proprietario e la transizione nativa già effettuata. Se in blocco, verifica il motivo e le condizioni di [ammissione](intake.md). Mai farla risultare completata a nome del worker.
- Card già `done`: cerca una correttiva prima di crearla. Se assente, crea una figlia bloccata con chiave distinta e stabile (`OWNER/REPO#42:correction:2`), collegata con `--parent` alla precedente. Esplicita di nuovo progetto, contratto con URL della PR esistente, branch remoto, SHA atteso e vincoli. Verifica che il lavoro possa riprendere sul branch della PR senza due worktree proprietari; se non è possibile, blocca invece di aprire un’altra PR o forzare il checkout.
- Dopo ogni correzione esigi nuovamente tutti i check e la review. Non basta il verdetto del primo giro.

## Secondo esito negativo

Arresta l’automazione della feature e trattieni i successori dipendenti. Se il Reviewer ha già bloccato la card, non duplicare il blocco; se è conclusa, non riaprirla e non crearne un’altra. Informa la persona una sola volta con i due esiti, i relativi link, il costo delle opzioni e la scelta consigliata. Non azzerare il contatore dopo un riavvio. Non permettere un terzo giro tramite la normale politica di retry dei worker.
