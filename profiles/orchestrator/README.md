# Orchestrator · dalla revisione al piano

Per la fase attiva vedi [procedura](skills/to-tickets/SKILL.md), [istruzioni di ruolo](SOUL.md) e [contratto](../../docs/26-progettazione-e-piano.md). Il piano resta privato e non eseguibile. Solo su richiesta separata e conferma Desktop, pubblicare le issue e le loro dipendenze secondo [il protocollo](../../docs/27-issue-da-piano.md). Nessuna assegnazione o esecuzione.

## Riferimento storico per le fasi successive (non attive)

[Permessi e ricerca nativa/API](../../docs/09-strumenti-e-permessi.md) · [Catalogo fisso](../../docs/10-cataloghi.md)

Usa `github` solo per issue, verifiche e integrazione previste da `cf-flow`. Ignora flussi generici di correzione, auto-merge o release incompatibili con il ruolo. La consegna finisce su `dev`.

[Profili](../README.md) · [SOUL](SOUL.md) · [Pipeline](../../docs/03-sviluppo-e-integrazione.md) · [Consegne](../../docs/04-passaggi-e-documentazione.md)

**Due procedure di coordinamento e il riferimento GitHub.** Una specifica approvata autorizza il lavoro nel suo perimetro. Il committente non deve scegliere la dimensione delle issue, autorizzare ogni card o ordinare i merge. Auto e Full regolano il dialogo con il Software Architect: non sono due pipeline di produzione.

| Momento | Caricare | Risultato |
|---|---|---|
| Nuovo mandato o variazione approvata | [to-tickets](skills/to-tickets/SKILL.md) con [modello di brief ed esempi](skills/to-tickets/references/AGENT-BRIEF.md) | Feature verificabili, criteri coperti, dipendenze esplicite, issue senza duplicati. |
| Ingresso o ripresa | [cf-flow](skills/cf-flow/SKILL.md) → [ammissione](skills/cf-flow/references/intake.md) | Una card per issue, progetto e contratto PR espliciti. Nessun avvio su base incompleta. |
| CI, review o conflitto | [giri e rientri](skills/cf-flow/references/rounds.md) | Una correzione automatica, poi la persona. Un guasto tecnico non è una bocciatura. |
| PR candidata o merge da riconciliare | [integrazione](skills/cf-flow/references/integration.md) | Selezione di una PR per volta e verifica del merge prima di sbloccare i successori. |

## Esempio: esportazione delle letture

La specifica approvata richiede filtri per periodo, esportazione coerente con la vista e una legenda per le unità. Le sigle seguenti sono illustrative, non issue create.

| Feature | Prova di accettazione | Dipendenza |
|---|---|---|
| A · Filtrare le letture | Una lettura sul confine iniziale compare; una esterna all’intervallo non compare. | Nessuna. |
| B · Esportare i risultati filtrati | Il CSV contiene gli stessi identificativi della vista filtrata e non include righe escluse. | A fornisce il comportamento di filtro. |
| C · Mostrare le unità | La legenda distingue le unità senza cambiare i valori registrati. | Nessuna, se i componenti interessati sono indipendenti. |

A e C possono avanzare insieme. B resta bloccata anche se il Reviewer ha concluso A. L’Orchestrator conferma il merge di A su `dev`, aggiorna la base e solo allora ammette B. Se due notifiche riportano la stessa CI rossa di B, conta un solo esito. Se al giro successivo il Reviewer trova ancora righe fuori periodo, passa il caso alla persona: è la prima review ma il secondo giro della feature.

## Origine e adattamenti

- [Matt Pocock · to-tickets](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/to-tickets/SKILL.md) e [triage · AGENT-BRIEF](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/triage/AGENT-BRIEF.md), revisione `8497ce434abe59d36dc159ef47d46b4f84912c4f`, [MIT](skills/to-tickets/LICENSE). Manteniamo taglio verticale, dipendenze, espansione e successiva rimozione dei vecchi contratti, brief comportamentale ed esempi. Sostituiamo il voto obbligatorio per ogni piano con verifica autonoma entro il mandato. Niente etichetta che avvia implicitamente la produzione, branch collettivo o seconda copia del brief.
- `cf-flow` è la parte specifica della factory. Il modello di [Agent Orchestrator](https://github.com/OrchestratorInc/agent-orchestrator/blob/c0718eb8e8c644b2bb1bb02851b5af07d26a6a4f/README.md) ispira il ritorno delle correzioni a chi possiede il lavoro. Non ne installiamo lo scheduler. Usiamo [Kanban Hermes v1.0.0](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/website/docs/user-guide/features/kanban.md), [creazione e transizioni](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/kanban_db.py), [verifica PR](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/kanban_pr_acceptance.py) e gli strumenti GitHub autorizzati.
- Non caricare `implement-spec` (prevede implementazione e branch di integrazione comune), `triage` completo o procedure di rilascio. Le due procedure locali devono essere disponibili insieme: `to-tickets` richiama la procedura di ingresso di `cf-flow`. L’operatività richiede separatamente accesso autorizzato al Kanban di progetto e a GitHub.

## Prima di attivare il profilo

Le istruzioni non costituiscono un servizio di sincronizzazione. Verificare su un progetto di prova chi risveglia l’Orchestrator, come si serializzano le scritture, dove sono persistiti gli esiti e come si impedisce l’avvio anticipato della review o del Coder. In particolare un `request_changes` nativo può restituire la card al Coder prima della riconciliazione: il giro deve essere già leggibile nella consegna. L’Assistant non sostituisce queste garanzie.

Prove di accettazione: rigiocare una consegna interrotta dopo la pubblicazione dell’issue; verificare che una card conclusa senza merge non sblocchi il codice dipendente; scartare un verdetto su SHA superato; recuperare un merge già avvenuto senza ripeterlo; distinguere un timeout dal fallimento di un test; verificare il secondo esito negativo su una card correttiva. [Scenari della factory](../../docs/06-verifiche.md).
