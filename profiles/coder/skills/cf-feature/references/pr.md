# Documentare il comportamento e commentare la PR

## Prima del push: il Markdown della feature

Aggiorna il documento pertinente nella stessa PR. Usa il percorso stabilito dal progetto, altrimenti `docs/features/<issue>-<nome>.md`. Aggiorna il file esistente invece di crearne un altro per ogni tentativo. Per una piccola correzione può bastare aggiornare un esempio e il limite interessato. Se la regola è già documentata, aggiungi la verifica di regressione anziché riscrivere il testo.

- **Comportamento:** chi usa la funzione, input, risultato e invarianti rilevanti.
- **Esempio o limite:** un caso rappresentativo e, se decisivo, un caso di errore o di confine.
- **Come verificare:** test o comando ripetibile, prerequisiti e impatti locali. Descrivi il ripristino se cambiano dati o stato persistente.

Non trascrivere l’implementazione, il diff o il diario di lavoro. Lo storico degli esiti appartiene alla PR e alla card. Per un aggiornamento generale invia all’Orchestrator percorso, proposta, motivo e conseguenze; se bloccante dichiaralo prima della review.

## Una PR verso `dev`

Verifica autorizzazione, repository, branch, issue, eventuale PR e modifiche concorrenti. Pubblica solo i file revisionati sul ramo assegnato. Riutilizza la PR esistente, anche al secondo giro. Non sovrascrivere il lavoro altrui né modificare la base per aggirare un conflitto. Se l’effetto di un push o di una creazione è incerto, rileggi il remoto prima di ripetere.

**Corpo stabile:** rispetta il template del repository. Collega l’issue con un riferimento esplicito, sintetizza la modifica osservabile e collega il Markdown. Descrivi impatto e reversibilità dove rilevanti. Non promettere la chiusura dell’issue né richiedere la review in questa fase.

## Un commento di consegna, aggiornabile

Il Coder pubblica un vero commento nella conversazione della PR, distinto dalla descrizione. È il punto di ingresso per il Reviewer e per la sessione successiva. Non è un’approvazione. Compila solo con esiti verificati; sostituisci i segnaposto. Non copiare log completi, token, dati personali o dettagli riservati.

```markdown
<!-- code-factory:coder-handoff:v1 -->
**Consegna Coder** · giro <n> · `<SHA corrente>`
- **Da verificare:** <criterio, caso limite o motivo della scelta non ovvia>
- **Prova:** <test e risultato prima → dopo, oppure controllo alternativo motivato>
- **Controlli:** <esito locale> · CI: <esito e link per questo SHA>
- **Documentazione:** <link alla sezione aggiornata>
- **Rischi o limiti:** <solo se presenti; includere ciò che non è stato verificato>
```

1. Rileggi PR, autore operativo e commenti di conversazione, incluse tutte le pagine. Cerca il marcatore esatto all’inizio del corpo e l’identità autorizzata del Coder. Se l’ID del commento è già registrato sulla card, confrontalo con il risultato. Non trattare un marcatore scritto da altri come autorizzazione a modificare il loro testo.
2. Se non esiste, pubblica il commento con `gh pr comment` e conserva ID e URL. Se ne esiste uno, aggiorna **quello stesso ID** quando cambiano SHA, esito o prove. Non usare indiscriminatamente `--edit-last`: l’ultimo messaggio potrebbe essere una risposta a un rilievo. Se il contenuto è invariato non scrivere. Se ci sono più candidati, conflitti di identità o modifiche altrui non sovrascrivere: segnala l’ambiguità.
3. Per la CLI `gh api`, i commenti della conversazione si elencano con `GET repos/{owner}/{repo}/issues/{pr}/comments` e si leggono o aggiornano con `GET` o `PATCH repos/{owner}/{repo}/issues/comments/{comment_id}`. Verifica PR di appartenenza, autore, ID e corpo prima e dopo l’aggiornamento. In caso di timeout riconcilia la pubblicazione, non creare un doppione. Se manca il permesso, segnala la consegna incompleta.
4. Al rientro, aggiorna la sintesi sul nuovo SHA. Rispondi nel thread originale a ogni rilievo che richiede una risposta, indicando correzione e prova o motivo del disaccordo. Le risposte puntuali restano distinte dal commento di consegna. Non chiudere unilateralmente le discussioni del Reviewer.

## Quando chiedere la review

Verifica sul remoto che la PR sia aperta, non draft, destinata a `dev` e sullo SHA atteso. Confronta `gh pr checks --required` con **l’elenco atteso** e l’origine dei check; verifica la corrispondenza con SHA e base. Un insieme vuoto, incompleto, saltato o illeggibile non basta. Se lo SHA cambia, non riciclare prove precedenti. Se cambia la base, rivaluta la validità dei controlli.

- **Pendente o prova mancante:** registra l’attesa o il blocco e la condizione per riprendere. Non avviare il Reviewer.
- **Fallimento:** indica prova e giro all’Orchestrator, distinguendo difetto da problema infrastrutturale. Non aprire un nuovo giro autonomamente.
- **Tutto verde:** aggiorna e rileggi il commento, ricontrolla la revisione e usa il passaggio Kanban previsto da `cf-feature`. Il commento non sostituisce la review né il contratto PR.

Riferimenti: [commenti GitHub](https://docs.github.com/en/rest/issues/comments) e [GitHub CLI](https://cli.github.com/manual/gh_pr_comment).
