# CF — collaudo pianificazione, non esecuzione

Solo `hermes-100`, utente `cf` (1004), laboratori privati `lucamarchiol/cf-lab-a` e `lucamarchiol/cf-lab-b`. Non è il percorso di produzione per progetti arbitrari. I profili sono una separazione degli strumenti, **non** utenti Unix diversi. Il proprietario dell’account di servizio e delle basi Desktop fa parte del confine di fiducia. Non esporre shell, codice di prodotto, file scrivibili di sistema o socket del broker a worker non fidati. Non abilitare l’esecuzione con questo overlay.

## Installazione controllata

1. Verificare che il commit sia la punta esaminata della PR, che i profili non abbiano attività in corso e che non esistano già socket, stato o sovrapposizioni omonime. Conservare copie private verificate delle configurazioni e registrare percorsi, modalità e destinazioni iniziali.
2. Sotto `/opt/cf/releases/<sha>` non scrivibile da `cf`, distribuire `native/` e soltanto `live/{__init__,native_entry,control,planning_profile,private_create,breakdown,plan_issues,project_github}.py` e `live/factory_issues/`. Il puntatore separato `/opt/cf/planning` e `build-<sha>` devono concordare. Non sostituire i servizi precedenti. Nessun timer.
3. Verificare le quattro unità con `systemd-analyze verify`. Attivare i due socket per la prova senza persistenza al riavvio. Solo il servizio isolato riceve la chiave Delivery via `LoadCredential`. Il lettore non ha rete esterna; la conferma non si deduce dal progetto, dalla CLI o da una card. Non distribuire credenziali ai profili.
4. Prima provare `status`, `inspect_project` sui due laboratori e il rifiuto di un nome fuori elenco; verificare il blocco delle pubblicazioni. Con `CF_PLANNING_WRITES=0` sono possibili bozze locali ma non conferme di approvazione né scritture GitHub. Il valore `1` nell’unità è un’attivazione separata e solo nel laboratorio verificato; non sostituisce le conferme Desktop. Non modificare il file comune dell’App.
5. Applicare `live.planning_profile.native_config` alla configurazione grezza di ciascuno dei due ruoli con la sua home e il Python Hermes verificato. Usare il salvataggio Hermes e rileggere la configurazione risolta. Installare il plugin `factory-issues` solo per `technical-lead`. Controllare le skill effettivamente lette nel gateway e i nomi degli strumenti in una nuova sessione, senza alterare `issue-lead` e `default`.
6. Il titolare conferma separatamente PR documentale, revisione integrata per pianificazione e pubblicazione dell’anteprima delle issue. Dopo conferma verificare issue e dipendenze su GitHub e rileggere l’anteprima. Nessuna di queste operazioni costituisce un mandato di sviluppo. Le fixture offline non sono autorizzazioni né evidenza Desktop.

## Bacheca del Technical Lead · laboratorio

Applicare `technical-lead-kanban.yaml` **dopo** il punto 5, soltanto al Technical Lead. Il canale GUI usa la selezione `cli`. Non cambiare `acp`, gli altri profili, il server MCP, i plugin, le approvazioni o il dispatcher. Il toolset nativo Kanban comprende anche operazioni di modifica della bacheca, non è un permesso di sola lettura. Non attivarlo per progetti esterni al laboratorio. Non abilita da solo lo sviluppo.

- Prima del cambio controllare assenza di attività, coda e dispatcher; salvare la configurazione corrente con hash e permessi. Procedere solo se la differenza nelle due liste è esclusivamente la rimozione di `kanban` dai disabilitati e la sua aggiunta a `cli`. Applicare le sole chiavi puntate con `hermes -p technical-lead config set`, senza copiare il frammento al posto di `config.yaml`.
- Sul VPS confrontare in una nuova sessione la risposta alla medesima richiesta di consultazione con `hermes -p technical-lead kanban --board default list --json`. Verificare che il profilo abbia effettivamente chiamato `kanban_list`; non dedurlo dal testo della risposta o dalla disponibilità della CLI. Verificare inoltre gli strumenti di pianificazione e la mancata attivazione del dispatch. Non introdurre card di prova nella coda condivisa.
- In caso di errore ripristinare la copia del solo Technical Lead precedente a questo passaggio e verificarne l’hash. Questa operazione non rimuove il planner del punto 5.

## Rientro

Bloccare nuove connessioni ai soli socket di prova, accertare che le richieste in corso siano finite, ripristinare i file dei due profili dalle copie verificate e togliere il solo collegamento al plugin introdotto con questa modifica. Rimuovere soltanto le unità e il puntatore temporanei creati; ricaricare systemd e riverificare profili, cataloghi e stato dei servizi. Conservare lo stato per riconciliazione se ci sono bozze o effetti; il ripristino locale non annulla PR o issue. Nessun riavvio del gateway condiviso se vi sono sessioni al lavoro.
