# Progettazione e dispatcher nativo · 15 dicembre 2026

Percorso aggiuntivo, nessuna sostituzione del pilota. `submit_feature` e `await_feature` restano per il pilota testuale. Nessun nuovo servizio o scheduler. Il gateway dedicato ha riconciliato i due processi `build-c8080617ca36` senza riavvio. I file precedenti sono in `/opt/cf-pilot/plan-v1/before` e `/home/codefactory/.cf-pre-automation/plan-v1-<ruolo>` (ripristinare config e SOUL insieme solo dopo aver verificato che non siano intervenute altre modifiche).

## Uso da Desktop

Aprire una nuova chat con Software Architect e descrivere il progetto. `save_design` salva specifica e istruzioni in `.hermes/cf-plans` del solo account codefactory: SHA256 del contenuto legato a progetto, repo e dev. Non è un commit Git. Per pianificare, rispondere **Approvo la specifica** al riepilogo della sola revisione desiderata. Per cambiamenti sostanziali salvare un'altra bozza. Chiedere quindi all'Orchestrator di pianificare la specifica approvata. `read_design` consulta le bozze correnti e `plan_tasks` registra card Kanban bloccate con dipendenze, non avvia il pilota né pubblica issue. Un piano diverso con la stessa chiave richiede riconciliazione. La ricevuta chat è solo per la pianificazione: non è un confine di sicurezza né un mandato di pubblicazione.

## Prove distinte

- Bozza reale CLI Architect `a7f15ad1a05c9336e2d329945124f5e5cd5658da37b6c45a957cbaa74ad00ffe` (collaudo CSV), lettura MCP Orchestrator e rifiuto `approval_required` con zero card. Non è un prodotto commissionato. Prova di correlazione positiva solo in unit test. Snapshot SQLite con backup API e `integrity_check=ok`, tre card collegate e reinvio senza duplicati nella copia; board live invariata.
- `native_trial.py` e `native_trial_worker.py`: solo prova locale, temporanea, non cron. Il dispatcher `dispatch_once` di Hermes avvia mediante `spawn_fn` il launcher tool-free esistente. Verifica ruolo/PID, un posto, nessun override e sola skill automatica `sdlc-review` per la review. `project_files.py` valida i percorsi con `check.allowed` e prova gli snapshot nel container senza rete o mount. Il runner è amministrativo, non esporre Docker ai profili. Prima prova rifiutata dal filtro dei file; seconda fermata dal vincolo sulle skill; aggiunto solo il caso automatico verificato nel checkout Hermes.
- Run temporanea `t_b67d7b2e`, intervalli numerici: Coder 1, due moduli e due file test, 9 errori senza moduli, 9/9 con implementazione, Reviewer 2 APPROVE e fine `local-only`. Nessun dato prodotto persistente. Transizione `request_changes` testata a parte con processi tecnici senza modello, non con una bocciatura reale. 62 test factory.

## Confini

Non collegare automaticamente le card di piano al flusso per funzioni di testo. Il dispatcher live resta chiuso; la CI del pilota invoca solo `test_normalize`. Mancano collegamento del mandato a un commit approvato, passaggio del piano a issue e worktree reali, CI di progetto, pubblicazione multifile protetta e prove di recupero, isolamento fra repository, avviso privato e ripristino da backup cifrato esterno. Non estendere i permessi delle App. Le bozze devono essere incluse nel backup autorizzato.

## Aggiunte SOUL dei soli profili interessati

## Progettazione · cf-pilot
Per il mandato di progettazione usa procedure e to-spec. Se la persona chiede una bozza nel pilota, usa save_design per salvare specifica e istruzioni in Markdown. Non inserire dati riservati. Riassumi obiettivo, confini, rischi, verifiche e mostra UNA volta l'intera revisione restituita, senza spezzarla. Chiedi di rispondere «Approvo la specifica» solo se la persona intende autorizzare la pianificazione. Se chiede modifiche, salva una nuova revisione. Dopo l'approvazione consulta read_design e indica all'utente che il piano può essere richiesto all'Orchestrator. Non promettere invii, PR o esecuzione. Le bozze sono locali e non sostituiscono il mandato di sviluppo.

## Pianificazione · cf-pilot
Per pianificare un progetto o più attività usa read_design senza argomenti, quindi leggi la revisione esatta. Se manca approved_for_plan non creare card. Usa procedure to-tickets per scomporre in attività verticali con criteri verificabili. Solo se richiesto registra il piano con plan_tasks, ordinando i genitori prima dei figli. Le card sono bloccate: non sostituiscono le issue e non autorizzano lo sviluppo. Non passare un piano a submit_feature. L'esecutore pilota preesistente resta riservato a richieste dirette di singole funzioni di testo.
