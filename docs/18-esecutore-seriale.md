# 18 · Esecutore seriale del pilota

Solo `hermes-100`, `codefactory`, `cf-pilot` / `p_8fca4e4f`, `lucamarchiol/code-factory-plus-pilot:dev`. Il dispatcher nativo indiscriminato resta chiuso. L’operatore installa `pilot_flow.py` in `/opt/cf-pilot` come root 0700, con `serial_coder.py`, `serial_delivery.py`, `pilot_acceptance.py`, `review_gate.py` e il lettore `gh` del pilota. Il timer systemd `cf-pilot-flow.timer` gira ogni 18 secondi dalla fine del passaggio precedente, senza chiamate LLM in attesa. Stato privato in `/srv/code-factory-plus/admin/flow/flow.db`, proiezione filtrata `/opt/cf-pilot/flow.json`. Dati di sessione e Kanban non sono un confine contro un account Linux compromesso: il mandato è limitato dal catalogo amministrativo, non dal testo della chat. Non estendere ad altri progetti o privilegi.

## Comando Desktop

Aprire una nuova chat Orchestrator sulla connessione dedicata. Esempio:

> AUTORIZZO PILOTA. Registra tramite factory queue_feature con title="CF-AUTO: last_word" e acceptance="CF-PILOT-V1-AUTO". Usa esattamente questi valori. Restituisci solo ID e stato.

Sono ammesse solo le funzioni indicate in `status.flow.available`, una volta per funzione. Per ciascuna la firma è `(text)`, separazione via `str.split()`, risultato vuoto se mancante. `last_word` prende l’ultima parola, `second_word` la seconda, `reverse_words` inverte le parole unendole con uno spazio. Le sessioni Desktop sono registrate come `local`; solo `reverse_words` ammette anche la prova CLI `oneshot`. La card iniziale è blocked. Per l’ammissione il servizio cerca una chiamata MCP dell’Orchestrator con ricevuta della card e messaggio esplicito, non un commento Kanban. I tre valori letterali sono necessari. Finestra di ammissione 30 minuti. Con quota non normal non si avviano nuove lavorazioni. Nessun fallback a consumo.

## Limiti e controllo

Un solo ciclo. Il Coder produce una funzione e cinque casi dati; validazione AST, test RED/GREEN in Docker e otto casi del runner. Ramo deterministico, due file, verifica albero e scope, token temporanei separati, CI e verdetto reale sullo SHA corrente, verifica nativa prima del merge e alla chiusura. Sincronizzazione con bundle prodotto da lettore temporaneo separato. Non è un agente di sviluppo per feature arbitrarie. Verdetti negativi, incongruenze o errori richiedono riconciliazione: non sono implementati giri di correzione automatici. Non scambiare `stopped` per un completamento. Non ripetere scritture ambigue. Il monitor GitHub ha cadenza diversa dal timer: controllare `at` e lo stato della PR se la proiezione è precedente all’operazione.

Per fermare nuove attivazioni disabilitare il timer con `systemctl disable --now cf-pilot-flow.timer`, verificare la conclusione dell’eventuale unità attiva e conservare DB, ricevute, workspace e storico. Per il rientro, a unità inattiva, confrontare con `control.preflow`, `acceptance.preflow` e `.cf-pre-automation/orchestrator.preflow.md`, ripristinare selettivamente e riconnettere solo factory. Mai cancellare una card per ripetere una pubblicazione incerta.
## Riscontro reverse_words

Avvio Orchestrator CLI, card t_2dc18693. Correzioni amministrative: worktree della card invece del default catturato all’import, nuovo legame dei blob dopo il test, controllo della URL esatta che Hermes fissa come contratto al completamento. Run 8 recuperata dopo scadenza, run 9 RED 5 errori attesi e GREEN 18/18. Issue #6 riutilizzata senza duplicati. PR #7 head 49c451b7a9f2db7537f6335db48cbdfb9991c4af, CI 152001213479, review 6339165083, check 152002018728. Merge 2c9f2da1b2b6f061f26160c5617eefb14356dfb5 e sincronizzazione VPS, issue chiusa, ricevuta Kanban run 11. `verify-closed` riconcilia la sola registrazione interna dopo aver verificato gli effetti già conclusi. Non è un ciclo ininterrotto da Desktop. Non riutilizzare i comandi di recupero temporanei delle run precedenti.
