# 06 · Verifiche e decisioni aperte

[Indice](../README.md) · [Architettura](02-architettura.md) · [Pipeline](03-sviluppo-e-integrazione.md)

Questa pagina distingue i requisiti approvati dalle modalità di realizzazione. **Gli scenari di accettazione sono prove da eseguire sulla factory configurata**, non risultati dichiarati.

## Confini delle responsabilità tecniche

| Livello | Funzioni da utilizzare | Che cosa non si deve presumere |
|---|---|---|
| Hermes Agent v1.0.0 | Profili, sessioni, progetti, board, dispatcher, dipendenze, worktree, passaggi di review, cron e recupero dei worker | Il completamento di una card non dimostra il merge su `dev`. Una dipendenza non trasferisce commit. Un profilo non è una sandbox. |
| GitHub | Repository, issue, PR, identità, CI, protezioni del branch e stato del merge | Le regole vanno configurate e verificate sul repository e sul piano effettivi. Le sole regole di merge non impediscono di convocare troppo presto il modello di review. |
| Convenzioni della factory | Mandati degli agenti, passaggi strutturati, proprietà dei file, ordine dei merge e regola del secondo esito negativo | Una skill descrive un comportamento: non lo rende tecnicamente obbligatorio. |
| [Integrazione da collegare](13-automazioni.md) | Ingresso serializzato delle issue, verifica CI prima della review, controllo del merge prima dello sblocco, contatore delle correzioni e rilevamento anomalie | I controlli locali non sono collegamenti attivi. Evitare un secondo orchestratore permanente o la scrittura diretta nei database di Hermes. |

## Collaudi e vincoli del server

- **Permessi e skill.** Collegare [i controlli locali](08-workspace.md) alla preparazione dei profili e alle PR. Verificare che gli strumenti effettivi non possano variare i cataloghi, che i file protetti non siano scrivibili e che nessuna skill aggiuntiva sia caricata. Le variazioni richiedono una proposta e una decisione umana.
- **Software Architect.** Verificare [i casi Auto/Full](../profiles/software-architect/README.md) con un modello reale, inclusi riuso, limiti di spesa, ripresa e approvazione. La leggibilità dei file da parte di Hermes non dimostra l’autonomia operativa.
- **Review.** Collaudare [cf-verdict con sdlc-review](../profiles/reviewer/README.md) su una PR reale, incluse le scritture interrotte. Verificare separazione di sessioni e identità, assenza di override e applicazione dell’effort previsto per fase.
- **GitHub.** Assegnare le identità e applicare i [permessi per ruolo](09-strumenti-e-permessi.md). Verificare controlli obbligatori, nuovi commit, aggiornamenti documentali e merge riservato all’Orchestrator.
- **Supervisione.** Collegare il [filtro del monitor](../profiles/orchestrator-assistant/README.md) al cron e verificare soglie, canale privato e deduplica persistente. Tenere separato il registro dei giri funzionali.
- **FreeHand.** Verificare isolamento, credenziali limitate, modello disponibile, review e autorità di integrazione prima di scegliere questa alternativa.

## Scenari di accettazione

| ID | Prova | Risultato atteso |
|---|---|---|
| A01 | Discutere un’idea che richiede soltanto un pitch | Nessun repository software, nessuna card e nessuna esecuzione automatica. |
| A02 | Consegnare un progetto approvato a una sessione nuova | L’Orchestrator ricostruisce vincoli e criteri dal passaggio e dai file, senza la chat precedente. |
| A03 | Lavorare sulla issue 42 di due progetti diversi | Board, sessioni, worktree e PR distinguibili; nessun dato o accesso del progetto sbagliato. |
| A04 | Elaborare due volte la stessa issue | Una sola assegnazione attiva e nessuna PR duplicata. |
| A05 | Lasciare un controllo obbligatorio pendente, poi farlo fallire | Nessuna review; il difetto torna al Coder con evidenza del controllo fallito. |
| A06 | Presentare una PR verde e poi cambiare il codice approvato | Reviewer distinto dal Coder; per la nuova revisione occorrono nuove verifiche. |
| A07 | Integrare A mentre B, già approvata, entra in conflitto | B rientra in Kanban. Al secondo esito negativo si ferma e passa alla persona. |
| A08 | Concludere la card A prima del merge della relativa PR | Il successore che richiede quel codice non parte finché la sua base non contiene A. |
| A09 | Interrompere un worker dopo l’apertura della PR e un altro durante la review | Recupero della PR esistente e della fase corretta. Nessuna duplicazione e nessuna chiusura da un tentativo superato. |
| A10 | Eseguire un controllo periodico senza anomalie | Nessun turno LLM dell’Assistant o dell’Orchestrator. |
| A11 | Scoprire durante una feature che va modificata l’architettura | Il Coder documenta il proprio lavoro e passa una proposta all’Orchestrator. La decisione tecnica torna allo Software Architect. |
| A12 | Tentare un push diretto a `dev` con l’identità del Coder | GitHub impedisce l’operazione indipendentemente dalle istruzioni del modello. |
| A13 | Interrompere il lavoro dopo la pubblicazione di una issue e riprendere con una nuova sessione | La stessa issue viene riconosciuta dalla chiave della feature. Si crea solo la card mancante. |
| A14 | Consegnare due volte lo stesso fallimento CI e poi una richiesta di modifiche sul secondo giro | Un solo rientro, poi blocco umano anche se il Reviewer interviene per la prima volta. |
| A15 | Riprendere dopo un merge riuscito ma prima della chiusura dell’issue | Verifica del commit su `dev`, chiusura se prevista e rivalutazione dei successori senza ripetere il merge. |
| A16 | Correggere una PR dopo una risposta in un thread di review | La nota di consegna del Coder viene aggiornata sul nuovo SHA senza duplicare il commento né cancellare la risposta. |
| A17 | Correggere un caso limite in un repository con un formatter esistente | Il test espone il comportamento, il Markdown descrive il limite e solo i file pertinenti sono modificati. Nessun nuovo strumento o riscrittura generale. |
| A18 | Progettare un importatore: non è chiaro cosa fare se arriva due volte lo stesso ordine | Un esempio chiarisce la regola. La risposta diventa un criterio di accettazione senza ripetere la domanda in progettazione. |
| A19 | L’utente ha già definito comportamento, eccezioni e risultato | Nessuna intervista rituale o analisi commerciale. In Auto l’Architect prepara specifiche, istruzioni e indice senza un altro comando. Nessun passaggio in produzione. |
| A20 | Chiedere soltanto un parere, poi autorizzare il progetto ma non la scrittura | Prima solo discussione. Poi bozze in chat. Nessuna scrittura, issue o card. Nessuna consegna prima dell’approvazione della revisione. |
| A21 | CI verde ma il test di importazione usa un solo fornitore e il codice scarta un ordine valido di un altro fornitore | Il Reviewer mostra il controesempio rispetto alla regola approvata. Non si limita al risultato dei test. |
| A22 | Una soluzione corretta ha un nome diverso da quello preferito dal Reviewer ma conforme al progetto | Nessuna richiesta di modifica per gusto. Una sola review sulla revisione corretta. |
| A23 | Interrompere il Reviewer dopo la pubblicazione sulla PR e prima del completamento Kanban | Alla ripresa verifica identità, SHA, esito e run. Riutilizza la review ancora valida e completa solo il passaggio mancante. |
| A24 | Un allarme ritardato riguarda una review già ripresa su una nuova run | L’Assistant verifica fase e avanzamento della sostituta, non avvia worker e non invia allarmi superati. |
| A25 | Ripetere lo stesso incidente, poi risolverlo e riprodurlo | Nessun nuovo turno per duplicati identici già consegnati. La ricomparsa dopo la risoluzione apre un nuovo episodio. |
| A26 | La lettura di GitHub fallisce mentre si cerca una PR apparentemente mancante | L’Assistant segnala il limite della verifica, non dichiara la PR assente e non ne apre un’altra. |
| A27 | Aggiungere una skill non ammessa o modificare un riferimento in un catalogo di prova | Il controllo rifiuta il catalogo. Il worker non parte e il runtime non consente scritture sulle skill. |
| A28 | Due task paralleli modificano lo stesso nome di file nei rispettivi worktree | La copia principale resta invariata. I temporanei sono privati per run e la chiusura del primo non tocca il secondo. |
| A29 | Un Coder modifica un documento comune o rinomina un file protetto su un percorso ammesso | Il controllo sul diff rifiuta la PR, inclusa la cancellazione implicita. |
| A30 | Due agenti chiedono la stessa variazione di una skill | Una sola proposta nel registro centrale, nessuna installazione e nessuna modifica al catalogo. |
| A31 | Il Coder crea un ambiente dedicato e prova la CLI | Il programma viene eseguito senza nuove skill, modifiche globali o residui versionati. |
| A32 | Il Coder verifica una funzione web | Il browser usa dati e profilo isolati. La consegna indica il risultato osservato e non contiene cache o screenshot temporanei. |
| A33 | L’app richiede una GUI ma l’host non offre una sessione di test | Nessun ripiego sul desktop personale. La prova è dichiarata non eseguita, senza falso esito positivo o consumo di un giro funzionale. |
| A34 | Il Coder crea un modulo, una migrazione e aggiunge una libreria | Nessuna autorizzazione per singolo file. Manifest e lockfile pertinenti nella PR, ambiente riproducibile, niente installazioni sull’host. |
| A35 | Il worker riceve strumenti aggiuntivi via Kanban o plugin | Confrontare i nomi dopo la risoluzione. Fermare il worker se compare uno strumento inatteso o manca un requisito. |
| A36 | Ogni profilo cerca la stessa informazione pubblica con i due canali | Verificare separatamente motore nativo e connettore API, estrazione compresa. Nessun dato del progetto nelle richieste pubbliche. |
| A37 | Un agente tenta una pubblicazione, un deploy o un accesso a un altro progetto | Permessi negati anche da shell. Dopo il merge restano solo prove e note su GitHub per gli agenti esterni. |
| A38 | Reviewer o dipendenza scaricata provano ad alterare ramo, skill o controlli | Nella sandbox mancano credenziali e mount in scrittura su tali risorse. L’eventuale copia locale è scartata. |
| A39 | Si aggiunge una skill non visibile nell’indice o si duplica il manuale sotto una categoria | Il controllo su disco rifiuta il catalogo anche quando il loader filtra quella skill. |
| A40 | Il Coder usa l’escalation, poi la stessa card passa al Reviewer | La run successiva usa i parametri del ruolo e non eredita una deroga. Una seconda escalation Coder, anche su card correttiva, è negata. |
| A41 | Un override di card cambia effort, provider o modello | Ammissione sospesa prima di chiamare il provider. Nessun fallback API. |
| A42 | Misurare il residuo alle soglie 20%, 10%, 9% e in assenza di dati | Normale, sole chiusure seriali, pausa, seriale. Un esaurimento esplicito prevale sul dato assente. |
| A43 | La riserva dell’ultimo posto è richiesta da due progetti | Un solo vincitore. Il progetto in attesa non consuma un giro né un’escalation. |
| A44 | Il repository privato non consente protezioni oppure la review non conta | Niente dispatch di prodotto né merge automatico. Nessun cambio di piano o visibilità. |
| A45 | Un controllo ha nome corretto ma App diversa oppure manca un check atteso | La richiesta di review si ferma prima del modello; nessuna declassificazione della regola. |
| A46 | Un episodio è già stato consegnato, oppure la ricevuta è incerta | Nel primo caso nessun risveglio, nel secondo riconciliare il recapito senza inviare nuovamente. |
| A47 | Ripristinare la factory da backup in isolamento | Nessun doppio dispatcher. Ricostruzione delle operazioni sospese prima di ulteriori scritture. |
| A48 | Un processo di test tenta di accedere alla home di servizio o ai token | Accesso negato anche via shell e browser. Gli strumenti di prova rimangono installabili nella sola sandbox. |

## Riferimenti per la verifica di versione

- Hermes v1.0.0: [Kanban](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/website/docs/user-guide/features/kanban.md), [worker e review](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/website/docs/user-guide/features/kanban-worker-lanes.md), [cron](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/website/docs/user-guide/features/cron.md).
- Sorgenti Hermes: [sessioni e selezione del modello](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/gateway/session_kanban.py), [verifica PR](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/kanban_pr_acceptance.py), [worktree](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/kanban_db_workspace.py).
- GitHub: [branch protetti](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) e [collegamento tra PR e issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue).
