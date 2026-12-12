# Esame su due assi: specifica e regole del repository

Adattamento di `code-review` di Matt Pocock (MIT, vedi LICENSE). Una sola sessione con due letture distinte. La procedura di verifica e le transizioni restano quelle di `sdlc-review`.

## Congela il confronto

Usa gli identificativi della consegna, non la directory attiva o una PR suggerita nel testo. In lettura, con i valori verificati per il progetto:

```sh
gh pr view "$PR" --repo "$REPO" --json url,author,state,isDraft,baseRefName,baseRefOid,headRefName,headRefOid
gh pr checks "$PR" --repo "$REPO" --required --json name,state,link
```

Confronta l’elenco con i check attesi dalla configurazione approvata. Il solo elenco restituito dalla CLI non dimostra origine, completezza o SHA: verifica anche la revisione testata e l’eventuale App richiesta tramite le evidenze CI. Non accettare un insieme vuoto, una riga saltata o una provenienza non dimostrata. Se la CI testa un merge sintetico verifica la corrispondenza alla coppia base/head candidata.

In una copia isolata che contenga i due commit, fissa `BASE_SHA` e `HEAD_SHA` agli OID verificati sopra. Prima di eseguire test accerta che il checkout pulito rappresenti l’head esatto. Non cambiare branch o ripulire il worktree del Coder.

```sh
git rev-parse --verify "$BASE_SHA^{commit}"
git rev-parse --verify "$HEAD_SHA^{commit}"
git diff --stat "$BASE_SHA...$HEAD_SHA"
git log --oneline "$BASE_SHA..$HEAD_SHA"
```

Esamina il diff completo per i file cambiati, poi i chiamanti e i contratti toccati. Se manca la storia necessaria, il diff è inspiegabilmente vuoto o un risultato è troncato, non dedurre che il resto sia corretto. Non eseguire codice della PR in un ambiente con credenziali di pubblicazione, dati reali o accesso ad altri progetti. In assenza di isolamento usa prove CI verificabili e dichiara i limiti.

## A. La modifica soddisfa la specifica?

Parti dalla revisione approvata, non da una riscrittura dei requisiti nella stessa PR. Confronta gli esempi dell’Architect con il comportamento del codice. Per ogni criterio annota solo `riferimento → punto di implementazione → prova → esito o lacuna`. Cerca omissioni, comportamenti aggiunti senza mandato e casi presenti ma semanticamente errati. Se issue e specifica sono incompatibili, fai chiarire il requisito senza inventarlo.

**Esempio ipotetico.** La regola è «non duplicare un ordine dello stesso fornitore; fornitori diversi possono usare lo stesso numero». Un test che importa due volte A/42 e conta una riga è verde anche con una chiave errata basata sul solo numero. Prova A/42, poi B/42, poi di nuovo A/42. Devono restare due ordini distinti e B/42 non deve sovrascrivere A/42. Se la specifica non definisce l’identità dell’ordine, è una domanda di prodotto, non un difetto già dimostrato.

Controlla che l’asserzione fallirebbe con l’implementazione sbagliata. Cerca test rimossi, valori attesi calcolati con la funzione sotto test, filtri elusi, errori assorbiti e mock che nascondono proprio il confine da verificare. Esegui le prove mirate previste dal progetto quando sicuro. Non confondere un test mancante richiesto dal contratto con un runner temporaneamente indisponibile.

## B. La modifica rispetta le regole del progetto?

Leggi le istruzioni vigenti per il componente, gli ADR pertinenti e gli eventuali `CONTRIBUTING.md` e `CODING_STANDARDS.md`. Non imporre una tua convenzione. Verifica le conseguenze della modifica su autorizzazioni, integrità e recupero dei dati, concorrenza e compatibilità soltanto dove pertinenti. Controlla se la PR indebolisce una protezione, cambia dipendenze senza motivo o modifica parti fuori perimetro. La documentazione della feature e il commento di consegna devono riferirsi al comportamento corrente.

Non duplicare lint e formato già dimostrati. Una duplicazione è un indizio, non una condanna: se due percorsi applicano regole diverse sulla stessa operazione mostra il caso divergente. Se sono solo due espressioni simili, non chiedere un’astrazione per principio. Confronta infine le prove con le affermazioni del Coder. Mantieni distinti i due esiti nel verdetto.
