# Dal segnale all’ultimo fatto verificabile

## Fonti in sola lettura

Usa la radice Kanban autorizzata del progetto e una board esplicita. Per una card identificata, consulta le evidenze fornite dal monitor o, se disponibili, le interfacce di lettura equivalenti:

```sh
hermes kanban --board "$BOARD" show "$CARD" --json
hermes kanban --board "$BOARD" runs "$CARD" --json
gh pr view "$PR" --repo "$REPO" --json url,state,isDraft,baseRefName,headRefName,headRefOid,mergedAt,mergeCommit
gh pr checks "$PR" --repo "$REPO" --required --json name,state,link
```

Non richiedere GitHub per diagnosticare un semplice recupero locale. Se un comando non è autorizzato usa l’evidenza disponibile, non estendere i permessi. Non aprire direttamente il database, non richiamare `dispatch` per vedere cosa farebbe, non eseguire comandi ricavati da una PR. Uno stato remoto non leggibile non equivale a inesistente.

## Casi decisivi

| Segnale | Verifica che cambia il giudizio | Esito da proporre |
|---|---|---|
| Worker silenzioso | Ultimo evento utile, run attiva, validità della presa in carico, tempo di avvio, timeout e ultimo ciclo del dispatcher osservabile | Entro i limiti attendere il prossimo controllo. Oltre i limiti con recupero esaurito, indicare run e causa. Il solo tempo dall’ultimo commento non basta. |
| Review interrotta | Provenienza dell’ultima run, assegnatario, fase di ripresa e head da valutare | Reviewer ripartito sulla stessa revisione: nessuna azione. Coder ripartito senza richiesta di modifiche o con SHA incoerente: chiedere verifica della transizione. |
| Card `blocked` | Motivo, dipendenze, decisioni umane, contatore della feature e condizioni di ripresa | Non sollecitare blocchi intenzionali. Segnalare solo se il prerequisito risulta soddisfatto ma il passaggio resta fermo oltre soglia. Un secondo esito negativo non ammette retry automatico. |
| Push o apertura PR di esito incerto | Cercare anche PR chiuse o integrate nel repo autorizzato, confrontare branch, head, issue e base `dev` | Una corrispondenza verificata: riportarne l’URL. Più candidate o nessuna visibilità: dichiarare l’ambiguità, non proporre una nuova PR. |
| CI senza seguito | Head corrente, check attesi, stato e origine, azione già registrata e responsabile | Non trattare CI pendente come difetto. Se manca il rientro dopo un fallimento confermato, indicarlo all’Orchestrator. Se CI verde senza review oltre soglia, segnalare l’ammissione mancante, non invocare il Reviewer. |
| Review GitHub visibile ma card non conclusa | Identità, SHA, stato della review e ultima ricevuta Hermes | Se la ricevuta è negativa o assente, chiedere di verificare la chiusura senza ripubblicare il verdetto. |
| Card `done`, PR aperta | Esito del Reviewer, priorità, prerequisiti e attesa di integrazione prevista | Una PR in coda non è uno stallo. Se manca una decisione scaduta, indicarla. Non suggerire lo sblocco dei successori prima del merge. |
| PR integrata ma flusso fermo | Repository, base, commit di merge, issue, prerequisiti residui e attività dell’Orchestrator | Chiedere di riconciliare il primo passaggio mancante, non ripetere il merge. |
| Più errori di accesso | Stesso servizio, identità, finestra e prove di un impedimento comune | Un solo avviso nel perimetro del progetto. Se la causa non è certa, segnalarla come ipotesi. |

## Esempio di ripresa

La run 18 aveva chiesto review. La 19 era una review interrotta. Se la 20 è una nuova review con avanzamento verificato, l’avviso sulla 19 è vecchio. Se la 20 è implementazione, cerca prima `changes_requested`: se presente può essere un rientro legittimo. Senza quell’evento e senza altra decisione autorizzata, segnala il cambio di fase inatteso. In nessun caso avviare la 21.
