# Pubblicazione, passaggio di stato e ripresa

## Due contatori, due usi

`changes_requested` nella storia della card orienta la lente di `sdlc-review`. **Non determina il giro della feature.** Leggi l’ultima decisione verificata dell’Orchestrator per repository e issue e confrontala con consegna, card precedenti, PR e SHA. Il primo esito negativo per CI, review o collisione ha già consumato il giro 1. Se non puoi distinguere i giri non ordinare un rientro. Il Reviewer fornisce le prove; solo l’Orchestrator consolida il conteggio.

## Prima delle scritture

Rileggi la run e la coppia base/head. Se l’head cambia, la review è superata. Se avanza `dev`, rivaluta il confronto e le prove d’integrazione; non trasformare il solo movimento della base in un conflitto. Se un prerequisito è venuto meno, sospendi la review senza approvare o attribuire un difetto. Non spendere un giro perché un accesso è negato, un runner è fermo o una revisione è cambiata.

Per una review valida, raccogli i rilievi in un corpo unico. Ometti le righe non pertinenti:

```text
Issue / PR · giro · head · base · revisione specifica
Specifica: criterio → verifica → esito
Regole del progetto: vincolo → evidenza → esito
Difetto: file:riga · condizione · atteso / osservato · prova minima
Limiti delle verifiche: …
Verdetto e prossima azione: …
```

Pubblica solo con mandato e identità verificati. Se il progetto richiede review formale serve un’identità autorizzata diversa dall’autore. Per [le review GitHub](https://docs.github.com/en/rest/pulls/reviews) lega la richiesta a `commit_id` esatto ed evento `APPROVE` o `REQUEST_CHANGES`. Se è prevista solo evidenza informativa usa `COMMENT`, mai come sostituto di un’approvazione richiesta. Al secondo giro negativo indica che non è autorizzata una terza implementazione.

Prima di inviare, cerca su tutte le pagine un esito dello stesso autore, PR, revisione, giro e contenuto. Rileggi ID, stato, autore e commit dopo la scrittura. Non riusare review revocate o superate. Se il processo si è interrotto dopo la pubblicazione, verifica ancora validità, CI e run e riprendi solo il passaggio mancante. Se la pubblicazione obbligatoria è impossibile o incerta, segnala il blocco all’Orchestrator, non chiudere per comodità.

## Scegli una sola transizione

Prima di agire ricontrolla la titolarità. Se la run è superata, nessuna scrittura. Se il verdetto è già registrato, non inviarlo due volte.

- **Criteri dimostrati:** `kanban_complete(summary=..., metadata=...)`. Nei metadati inserisci `review_outcome: approved`, `reviewer_checks` con prove concrete, `published_pr` con l’URL completo della PR prevista dal contratto, `head_sha`, `base_sha`, riferimento alla review e giro. Ripeti `published_pr` anche se il Coder l’ha già trasmesso. Se l’accettazione Hermes viene rifiutata, conserva la ricevuta e riferisci il passaggio non concluso. Non tentare una diversa decisione terminale per aggirarla.
- **Difetto correggibile, giro 1:** `kanban_comment(task_id=..., body=...)` con tutti i difetti e la prova richiesta, se non già registrato; poi `kanban_request_changes(reason=...)` con indicazione esplicita «rientro al giro 2», stessa issue e PR. Il commento non è la transizione. Non creare un’altra card.
- **Difetto, giro 2:** `kanban_block(kind="needs_input", reason="escalation: …")` con riferimenti ai due esiti e decisione necessaria. Non richiedere un’altra correzione automatica. L’Orchestrator gestisce la notifica alla persona.
- **Prerequisito esterno o contratto ambiguo:** se sei titolare della review attiva, usa `kanban_block` indicando prova mancante, responsabile e condizione per riprendere. Usa `needs_input` per la decisione umana. Non classificare come difetto ciò che non hai potuto verificare. Se la CI è diventata rossa, inoltra il dato all’Orchestrator per l’attribuzione una sola volta.

Verifica l’evento registrato per la run e il riferimento alla PR. Un blocco nato in review può riprendere in review: lo sblocco non equivale a restituire il lavoro al Coder. Non simulare il risultato di una transizione o la successiva integrazione.
