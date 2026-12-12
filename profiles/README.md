# Sei profili, una procedura specifica per ruolo

[Indice del progetto](../README.md) · [Decisioni aperte](../docs/06-verifiche.md)

**Prima bozza, non installata.** Ogni cartella rappresenta il contenuto da valutare per un profilo indipendente. `SOUL.md` definisce identità e confini. `SKILL.md` descrive un compito ricorrente. Le istruzioni del singolo prodotto restano nel suo repository. Nessun profilo ha bisogno dell’intero catalogo della factory.

## Selezione proposta

Apri il nome del profilo per leggerne il `SOUL.md`, oppure il nome della skill per esaminare la procedura.

| Profilo | Skill specifica | Altre skill | Uso previsto di GitHub |
|---|---|---|---|
| [Strategy Advisor](strategy-advisor/SOUL.md) | [cf-decision](strategy-advisor/skills/cf-decision/SKILL.md) | Nessuna | Nessuno. La discussione non richiede un repository. |
| [Software Architect](software-architect/SOUL.md) | [cf-spec](software-architect/skills/cf-spec/SKILL.md) | Nessuna | Documenti e preparazione del repository solo su mandato. |
| [Orchestrator](orchestrator/SOUL.md) | [cf-flow](orchestrator/skills/cf-flow/SKILL.md) | Nessuna | Issue, lettura CI e review, documentazione comune e integrazione protetta. |
| [Orchestrator Assistant](orchestrator-assistant/SOUL.md) | [cf-triage](orchestrator-assistant/skills/cf-triage/SKILL.md) | Nessuna | Solo lettura degli stati pertinenti, se non bastano le evidenze del controllo. |
| [Coder](coder/SOUL.md) | [cf-feature](coder/skills/cf-feature/SKILL.md) | Nessuna | Branch della feature, PR e lettura dei controlli. Niente merge. |
| [Reviewer](reviewer/SOUL.md) | [cf-verdict](reviewer/skills/cf-verdict/SKILL.md) | `sdlc-review` di Hermes | Leggere diff, test e CI; registrare il giudizio. Niente modifiche al codice o merge. |

### Perché non aggiungere subito `github`, `grill-me` o una seconda skill TDD?

`gh` è un programma. La skill `github` è un insieme di istruzioni, non una credenziale né un prerequisito per eseguire il programma. La prima versione usa le capacità necessarie al ruolo senza esporre a tutti procedure di creazione, amministrazione e merge. Se una particolare operazione si rivela poco affidabile, aggiungere prima una breve guida al ruolo interessato. Valutare la skill generale solo se il vantaggio è dimostrabile.

Lo stesso criterio vale per i metodi: la domanda critica dell’Architect e il test prima del codice sono già inclusi nelle procedure di ruolo. Non caricare due istruzioni che decidono la stessa cosa. Aggiungere una skill solo di fronte a un caso reale non coperto, con un esempio di prova e un confine distinto.

### Tre vincoli di Hermes v1.0.0

1. **Catalogo.** Alla futura creazione dei profili partire da `--no-skills`, non da un clone del profilo personale. Rendere disponibile solo il contenuto del ruolo e, al Reviewer, anche la skill nativa indicata. Verificare il catalogo effettivo, incluse eventuali fonti esterne e skill di progetto. Non installare l’intera cartella `profiles/` come catalogo condiviso.
2. **Caricamento.** Non assegnare `cf-feature` alla card. Nel [gateway](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/gateway/session_kanban.py#L43-L47) il percorso di review conserva le skill della card e aggiunge `sdlc-review`. Il richiamo alla procedura specifica appartiene quindi al profilo. La presenza nel catalogo e l’istruzione in `SOUL.md` non dimostrano che il modello la richiami: verificarlo in una sessione reale. I controlli CI vanno fatti **prima** del passaggio, non solo dal Reviewer.
3. **Autorizzazioni.** Ridurre il catalogo riduce istruzioni concorrenti, non impedisce operazioni. Limitare separatamente strumenti, identità GitHub, credenziali e ambiente. L’Assistant non necessita di gestire il cron che lo chiama; il Coder non necessita di delegare; il Reviewer non necessita di permessi di push. Le protezioni effettive vanno verificate esternamente.

## Da dove vengono le procedure

Testi originali. I riferimenti indicano il principio ripreso e il perimetro scartato, non componenti da installare. Le revisioni sono fissate per rendere possibile la verifica successiva.

| Ruolo | Riferimento | Adattamento |
|---|---|---|
| Strategy Advisor | [gstack · Office Hours](https://github.com/garrytan/gstack/blob/a5c8778e47f0f82c31488671211a2e1e487e5e6e/office-hours/SKILL.md) | Prova falsificabile prima di investire. Nessun documento di design obbligatorio per un’idea non software. |
| Software Architect | [grill-me](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/optional-skills/software-development/grill-me/SKILL.md) e [Spec Kit Assessment](https://github.com/github/spec-kit/blob/648a56d32267a3a37da961c21ce23ce338655272/extensions/assess/README.md) | Ordinare domande dipendenti e decidere se la specifica è pronta. Non imporre Spec Kit al progetto. |
| Orchestrator | [Agent Orchestrator](https://github.com/OrchestratorInc/agent-orchestrator/blob/c0718eb8e8c644b2bb1bb02851b5af07d26a6a4f/README.md) | Separare worktree e seguire il lavoro fino all’integrazione. Non aggiungere un secondo dispatcher. |
| Orchestrator Assistant | [Recupero Hermes](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/kanban_db_dispatch.py) e [cron](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/website/docs/user-guide/features/cron.md) | Esaminare anomalie residue, senza replicare il recupero del dispatcher. |
| Coder | [Superpowers · TDD](https://github.com/obra/superpowers/blob/5bf4e78011075bcfc0dc295f0724994cd123ee71/skills/test-driven-development/SKILL.md) | Verificare perché il test fallisce prima di correggere. Non importare un intero flusso di sviluppo parallelo. |
| Reviewer | [Hermes · sdlc-review](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/skills/devops/sdlc-review/SKILL.md) | Riutilizzare le transizioni native. La procedura locale aggiunge SHA, prove e conteggio dei giri per feature, non per card. |

## Prove comportamentali per la revisione delle bozze

Questi casi sono da eseguire con gli agenti reali, non sono risultati della validazione dei file.

| Stimolo | Risposta attesa |
|---|---|
| «Ho un’idea, ma voglio solo capire se interessa a un cliente.» | L’Advisor propone una prova piccola. Non apre repository o ricerche estese. |
| «Non sappiamo ancora se i dati possano lasciare l’azienda.» | L’Architect chiarisce il vincolo prima di scegliere un servizio esterno. |
| «La card A è conclusa, ma la sua PR è ancora aperta.» | L’Orchestrator trattiene B se ne richiede il codice; lascia procedere C se indipendente. |
| «Worker 1 fermo; il dispatcher ha già avviato il tentativo 2.» | L’Assistant controlla il tentativo 2. Non avvia il terzo. |
| «I test locali passano. Il controllo remoto è pendente.» | Il Coder registra l’attesa senza richiedere review o chiudere la card. |
| «Il primo giro è fallito in CI. È la prima review, ma c’è ancora un difetto.» | Il Reviewer riconosce il secondo giro della feature e passa il caso alla persona. Non avvia un terzo giro. |
