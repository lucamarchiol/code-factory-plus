# 18 · Esecutore seriale del pilota

Solo `hermes-100`, `codefactory`, `cf-pilot` / `p_8fca4e4f`, `lucamarchiol/code-factory-plus-pilot:dev`. Il dispatcher nativo indiscriminato resta chiuso. L’operatore installa `pilot_flow.py` in `/opt/cf-pilot` come root 0700, con `serial_coder.py`, `serial_delivery.py`, `pilot_acceptance.py`, `review_gate.py` e il lettore `gh` del pilota. Il timer systemd `cf-pilot-flow.timer` gira ogni 18 secondi dalla fine del passaggio precedente, senza chiamate LLM in attesa. Stato privato in `/srv/code-factory-plus/admin/flow/flow.db`, proiezione filtrata `/opt/cf-pilot/flow.json`. Dati di sessione e Kanban non sono un confine contro un account Linux compromesso: il mandato è limitato dal catalogo amministrativo, non dal testo della chat. Non estendere ad altri progetti o privilegi.

## Comando Desktop

Aprire una nuova chat Orchestrator sulla connessione dedicata. Esempio:

> AUTORIZZO PILOTA. Registra tramite factory queue_feature con title="CF-AUTO: last_word" e acceptance="CF-PILOT-V1-AUTO". Usa esattamente questi valori. Restituisci solo ID e stato.

Sono ammesse solo le funzioni indicate in `status.flow.available`, una volta per funzione. Per ciascuna la firma è `(text)`, separazione via `str.split()`, risultato vuoto se mancante. `last_word` prende l’ultima parola, `second_word` la seconda, `reverse_words` inverte le parole unendole con uno spazio. Le sessioni Desktop sono registrate come `local`; solo `reverse_words` ammette anche la prova CLI `oneshot`. La card iniziale è blocked. Per l’ammissione il servizio cerca una chiamata MCP dell’Orchestrator con ricevuta della card e messaggio esplicito, non un commento Kanban. I tre valori letterali sono necessari. Finestra di ammissione 30 minuti. Con quota non normal non si avviano nuove lavorazioni. Nessun fallback a consumo.

## Limiti e controllo

Un solo ciclo. Il Coder produce una funzione e cinque casi dati; validazione AST, test RED/GREEN in Docker e otto casi del runner. Ramo deterministico, due file, verifica albero e scope, token temporanei separati, CI e verdetto reale sullo SHA corrente, verifica nativa prima del merge e alla chiusura. Sincronizzazione con bundle prodotto da lettore temporaneo separato. Non è un agente di sviluppo per feature arbitrarie. Verdetti negativi, incongruenze o errori richiedono riconciliazione: non sono implementati giri di correzione automatici. Non scambiare `stopped` per un completamento. Non ripetere scritture ambigue. Il monitor GitHub ha cadenza diversa dal timer: controllare `at` e lo stato della PR se la proiezione è precedente all’operazione.

Per fermare nuove attivazioni disabilitare il timer con `systemctl disable --now cf-pilot-flow.timer`, verificare la conclusione dell’eventuale unità attiva e conservare DB, ricevute, workspace e storico. Per il rientro, a unità inattiva, confrontare con `control.preflow`, `acceptance.preflow` e `.cf-pre-automation/orchestrator.preflow.md`, ripristinare selettivamente e riconnettere solo factory. Mai cancellare una card per ripetere una pubblicazione incerta.
