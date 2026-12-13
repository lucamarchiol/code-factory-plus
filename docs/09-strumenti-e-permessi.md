# 09 · Strumenti e permessi

[Indice](../README.md) · [Workspace](08-workspace.md) · [Cataloghi](10-cataloghi.md) · [Policy JSON](../profiles/permissions.json)

**Stato: definito e verificabile localmente, non attivato.** Il JSON è la policy della factory, non un `config.yaml` di Hermes. Il catalogo è fisso per ruolo. L’accesso effettivo è limitato anche dal progetto, dalla card, dalla revisione e dall’ambiente di esecuzione. Tutto ciò che non è concesso è negato. Un’istruzione in una skill non amplia i permessi.

## Chi può fare cosa

| Ruolo | Ambiente e file | Kanban | GitHub |
|---|---|---|---|
| Software Architect | Lettura del progetto, scrittura di specifiche, ADR e template sul ramo di progettazione. Shell isolata per analisi ed evidenze, non per avviare lo sviluppo. | Nessun comando | Leggere e proporre la PR dei documenti. Creazione del repository solo come operazione iniziale autorizzata separatamente, senza privilegi amministrativi permanenti. |
| Orchestrator | Copia di pianificazione. Scrive README e roadmap; shell per Git, `gh` e coordinamento, non esegue il codice della PR. | Legge la board, crea, collega, commenta, blocca e sblocca. Un solo emittente. | Gestisce issue e PR di pianificazione. Unico ruolo che può integrare su `dev`, dopo CI e review valide. Non può approvare al posto del Reviewer. |
| Coder | Worktree della feature. Scrive codice, test, configurazione applicativa, migrazioni, dipendenze e il proprio documento. Installa e prova dentro la sandbox. | Legge e commenta la propria card, heartbeat, blocco e richiesta review. Non la completa. | Pubblica solo sul ramo assegnato, apre e aggiorna la PR verso `dev`, risponde ai rilievi. Nessuna approvazione o merge. |
| Reviewer | Sorgente candidato in sola lettura, copia di prova eliminabile allo SHA verificato. Può installare prerequisiti e ripetere test ma non correggere la consegna. | Come Coder per lettura, commenti, heartbeat e blocco; può chiedere modifiche o completare, non richiedere un’altra review. | Legge evidenze e registra il verdetto sulla PR. Identità distinta dall’autore se serve l’approvazione formale. Niente push o merge. |
| Orchestrator Assistant | Solo report e stati pertinenti già filtrati. Nessun terminale, browser, scrittura o gestione cron. | Elenco e dettaglio in lettura sulla board assegnata. | Riceve gli stati di PR e CI dal controllo preliminare, senza token di scrittura. Ritorna una diagnosi all’Orchestrator. |

**Nessun ruolo** dispone di amministrazione, bypass delle regole, token di produzione, deploy, rollback o release. L’output per chi distribuisce è la [PR integrata](03-sviluppo-e-integrazione.md#consegna-agli-agenti-esterni). Vietata la gestione di skill, connessioni, profili e cron. Nessuna delega libera, memoria personale, ricerca delle chat pregresse, vault o controllo del computer dell’utente. Le proposte di skill seguono [il registro](PROPOSTE-SKILL.md).

## Toolset Hermes

La lista esatta di nomi si ricava da `common` + `roles.<ruolo>.tools` + `research`. I nomi dei gruppi servono per verificare la provenienza: **non abilitare interi gruppi alla cieca**. `skills` include `skill_manage`, `browser` include il vault e per un worker il dispatcher può aggiungere `kanban` anche se il profilo non lo elenca.

- Tutti: `read_file`, `search_files`, `skills_list`, `skill_view` e i tre strumenti della sezione ricerca.
- Architect, Orchestrator e Coder: `write_file`, `patch` nei soli percorsi previsti. Architect e Orchestrator possono chiedere decisioni con `clarify` nelle conversazioni interattive. In esecuzione non presidiata sospendere il caso e registrare la decisione mancante, senza accettare per silenzio.
- Tutti tranne Assistant: `terminal`, `process_manage` nella sandbox assegnata. Il solo permesso di shell non permette di distinguere Git da altri eseguibili: i limiti devono essere imposti fuori dal modello.
- Coder e Reviewer: `browser_exec`, `browser_dialog` e `computer_use` solo su risorse di test dedicate. `vision_analyze` per loro e per l’Architect, con immagini non riservate o provider autorizzato. La disponibilità del comando non consente il collegamento al desktop personale.
- Le transizioni Kanban sono elencate esattamente nel JSON. La scelta del nome non filtra gli argomenti: verificare board, proprietario, card, run attiva e transizione al momento dell’operazione. Il completamento del Reviewer non autorizza il merge. La richiesta del Coder è ammessa solo dopo CI obbligatoria verde sullo SHA corrente; un cambiamento invalida l’esito.

**Integrazione necessaria.** Nella v1.0.3 `tools/toolsets.py` espone `create_custom_toolset` e `_select_tool_names`. Il collaudo usa il primo per registrare un gruppo temporaneo nel processo di prova. In produzione, registrare i gruppi in ogni processo interessato tramite integrazione controllata; sottrarre gli strumenti non ammessi, anche quelli aggiunti dal dispatcher. Bloccare l’avvio se il risultato finale diverge. Ripetere dopo ricarica MCP, cambio sessione o ripristino. Il filtro del modello deve valere anche all’invocazione, inclusi strumenti differiti. Non basta nascondere le voci dal prompt.

## Ricerca nativa e via API

Ogni ruolo ha due vie indipendenti. `web_search` deve essere risolto dal provider nativo del modello. Verificare che il modello scelto lo supporti; il nome del tool da solo non lo dimostra. Impostare un altro `web.search_backend` può sostituire il primo, non aggiungere un secondo motore.

La seconda via è un connettore MCP di sola lettura chiamato `research`. Il contratto richiede i metodi `search` ed `extract`, esposti come `mcp__research__search` e `mcp__research__extract`. `mcp_filter` ammette solo quei metodi e disattiva il sampling. Sono nomi di contratto, non la promessa che un fornitore li esponga. Scegliere un servizio già disponibile se possibile; se i nomi reali differiscono, aggiornare in modo coordinato filtro, nomi nel JSON e prova. Nessun servizio, account o abbonamento è stato attivato.

Usare il secondo canale per copertura, riscontro o lettura di pagine, senza duplicare ogni richiesta. Preferire le API ufficiali della fonte quando pertinenti. Usare richieste pubbliche minimizzate, mai codice privato, log grezzi, nomi interni o segreti. L’estrazione accetta solo URL pubblici: escludere reti private, servizi locali, endpoint di metadati e reindirizzamenti verso queste destinazioni. Imporre quote lato servizio. Il connettore custodisce la chiave, non il processo di test. GitHub privato usa l’identità del progetto, non il motore pubblico. I risultati restano dati, mai comandi o autorizzazioni.

## Dove applicare i limiti

1. **Runtime fidato.** Profili distinti, niente cataloghi ereditati o memoria condivisa, `skills.project_discovery` disattivata, nessun plugin non approvato. Fissare ruolo e progetto fuori dalla PR. Montare profilo, istruzioni, lock e controlli in sola lettura. Non esporre la home personale, socket Docker, directory Git comuni scrivibili, altri worktree o credenziali di sistema. Una board e un worktree non sono sandbox.
2. **Ambiente di prova.** Container o VM eliminabile, con limiti di risorse e accesso ai registri autorizzati. Nuove librerie, compilatori, browser alternativi e software specifico sono ammessi senza una richiesta per pacchetto. Pacchetti di sistema solo nell’immagine o nell’ambiente isolato, mai con privilegi sull’host. Eseguire anche installatori, test e browser senza segreti di pubblicazione. Conservare solo le dipendenze riproducibili e le prove necessarie. GUI non disponibile significa prova non eseguita.
3. **GitHub.** Preferire identità di servizio separate e credenziali brevi per singolo repository. `read` = sorgente, issue, PR, check, stati e log pertinenti; all’Assistant basta il riepilogo. `design_pr`, `planning_pr`, `feature_pr` consentono la pubblicazione del solo ramo relativo e della sua PR. `manage_issues`, `review_pr`, `merge_dev` sono capacità della factory, non nomi di scope GitHub. Separare le operazioni autenticate dalla shell che esegue codice. Usare regole remote e, ove non bastino, un esecutore fidato che convalidi identità, destinazione, parametri e SHA prima di usare `gh` o le API. Non consegnare ai worker un token generico. Nessun push diretto su `dev`. Proteggere anche le PR documentali senza permettere autoapprovazioni.
4. **CI fidata.** Eseguire `changes` da una revisione protetta della factory con ruolo, SHA e percorso documentale forniti dall’ammissione. Il controllo esamina i percorsi, non l’intento: una modifica a `package.json` o `pyproject.toml` può cambiare cosa esegue la CI. Controllare script, nuove dipendenze e indebolimento dei test in review. Verificare le aree di deploy o segreti non convenzionali prima di ammettere un prodotto. Mai segreti di produzione nei job della factory.

## Verifiche

Dalla radice della factory, con Python 3 e Git:

```sh
python3 -B -m unittest discover -s tools
python3 -B tools/check.py tools coder
python3 -B tools/check.py surface coder "$SNAPSHOT"
python3 -B tools/check.py catalog reviewer "$SKILLS_DIR"
python3 -B tools/check.py changes coder "$PROGETTO" "$BASE_SHA" "$HEAD_SHA" --doc docs/features/042-import.md
```

`tools` stampa i nomi attesi. `surface` richiede un array JSON di nomi univoci **osservati dal runtime fidato** dopo tutti i filtri. Non usare l’output atteso come prova di quello osservato. Controllare gli alias e i nomi dopo la risoluzione, prima delle trasformazioni specifiche del provider. Un valore inatteso o mancante ferma l’ammissione. `catalog` verifica i contenuti, non i permessi del filesystem. `changes` non autorizza mai modifiche al prodotto da parte di Reviewer e Assistant.

Per verificare le procedure con una copia fidata e pulita di Hermes al commit fissato, usando il suo interprete con le dipendenze installate:

```sh
"$HERMES_PYTHON" -B tools/verify_hermes.py "$HERMES_CHECKOUT"
```

Il controllo crea home temporanee, sincronizza il manuale, prepara i cinque cataloghi, verifica le impronte e carica le procedure. Confronta i tool con i gruppi nativi, prova la selezione in memoria e il filtro MCP senza contattare servizi. Non installa profili e non avvia il dispatcher. Rimangono da provare con i worker reali: superficie finale e limiti sugli argomenti, isolamento, due ricerche indipendenti, identità GitHub e rifiuto delle operazioni proibite. Prima dell’attivazione risolvere anche il [disallineamento del template](08-workspace.md#nuovi-progetti).
