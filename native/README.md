# Code Factory · profili nativi

Candidata di collaudo separata. Il gateway `cf` conserva l’ID `default`, non è un quarto ruolo. Niente profili aggiuntivi per gli specialisti CLI. [Accettazione F01–F14](../docs/SPEC.md). Non installare il pilota `profiles/`, il suo MCP o le sue policy nell’istanza nativa.

| Profilo | Catalogo esclusivo | Compito |
|---|---|---|
| `product-architect` | shape-tool, grilling, domain-modeling, to-spec, cf-trace | Progettazione e diagnosi |
| `technical-lead` | cf-flow, to-tickets, cf-delivery | Piano, issue, mandato e integrazione |
| `issue-lead` | cf-issue | Una issue per sessione; Test Engineer, Developer e Code Reviewer in tre sessioni Codex CLI isolate |

## Progettazione e piano · solo laboratorio

Contratto di collaudo, non prova di attivazione o di autorità sul servizio. Limitare le operazioni ai repository privati esistenti `lucamarchiol/cf-lab-a` e `lucamarchiol/cf-lab-b`, verificando anche gli ID. Nessuna creazione di repository. Non importare il server del pilota: verificare gli strumenti nativi del server MCP `factory` (`mcp__factory__…`) per ruolo. `status` descrive la sessione; `inspect_project` e `read_design` sono le letture comuni. Nessuno strumento di questo flusso per `default` o `issue-lead`.

- **Product Architect**: `save_design` salva i documenti distinti. `publish_design` apre la PR documentale confermata, senza merge. Dopo integrazione, `approve_design` prima senza confermare, poi con consenso separato per la pianificazione. Rileggere la revisione e il commit approvato.
- **Technical Lead**: `plan_tasks` salva il piano; `read_plan` deve restituire lo stesso piano per ID anche da una nuova sessione. Fermarsi qui per la sola scomposizione. Su richiesta separata `preview_issues` mostra le issue e dipendenze residue senza scrivere su GitHub. Solo il Technical Lead nella stessa sessione Desktop verificata, dopo conferma distinta dell’anteprima, può usare il plugin `publish_issues` (non MCP). Rileggere l’anteprima per verificare numeri, URL e dipendenze, anche dopo un esito incerto.

Per ogni conferma mostrare la `confirmation` originale una volta e attendere la risposta umana identica entro 15 minuti nella stessa sessione Desktop verificata. Mai simulare o riutilizzare consensi. Se mancano strumenti, prove o autorizzazioni, fermarsi: niente sostituzioni con shell o file locali. Piano e pubblicazione non autorizzano sviluppo, card o dispatch. Le prove offline non certificano la disponibilità in Desktop né gli effetti su GitHub.

## Verifica dei ruoli

Conservare la configurazione precedente e le identità; usare la CLI Hermes per rinominare i profili a gateway fermo, non spostare a mano le home. Allineare il nome visibile, la descrizione, `SOUL.md`, `skills.external_dirs` a una sola directory assoluta della release immutabile per ruolo e le impostazioni del rispettivo `role.yaml` via `hermes -p ID config set` per chiave puntata. Applicare `common.yaml` ai ruoli e `dispatcher.yaml` al solo gateway. I frammenti non si caricano da soli. Conservare il dispatch spento sino al collaudo di sicurezza. Il catalogo in Git è fissato dal commit; confrontare ciascun blob, incluse licenze e risorse, e rifiutare extra. Il catalogo storico non descrive questi profili.

La configurazione di collaudo senza accessi di prodotto abilita consultazione delle skill e chiarimenti, non shell o scritture generiche nella home del servizio. `skill_manage` può proporre modifiche, ma `skills.write_approval` ne richiede l’approvazione; non approvare variazioni al catalogo in esercizio. Le istruzioni per GitHub, workspace e Kanban richiedono un ambiente di esecuzione abilitato e verificato separatamente. Non abilitare l’accesso indiscriminato all’host per rendere disponibili le CLI.

Per ogni profilo verificare nel runtime l’identità caricata, riferimenti annidati, modello configurato, strumenti esposti e negazioni. Ogni competenza della tabella deve essere assente dagli altri profili, incluso `default`. Verificare anche roster e RPC autenticata del gateway. Non dedurre un turno del modello da questi controlli.

## Prova locale senza avviare agenti

Usare solo una home Hermes usa e getta, senza gateway, chiavi o credenziali ereditate. Isolare anche HOME e HERMES_KANBAN_HOME; verificare `hermes config path` e percorso DB prima delle prove. Niente login necessario. Non applicare questi comandi a un profilo attivo.

1. [common.yaml](common.yaml) e [dispatcher.yaml](dispatcher.yaml) sono frammenti di riferimento per i profili e per il solo gateway responsabile, non file caricati automaticamente. In una home di laboratorio impostare ogni valore con `hermes config set` per chiave puntata, esempio `hermes config set kanban.dispatch_profiles '["issue-lead"]'`. Rileggere con `hermes config get kanban.dispatch_profiles`. Verificare anche i tipi. Lasciare `kanban.dispatch_in_gateway` falso. Nessuna seconda istanza del dispatcher.
2. In laboratorio puntare `skills.external_dirs` a una sola directory assoluta verificata per volta, es. `hermes config set skills.external_dirs '["/PERCORSO/RELEASE/native/issue-lead/skills"]'`. Aprire ogni skill con il lettore nativo `skill_view`: solo le competenze attese devono risultare visibili tra le nove. In esercizio i percorsi devono appartenere a una release approvata, in sola lettura, fuori dal prodotto. Verificare assenza di copie omonime. Non importare l'intero albero.
3. Con `hermes kanban boards create cf-1001` creare una board sintetica. Ripetere la creazione della stessa card con la stessa chiave, verificare un solo ID, stato e contratto con `hermes kanban --board cf-1001 show ID --json`. Su un'altra board la stessa ricerca non deve trovare la card.

```sh
hermes kanban --board cf-1001 create 'Issue sintetica' --assignee issue-lead --workspace scratch --initial-status blocked --idempotency-key cf:1001:1002 --skill cf-issue --completion-contract example/fixture --json
hermes kanban --board cf-1001 dispatch --dry-run --json
```

4. Nessun avvio atteso. In una prova separata, usare un profilo di laboratorio `issue-lead` senza credenziali, due card indipendenti in A e una pronta in B. Con due claim manuali in A, la simulazione in B deve escludere la terza; bloccare una card di A e verificare che la simulazione in B la ammetta. Controllare che un secondo claim della stessa card fallisca e che due cloni Git `--no-local` non condividano riferimenti. Bloccare tutte le card sintetiche a fine prova. Un claim manuale non prova l'esecuzione di un agente.

## Condizioni per il collaudo operativo

Prima di abilitare l'esecuzione servono prove sul bersaglio. I frammenti **non** configurano da soli questi confini:

- Mandato del titolare e pausa aggiornati e verificabili anche dopo riavvio, dal canale Desktop autorizzato. Provare revoca, nuova sessione, doppia conferma, evento perso e duplicato. Nessun recupero automatico se la fonte non è verificabile. Verificare sottoscrizione e consegna reale `wake`; la sola registrazione non basta. `reconcile_orphans` riguarda i processi, non certifica la riconciliazione GitHub.
- GitHub CLI con `gh api --paginate --slurp`, identità di servizio separate e circoscritte, protezioni e CI richieste sul ramo del prodotto. Provare rifiuto di scritture fuori perimetro e di una PR con destinazione cambiata. Il contratto PR nativo controlla la consegna, non sostituisce le verifiche di integrazione. Non disabilitare i controlli in caso di rifiuto unattended.
- Verificare isolamento anche da shell dell’Issue Lead: due progetti, home e credenziali non condivise, nessun accesso amministrativo, nessuna memoria incrociata o installazione autonoma. Una board, `scratch` e memoria disabilitata non sono un sandbox. Provare separatamente Docker e Codex CLI con identità dedicata, senza accesso del codice del prodotto all'autenticazione. Nessun accesso al socket privilegiato dell'host.
- Laboratorio privato autorizzato: dimostrare sviluppo completo su due progetti eterogenei, review negativa, pausa, quota, ripartenza, avanzamento della base, CI, merge, chiusura, sblocco successore e ricostruzione dalla versione distribuita. Associare prove e limiti alla revisione nella PR. Non usare il repository della Factory come prodotto di prova.

## Rientro

Nessun servizio da disinstallare per questa candidata. Conservare la release precedente. Prima di ogni attivazione autorizzata preservare configurazione e sorgenti verificati; per il rientro fermare nuove ammissioni, attendere i writer, riconciliare gli effetti GitHub e ripristinare insieme configurazione e release precedenti. Verificare un unico responsabile per progetto e nessun replay.
