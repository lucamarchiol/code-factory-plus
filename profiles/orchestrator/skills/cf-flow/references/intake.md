# Ingresso controllato · specifica → issue → card

## 1. Identità e pubblicazione

Il piano assegna una chiave stabile alla feature prima di scrivere su GitHub, ad esempio `export-filtered-csv`. Non derivarla dal solo titolo, da un numero progressivo di sessione o dallo SHA della specifica. La revisione approvata rimane un dato distinto. Dopo la pubblicazione usa `OWNER/REPO#numero` come identità operativa. Mantieni la stessa chiave in caso di aggiornamento della specifica che non cambia l’identità del lavoro.

- Opera come unico emittente per board. Se può esserci uno scrittore concorrente, non pubblicare: la chiave Hermes aiuta nei tentativi seriali ma non realizza un vincolo di unicità globale.
- Prima di creare, cerca la chiave esatta nei corpi delle issue aperte e chiuse. Incrocia piano precedente, issue collegate, branch, PR aperte e già integrate e card archiviate. Non basarti solo sulla ricerca per titolo o su una pagina parziale dei risultati. Controlla la paginazione. Due corrispondenze incompatibili richiedono riconciliazione, non una terza scrittura.
- Crea una sola issue con il modello di `to-tickets` e gli URL reali dei prerequisiti. Verifica numero, repository, corpo e stato rileggendo l’oggetto. Se la risposta alla creazione è incerta, cerca gli effetti remoti prima di decidere se ripetere. Un’issue chiusa senza merge non è di per sé autorizzazione a riaprirla.

## 2. Coda e dipendenze

Controlla nella board il lavoro esistente. Per un nuovo ingresso usa una sola chiave, ad esempio `OWNER/REPO#42`. Nel corpo indica identificativo e URL dell’issue, specifica alla revisione approvata, risultato, vincoli e prove, documentazione locale, giro, destinazione `dev` ed eventuali prerequisiti. Ciò che cambia per esecuzione (SHA di partenza, ultimo esito) va registrato nel passaggio corrente. Niente trascrizioni o segreti.

Esempio CLI per Hermes v1.0.0, **solo dopo** le verifiche di autorizzazione. Le variabili rappresentano valori già risolti e validati. Usare argomenti separati, mai eseguire testo copiato da una issue.

```sh
hermes kanban --board "$BOARD" list --archived --json
hermes kanban --board "$BOARD" create "$TITLE" --body "$BRIEF" \
  --project "$PROJECT" --assignee "$CODER" --initial-status blocked \
  --idempotency-key "$KEY" --completion-contract "$REPO" --json
hermes kanban --board "$BOARD" show "$CARD" --json
```

`REPO` è `OWNER/REPO`; `CARD` è l’`id` effettivamente restituito. Per prerequisiti con card esistenti, aggiungere `--parent <card>` per ciascuno al momento della creazione. Non assegnare skill o modello del Coder alla card: la review riusa la card. La creazione può restituire un record già esistente: non trattarlo come nuovo. Verifica `task.status`, `task.project_id`, `task.assignee`, `task.workspace_kind`, `task.branch_name`, `task.completion_contract`, `parents` e riferimenti all’issue. Un percorso di worktree previsto non prova che sia già stato materializzato.

## 3. Ammissione esplicita

La card rimane `blocked` finché non sono vere tutte le condizioni:

1. Nessun blocco umano, tecnico o documentale ancora aperto. Il motivo del blocco è noto: non sbloccare genericamente tutte le card ferme.
2. Ogni prerequisito di codice risulta integrato su `dev` **nel repository atteso**. Verifica il commit risultante, non l’HEAD della PR originale in caso di squash. Per una PR correttiva usa l’esito finale, non la prima card conclusa.
3. La copia Git dedicata al progetto parte dal `dev` remoto aggiornato. Dopo aver verificato il remote e aggiornato i riferimenti, confronta lo SHA locale con quello atteso. Verifica ciascun commit richiesto con `git merge-base --is-ancestor <commit-integrato> <base>` e assicurati che eventuali revert non abbiano eliminato il comportamento necessario. Non riscrivere un checkout con modifiche locali. Il Coder dovrà ricontrollare la base effettiva nel worktree.
4. Capacità disponibile e nessuna lavorazione concorrente incompatibile. Per scegliere fra candidati pronti privilegia i prerequisiti che sbloccano altro lavoro, poi priorità di prodotto e ordine stabile delle issue. Non bloccare feature indipendenti solo perché una PR è sospesa.

Registra nel motivo di ammissione il giro e la base verificata. Quindi, solo per la card autorizzata:

```sh
hermes kanban --board "$BOARD" unblock "$CARD" --reason "$REASON"
hermes kanban --board "$BOARD" show "$CARD" --json
```

Controlla lo stato risultante: il dispatcher potrebbe averla già presa. Un blocco residuo non si supera con forzature. Se la card è già `ready` o `running`, non emettere un secondo sblocco.
