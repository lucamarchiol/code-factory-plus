# Fase 3 · Hermes Kanban e GitHub

**Pacchetto dichiarativo per il laboratorio, non attivo.** [Criteri di accettazione](../docs/SPEC.md). Nessun nuovo programma della Factory. Le skill non concedono permessi. I profili di pianificazione e del pilota non autorizzano questo ciclo: non caricare queste skill nei profili in esercizio. La migrazione delle policy richiede un intervento autorizzato separato. Non sovrapporre i due flussi.

| Destinazione futura | Skill opzionale | Responsabilità |
|---|---|---|
| `software-architect` | [cf-trace](software-architect/skills/cf-trace/SKILL.md) | Dal comportamento alla revisione e ai requisiti |
| `orchestrator` | [cf-delivery](orchestrator/skills/cf-delivery/SKILL.md) | Mandato, dispatch, verifica e integrazione su dev |
| `coder` | [cf-issue](coder/skills/cf-issue/SKILL.md) | Una sessione per issue, tre specialisti Codex CLI in container distinti, PR |

## Prova locale senza avviare agenti

Usare solo una home Hermes usa e getta, senza gateway, chiavi o credenziali ereditate. Isolare anche HOME e HERMES_KANBAN_HOME; verificare `hermes config path` e percorso DB prima delle prove. Niente login necessario. Non applicare questi comandi a un profilo attivo.

1. [common.yaml](common.yaml) e [dispatcher.yaml](dispatcher.yaml) sono frammenti di riferimento per i profili e per il solo gateway responsabile, non file caricati automaticamente. In una home di laboratorio impostare ogni valore con `hermes config set` per chiave puntata, esempio `hermes config set kanban.dispatch_profiles '["coder"]'`. Rileggere con `hermes config get kanban.dispatch_profiles`. Verificare anche i tipi. Lasciare `kanban.dispatch_in_gateway` falso. Nessuna seconda istanza del dispatcher.
2. In laboratorio puntare `skills.external_dirs` a una sola directory assoluta verificata per volta, es. `hermes config set skills.external_dirs '["/PERCORSO/RELEASE/native/coder/skills"]'`. Aprire ogni skill con il lettore nativo `skill_view`: solo quella attesa deve risultare visibile tra le tre. In esercizio i percorsi devono appartenere a una release approvata, in sola lettura, fuori dal prodotto. Verificare assenza di copie omonime. Non importare l'intero albero.
3. Con `hermes kanban boards create cf-1001` creare una board sintetica. Ripetere la creazione della stessa card con la stessa chiave, verificare un solo ID, stato e contratto con `hermes kanban --board cf-1001 show ID --json`. Su un'altra board la stessa ricerca non deve trovare la card.

```sh
hermes kanban --board cf-1001 create 'Issue sintetica' --assignee coder --workspace scratch --initial-status blocked --idempotency-key cf:1001:1002 --skill cf-issue --completion-contract example/fixture --json
hermes kanban --board cf-1001 dispatch --dry-run --json
```

4. Nessun avvio atteso. In una prova separata, usare un profilo di laboratorio `coder` senza credenziali, due card indipendenti in A e una pronta in B. Con due claim manuali in A, la simulazione in B deve escludere la terza; bloccare una card di A e verificare che la simulazione in B la ammetta. Controllare che un secondo claim della stessa card fallisca e che due cloni Git `--no-local` non condividano riferimenti. Bloccare tutte le card sintetiche a fine prova. Un claim manuale non prova l'esecuzione di un agente.

## Condizioni per il collaudo operativo

Prima di abilitare l'esecuzione servono prove sul bersaglio. I frammenti **non** configurano da soli questi confini:

- Mandato del titolare e pausa aggiornati e verificabili anche dopo riavvio, dal canale Desktop autorizzato. Provare revoca, nuova sessione, doppia conferma, evento perso e duplicato. Nessun recupero automatico se la fonte non è verificabile. Verificare sottoscrizione e consegna reale `wake`; la sola registrazione non basta. `reconcile_orphans` riguarda i processi, non certifica la riconciliazione GitHub.
- GitHub CLI con `gh api --paginate --slurp`, identità di servizio separate e circoscritte, protezioni e CI richieste sul ramo del prodotto. Provare rifiuto di scritture fuori perimetro e di una PR con destinazione cambiata. Il contratto PR nativo controlla la consegna, non sostituisce le verifiche di integrazione. Non disabilitare i controlli in caso di rifiuto unattended.
- Verificare isolamento anche da shell del Coder: due progetti, home e credenziali non condivise, nessun accesso amministrativo, nessuna memoria incrociata o installazione autonoma. Una board, `scratch` e memoria disabilitata non sono un sandbox. Provare separatamente Docker e Codex CLI con identità dedicata, senza accesso del codice del prodotto all'autenticazione. Nessun accesso al socket privilegiato dell'host.
- Laboratorio privato autorizzato: dimostrare sviluppo completo su due progetti eterogenei, review negativa, pausa, quota, ripartenza, avanzamento della base, CI, merge, chiusura, sblocco successore e ricostruzione dalla versione distribuita. Associare prove e limiti alla revisione nella PR. Non usare il repository della Factory come prodotto di prova.

## Rientro

Nessun servizio da disinstallare per questa candidata. Conservare la release precedente. Prima di ogni attivazione autorizzata preservare configurazione e sorgenti verificati; per il rientro fermare nuove ammissioni, attendere i writer, riconciliare gli effetti GitHub e ripristinare insieme configurazione e release precedenti. Verificare un unico responsabile per progetto e nessun replay.
