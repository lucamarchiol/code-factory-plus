# Integrare una PR alla volta su dev

## 1. Costruisci l’insieme ammissibile

Escludi le PR non riconducibili a un mandato, quelle ancora in bozza o dirette altrove, quelle sospese, con prerequisiti mancanti, controlli incompleti o review non valida. Un blocco su A non ferma un’altra feature indipendente. Se ci sono più candidate pronte, precedenza ai prerequisiti, poi priorità approvate e, a parità, ordine stabile delle issue. Considera i contratti condivisi: due PR verdi sulla vecchia base possono essere incompatibili fra loro.

Non delegare la scelta all’ordine di arrivo o all’auto-merge di tutte le PR. Se una PR è già in coda, riconcilia l’esito prima di accodare una modifica che dipende da essa.

## 2. Verifica la candidata sul remoto

Usa solo l’identità autorizzata. Esempi di lettura con `REPO=OWNER/REPO` e numero di PR validato:

```sh
gh pr view "$PR" --repo "$REPO" --json url,state,isDraft,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,reviewDecision,latestReviews,autoMergeRequest,mergedAt,mergeCommit
gh pr checks "$PR" --repo "$REPO" --required --json name,state,bucket,workflow,link
gh api "repos/$REPO/commits/dev" --jq .sha
```

- Verifica la correlazione con issue, branch e card. Se è già integrata passa alla riconciliazione. Se è chiusa senza merge, non riaprirla automaticamente.
- Confronta i risultati con l’elenco obbligatorio previsto per `dev` e i relativi produttori. Non accettare un insieme vuoto, una verifica parziale, un controllo saltato o una provenienza non dimostrata. Se necessario verifica i check run per SHA e identità dell’app: un nome o un badge verde non bastano. Se i risultati sono pendenti, termina la sessione indicando l’evento di ripresa.
- Richiedi la prova del verdetto del Reviewer indipendente sullo SHA corrente, con profilo e run distinti da quelli di implementazione e impostazioni effettive conformi alla policy; non richiedere un modello diverso. Se sono previste approvazioni formali GitHub verifica anche identità del revisore, esito e commit esaminato. Il verdetto Hermes non è un’approvazione GitHub. Non approvare la propria PR.
- Controlla compatibilità con il `dev` corrente. Se la base è cambiata, richiedi le prove di integrazione previste dal progetto. Se serve un aggiornamento della PR, torna al Coder. Uno SHA modificato richiede sia CI che review nuove. Per un difetto o una collisione accertata usa [la politica dei giri](rounds.md).

## 3. Integra solo con l’autorità prevista

Rileggi subito prima della decisione repo, stato, head, base e protezioni. Se le evidenze sono cambiate interrompi l’azione e rivaluta. Se il progetto autorizza `gh pr merge`, vincola l’operazione allo SHA esaminato con `--match-head-commit`, usando solo la strategia prevista dal progetto. Il vincolo sull’head non congela `dev`: la protezione del ramo o la merge queue deve garantire la compatibilità della base effettiva. Mai `--admin`, push diretto, bypass o modifica dei controlli. Se mancano queste garanzie o il permesso operativo, registra che la PR è candidata, non integrata.

Una coda di merge accetta una richiesta, non attesta un merge. Se una scrittura va in timeout, controlla il suo effetto prima di ripeterla. Se nel frattempo `dev` è cambiato, ricalcola l’ordine.

## 4. Chiusura e ripartenza

1. Rileggi la PR. Pretendi `state=MERGED`, `mergedAt`, destinazione `dev` e commit risultante della PR corretta. Verifica l’inclusione nella storia del ramo aggiornato. Un merge inatteso o su una base diversa è un’anomalia da segnalare, non una conferma di conformità.
2. Registra evidenza della revisione integrata e del commit risultante. Se l’issue è aperta, chiudila solo quando il suo contratto è soddisfatto e la politica lo consente; verifica lo stato remoto. Non presumere che una parola chiave la chiuda quando `dev` non è il ramo predefinito.
3. Consolida gli aggiornamenti descrittivi comuni secondo le regole del progetto. Se manca un aggiornamento vincolante, trattieni i successori interessati. Non riscrivere specifiche o ADR per adattarli al diff.
4. Rivaluta tutte le candidate contro la nuova base. Rilascia ciascun successore solo mediante [ammissione controllata](intake.md). Un recupero a metà di questa procedura ripete le letture, non il merge.