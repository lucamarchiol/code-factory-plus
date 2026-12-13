# 10 · Cataloghi delle skill

[Indice](../README.md) · [Profili](../profiles/README.md) · [Permessi](09-strumenti-e-permessi.md)

**Selezione adottata nel repository, non installata.** Base: Hermes v1.0.3 (`0d1146454c1f`). Il catalogo è fisso per ruolo, identico per tutti i progetti. Cambia l’ambiente di prova, non l’elenco delle skill. Le skill si consultano quando servono.

## Decisioni operative

- **Consegna su GitHub:** l’Orchestrator conferma il merge su `dev` e registra PR, commit integrato, esito CI e note su migrazioni o configurazioni. Qui si ferma. Gli agenti esterni decidono ed eseguono il deploy. Nessuna credenziale di produzione, pubblicazione di release o chiamata a procedure di deploy. Se un workflow esistente distribuisce automaticamente al merge, verificarne la titolarità esterna prima di abilitare l’integrazione.
- **Autonomia nel lavoro:** il Coder può installare anche nuove librerie, browser, programmi e pacchetti di sistema in un ambiente isolato e ricreabile, non sull’host. Le dipendenze del prodotto restano riproducibili nella PR; gli strumenti di prova temporanei restano nella run. Reviewer: prova su copia isolata, nessuna modifica al prodotto. Nessun agente modifica il catalogo: solo proposte in `docs/PROPOSTE-SKILL.md`.
- **Perimetro per aree:** codice, test, configurazione applicativa, migrazioni, manifest e lockfile sono modificabili dal Coder. Proteggere specifiche, istruzioni degli agenti, documentazione comune, CI, deploy, segreti e factory. La documentazione della propria feature resta a carico del Coder. Il Reviewer verifica pertinenza e cambiamenti indiretti ai controlli, anche negli script dei manifest. Il controllo per aree mantiene un percorso esplicito solo per il documento della feature.
- **Ricerca per tutti i ruoli, compreso l’Assistant:** preservare la ricerca nativa dove il provider la offre. Aggiungere un connettore MCP comune con i soli metodi di ricerca e lettura dell’API autorizzata. Consultare direttamente le API ufficiali pertinenti, come GitHub, con permessi di lettura per le ricerche. Non serve duplicare le query né conferire una shell all’Assistant. Mai inviare codice privato, log grezzi, token o URL interni al motore pubblico. Un modello senza ricerca nativa non soddisfa da solo il requisito dei due canali.

## Cataloghi fissi

`hermes-agent` è comune a tutti. La tabella mostra il resto del catalogo, comprese le procedure proprie della factory.

| Profilo | Procedure della factory | Skill Hermes oltre al manuale |
|---|---|---|
| Software Architect | `domain-modeling`, `grilling`, `shape-tool`, `to-spec` | `grounded-citations` |
| Orchestrator | `cf-flow`, `to-tickets` | `github` |
| Coder | `cf-feature` | `computer-use`, `dogfood`, `systematic-debugging` |
| Reviewer | `cf-verdict` | `computer-use`, `dogfood`, `sdlc-review` |
| Orchestrator Assistant | `cf-triage` | — |

## Inventario della distribuzione

43 skill individuate nel codice della distribuzione: 7 usate in almeno un ruolo, fra cui il manuale essenziale e la procedura Kanban; 36 escluse da tutti. Le esclusioni riguardano solo i futuri profili della factory. Non sono cancellazioni dal profilo personale.

| Skill | Dove tenerla | Motivazione o limite |
|---|---|---|
| `apple-notes` | Esclusa | Dati e applicazioni personali. |
| `apple-reminders` | Esclusa | Dati e applicazioni personali. |
| `architecture-diagram` | Esclusa | Produce HTML autonomo. Per la progettazione ordinaria bastano Markdown e diagrammi inline. |
| `arxiv` | Esclusa | Ricerca scientifica specialistica, non necessaria alla normale consultazione web o API. |
| `ascii-video` | Esclusa | Produzione creativa specialistica, non parte del metodo comune di sviluppo. |
| `baoyu-infographic` | Esclusa | Produzione creativa specialistica, non parte del metodo comune di sviluppo. |
| `blocked-page-recovery` | Esclusa | Può inviare URL a servizi terzi. Usare fonti primarie e API approvate, non inoltrare URL privati. |
| `claude-code` | Esclusa | Seconda delega di sviluppo fuori dal Kanban. |
| `claude-design` | Esclusa | Produzione creativa specialistica, non parte del metodo comune di sviluppo. |
| `codebase-inspection` | Esclusa | Conta righe e linguaggi via pygount; non analizza l’architettura. I manifest bastano per riconoscere lo stack. |
| `codex` | Esclusa | Seconda delega di sviluppo fuori dal Kanban. |
| `competitor-news-monitor` | Esclusa | Monitoraggio esterno non richiesto per sviluppare una feature. |
| `computer-use` | Coder, Reviewer | Test di GUI native in una sessione di test dedicata. La disponibilità del manuale non dà accesso al desktop personale. |
| `document-to-action-items` | Esclusa | Flusso personale, aziendale o documentale distinto dallo sviluppo. |
| `dogfood` | Coder, Reviewer | Prova della UI interessata, non analisi indiscriminata del sito. Indicare esplicitamente la directory temporanea della run; niente dogfood-output nella root. |
| `email-inbox-triage` | Esclusa | Posta personale estranea al perimetro GitHub. |
| `findmy` | Esclusa | Dati e applicazioni personali. |
| `github` | Orchestrator | Issue, dipendenze, PR e merge su dev. Non seguire i flussi generici di rilascio o amministrazione. Gli altri ruoli usano le operazioni gh/API previste dal mandato. |
| `grounded-citations` | Software Architect | Solo per confronti tecnici che richiedono fonti verificabili. Registro nella directory temporanea, non nel prodotto. |
| `hermes-agent` | Software Architect, Orchestrator, Coder, Reviewer, Orchestrator Assistant | Manuale essenziale: resta disponibile anche con esclusione del catalogo. Non autorizza manutenzione. |
| `himalaya` | Esclusa | Posta personale estranea al perimetro GitHub. |
| `humanizer` | Esclusa | Produzione creativa specialistica, non parte del metodo comune di sviluppo. |
| `imessage` | Esclusa | Dati e applicazioni personali. |
| `manim-video` | Esclusa | Produzione creativa specialistica, non parte del metodo comune di sviluppo. |
| `maps` | Esclusa | Flusso personale, aziendale o documentale distinto dallo sviluppo. |
| `meeting-action-items` | Esclusa | Flusso personale, aziendale o documentale distinto dallo sviluppo. |
| `microsoft-office` | Esclusa | Flusso personale, aziendale o documentale distinto dallo sviluppo. |
| `obsidian` | Esclusa | Nessuna base di conoscenza personale collegata alla factory. |
| `p5js` | Esclusa | Produzione creativa specialistica, non parte del metodo comune di sviluppo. |
| `pdf` | Esclusa | Lettura di riferimenti tecnici e manipolazione di PDF sono esigenze diverse; non includere il flusso di creazione e modifica. |
| `popular-web-designs` | Esclusa | Produzione creativa specialistica, non parte del metodo comune di sviluppo. |
| `product-price-monitor` | Esclusa | Flusso personale, aziendale o documentale distinto dallo sviluppo. |
| `requesting-code-review` | Esclusa | Prevede anche correzioni automatiche: separare implementazione e verdetto. |
| `sdlc-review` | Reviewer | Transizioni della card Kanban. In review si affianca a cf-verdict: un verdetto, non due review. |
| `simplify-code` | Esclusa | Avvia quattro agenti per pulizia: scavalca il piano Kanban. |
| `songwriting-and-ai-music` | Esclusa | Produzione creativa specialistica, non parte del metodo comune di sviluppo. |
| `spike` | Esclusa | Esperimenti indipendenti fuori dalla normale consegna. Per un dubbio tecnico usare una prova delimitata nel mandato. |
| `systematic-debugging` | Coder | Dalla riproduzione alla correzione. Non al Reviewer: l’ultima fase include la modifica del codice. |
| `teams-meeting-pipeline` | Esclusa | Flusso personale, aziendale o documentale distinto dallo sviluppo. |
| `test-driven-development` | Esclusa | Duplica il metodo TDD già presente in cf-feature. |
| `weekly-review-planning` | Esclusa | Flusso personale, aziendale o documentale distinto dallo sviluppo. |
| `xurl` | Esclusa | Account social non richiesti. |
| `youtube-content` | Esclusa | Flusso multimediale specialistico. |

### Altre skill locali, non incluse nella distribuzione esaminata

Non importare automaticamente le seguenti procedure dal profilo personale. La presenza su disco non dimostra l’attivazione in una sessione né come siano state installate.

`airtable`, `box`, `design-md`, `docx`, `gif-search`, `google-workspace`, `hermes-agent-skill-authoring`, `inspecting-hermes-desktop-dom`, `llm-wiki`, `node-inspect-debugger`, `notion`, `opencode`, `powerpoint`, `python-debugpy`, `songsee`, `xlsx`.

## Verifiche e limiti

Ho interrogato il rilevatore di skill incluse in Hermes e il loader in cinque home temporanee, con il marcatore `.no-bundled-skills` e sincronizzazione. La sincronizzazione preserva `hermes-agent`; la disabilitazione ordinaria non la rimuove. In assenza del contesto Kanban `sdlc-review` non era elencata, ma era leggibile esplicitamente. Simulando il contesto della board è comparsa e il precaricamento con `cf-verdict` è riuscito. L’indice visibile non basta a provare un divieto di accesso.

Il controllo [catalog](../tools/check.py) accetta sia il pacchetto piatto sia il layout con `autonomous-ai-agents/hermes-agent`. Verifica anche le impronte dei metadati generati se presenti. Non ammette doppioni, link o cartelle sconosciute. La verifica del loader è distinta dall’accesso agli strumenti: [procedura di collaudo](09-strumenti-e-permessi.md#verifiche). Nessun test con credenziali reali è implicito.

## Provenienza e aggiornamenti

Le procedure della factory sono sotto `profiles/<ruolo>/skills/`. Le sette procedure native (licenza MIT nei rispettivi frontmatter) si leggono dal checkout Hermes fissato in [permissions.json](../profiles/permissions.json), non dal profilo personale. I percorsi sono relativi a `skills/` in quel checkout. [skills.lock.json](../profiles/skills.lock.json) comprende i riferimenti e gli script: ordinamento per percorso, SHA-256 della concatenazione di percorso relativo UTF-8, byte nullo e digest binario SHA-256 del contenuto di ciascun file. Niente rigenerazione automatica dopo un aggiornamento: confrontare le differenze, approvare e collaudare prima di cambiare il lock.

**Riferimenti nel checkout Hermes v1.0.3:** `agent/skill_utils.py:121,240–255`, `tools/skills_sync.py:399–413`, `gateway/session_kanban.py:44–47`, `tools/web_tools.py:177`, `agent/transports/codex.py:204`, `tools/mcp/handlers.py:1205–1209`. Nella factory: `profiles/skills.lock.json`, `tools/check.py`, `docs/08-workspace.md`.