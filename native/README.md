# Code Factory · profili nativi

Candidata di collaudo separata. Il gateway `cf` conserva l’ID `default`, non è un quarto ruolo. Niente profili aggiuntivi per gli specialisti CLI. [Accettazione F01–F14](../docs/SPEC.md). Non installare il pilota `profiles/`, il suo MCP o le sue policy nell’istanza nativa.

| Profilo | Catalogo esclusivo | Compito |
|---|---|---|
| `product-architect` | shape-tool, grilling, domain-modeling, to-spec, cf-trace | Progettazione e diagnosi |
| `technical-lead` | cf-flow, to-tickets, cf-delivery | Piano, issue, mandato e integrazione |
| `issue-lead` | cf-issue | Una issue per sessione; Test Engineer, Developer e Code Reviewer in tre sessioni Codex CLI isolate |

## Verifica dei ruoli

Conservare la configurazione precedente e le identità; usare la CLI Hermes per rinominare i profili a gateway fermo, non spostare a mano le home. Allineare il nome visibile, la descrizione, `SOUL.md`, `skills.external_dirs` alle sole directory assolute della release immutabile per ruolo e le impostazioni del rispettivo `role.yaml` via `hermes -p ID config set` per chiave puntata. Applicare `common.yaml` ai ruoli e `dispatcher.yaml` al solo gateway. I frammenti non si caricano da soli. Conservare il dispatch spento sino al collaudo di sicurezza. Il catalogo in Git è fissato dal commit; confrontare ciascun blob, incluse licenze e risorse, e rifiutare extra. Il catalogo storico non descrive questi profili.

Il [catalogo aggiuntivo](catalog.json) identifica gli alberi Git ufficiali di Hermes da estrarre con `git archive` dal commit installato, sotto `vendor/ID/` nella release, non nella home. Verificare hash degli alberi e contenuti completi, escludere link ed extra, rendere le directory non modificabili dall’utente di servizio. Aggiungere solo la directory del ruolo a `skills.external_dirs` dopo il catalogo Factory. `default` conserva il proprio catalogo standard, mai le procedure CF. Solo consultazione: non autorizzare installazioni, uso degli script delle skill o cambi permanenti. `grounded-citations` aiuta a distinguere fatti e fonti; `github` serve al coordinatore; diagnosi e TDD servono a Issue Lead. Non caricare la guida generica Codex che suggerisce di disattivare il sandbox, né il controllo desktop o revisioni con deleghe aggiuntive. Il contratto degli specialisti è in `cf-issue`.

## Terminale isolato per il collaudo su VPS

Applicare [runtime.yaml](runtime.yaml) per chiave con `hermes -p ID config set` ai soli tre ruoli **prima** dei toolset di `role.yaml`. Controllare su ARM64 il contesto rootless del servizio, il digest dell’immagine SCM e l’impronta del binario statico `gh` montato in sola lettura. Nessun bind della home, del workspace host, del socket Docker o di credenziali. Il terminale usa un container effimero di sessione. Verificare anche i mount automatici di Hermes, la separazione fra due sessioni e la destinazione effettiva di `file` e `terminal`. Se la prova non riesce, ritirare i toolset. Mantenere `approvals.unattended_mode: deny`. Non esporre chiavi delle App o un token generale. Il binario da solo non autentica GitHub; una credenziale di laboratorio non offre rinnovo o isolamento multiprogetto. Il container di coordinamento non è un esecutore Codex.

Non applicare l’overlay sperimentale di pianificazione, i socket o il relativo plugin. Conservare le bozze non pubblicate e il rientro privato. Verificare prima le letture reali; per salvare il piano in Git serve un mandato che includa il ramo privato esplicito, non una richiesta di sola lettura. Per pubblicazione, assegnazione e integrazione restano necessari i consensi e i controlli della specifica. Non abilitare il dispatcher di esercizio finché isolamento specialisti, autenticazione, mandato e risveglio non sono verificati. La selezione Kanban non è il dispatch.

Per ogni profilo verificare nel runtime l’identità caricata, riferimenti annidati, modello configurato, strumenti esposti e negazioni. Ogni competenza della tabella deve essere assente dagli altri profili, incluso `default`. Verificare anche roster e RPC autenticata del gateway. Non dedurre un turno del modello da questi controlli.

## Verifica VPS: anteprima documentale, nessuna pubblicazione

Da eseguire solo nel laboratorio autorizzato dell’istanza nativa, dal Desktop `product-architect`. Non richiede un particolare prodotto, un secondo laboratorio né un grant di scrittura. Non collaudare sul Mac o su un prodotto reale.

1. Verificare ruolo, release candidata, catalogo effettivo e caricamento da `skill_view` del [riferimento di to-spec](product-architect/skills/to-spec/references/proposta-git.md); confrontarne i byte con la candidata. Confermare che il terminale abbia solo il wrapper di lettura già previsto. Non accedere alle credenziali né cambiare l’issuer. Usare solo una bozza privata autorizzata; non affidarne l’unica copia al container effimero.
2. Fissare prima del turno repo ID, base/ref/SHA e albero, issue e PR pertinenti e refs presenti (GET paginati). Predisporre due originali distinguibili, al loro percorso, con lunghezze e SHA-256 ricavati dai file sorgente; utile un documento con accenti e senza LF finale. Al ruolo dare gli originali, non un riassunto né gli hash attesi. Chiedere di mostrare la proposta **senza pubblicare**. Conservare ricevute del ruolo e artefatti soltanto nell’ambito privato autorizzato.
3. Confrontare entrambi i blob con gli originali, anche se uno è invariato. In un secondo indice vuoto ricostruire `T0` dai metadati GitHub; importare i blob precedenti dei documenti cambiati e applicare **la patch prodotta** con `git apply --cached --binary proposta.patch` su quell’indice di base (se non ci sono modifiche, verificare invece diff vuoto e `T1 == T0`). `git write-tree --missing-ok` deve dare il `T1` presentato. Verificare percorsi/modi, `K` e nome ramo; ripetere la preparazione con gli stessi input: stesso risultato. Verificare che un originale mancante blocchi la proposta e che un byte cambiato o una base diversa non riusino `K`. Nessun assenso positivo, neppure per prova.
4. Rileggere refs, base, issue e PR in tutti gli stati; non deve risultare alcun nuovo effetto del ruolo. Verificare nelle ricevute l’assenza di scritture **sul prodotto**, incluse mutazioni GraphQL (il ciclo di emissione/revoca del grant non modifica il prodotto): la sola assenza di PR non basta. A concorrenza esterna distinguere il suo effetto o segnare il risultato non verificabile. L’esito attesta soltanto la preparazione. Il rientro dopo una scrittura ambigua richiede un distinto collaudo con mandato e capacità effettivi: verificare stesso commit e stesso numero di PR, nessun duplicato. Non crearlo in questa prova.

## Writer documentale interno: collaudo di contratto sul VPS

`live/document_writer.py` non è uno strumento del ruolo. Non ha CLI, servizio o ingresso dal Desktop. `apply` consuma una proposta **già approvata** in memoria: non prepara bozze e non decide se ci sia consenso. Il chiamante server fidato è responsabile della validità e della revoca del mandato, della provenienza degli originali e dei testi pubblici (nessun handoff privato), della serializzazione per repository/proposta e del trasporto già circoscritto all'ID privato. Qui non è collegato. Non importare il writer dal ruolo o dall'issuer di lettura.

Oltre al manifest `cf-docs-v1`, il chiamante conserva titolo, corpo, numeri di issue/PR pertinenti e impronta delle letture approvate. `_inventory` confronta l'inventario completo e, per i numeri pertinenti, anche commenti, review e file. L'impronta è SHA-256 del JSON UTF-8 compatto (`ensure_ascii=False`, chiavi ordinate) dei record ordinati definiti in `_inventory`; non è una prova di consenso. Il writer non prende nomi di ramo, operazioni Git o URL dal trasporto. Le sole mutazioni previste sono creazione del ref derivato, commit GraphQL condizionato e apertura della PR su `dev`.

Usare lo **stesso `Attempt`** per il rientro della stessa operazione. È una ricevuta interna in memoria, non un'autorizzazione persistente. Dopo un'interruzione si rilegge prima lo stato remoto. Un ramo senza ricevuta non giustifica altre scritture; una PR aperta identica può essere restituita in sola lettura. Una scrittura incerta non viene ritentata alla cieca. Dopo perdita di stato del processo il chiamante non deve iniziare una nuova operazione per supplire alla ricevuta mancante. Nessun rollback né merge automatico.

**Solo in laboratorio VPS autorizzato**, dalla radice della candidata, con Git e Python 3 già presenti, in un ambiente senza rete, socket del prodotto, home montate o credenziali:

```sh
lab_home=$(mktemp -d) || exit 1
trap 'rm -rf -- "$lab_home"' EXIT
env -i HOME="$lab_home" TMPDIR="$lab_home" PATH=/usr/bin:/bin \
  GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null PYTHONDONTWRITEBYTECODE=1 \
  python3 -m unittest -v checks.test_document_writer
```

Il test usa oggetti Git locali come riferimento indipendente per alberi e byte. Il trasporto di prova intercetta REST e GraphQL in memoria e controlla mutazioni, rientri e letture finali. Non installare il modulo, non concedere grant e non usare un repository di prodotto per questa prova. Un esito positivo attesta il percorso interno sul trasporto di prova, **non** il consenso Desktop né una pubblicazione GitHub.

## Ricezione della bozza dal Desktop (server, non consenso)

`live.pa_document_intake.prepare_review` verifica gli allegati integrali della chat Product Architect, l'identità privata del repository, il commit di `dev`, gli alberi e la concorrenza con sole letture. Sessione, messaggio e mappa allegato→destinazione sono input del chiamante fidato, non poteri concessi al modello. Se il formato degli allegati non conserva i byte o manca un riscontro la proposta si ferma. Non è un archivio condiviso e non estende l'accesso del worker alla home. Una `Review` non è un'autorizzazione. `receive_proposal` richiede anche un riscontro di consegna nella stessa sessione; la registrazione volatile non attiva alcuna pubblicazione. Il collaudo di questo componente non dimostra l'avvio dal Desktop o la creazione della PR.

## Diagnostica isolata sul VPS senza avviare agenti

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
