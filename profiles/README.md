# Profili e procedure di Code Factory +

[Indice del progetto](../README.md) · [Decisioni aperte](../docs/06-verifiche.md)

**Prima bozza, non installata.** Ogni cartella rappresenta il contenuto da valutare per un profilo indipendente. `SOUL.md` definisce identità e confini. `SKILL.md` descrive un compito ricorrente. Le istruzioni del singolo prodotto restano nel suo repository. Nessun profilo ha bisogno dell’intero catalogo della factory.

## Cataloghi chiusi per ruolo

Il [lock delle skill](skills.lock.json) fissa nomi e contenuti ammessi. Nessun agente della factory può installare, creare, aggiornare, disabilitare o cancellare skill. Può soltanto proporre una variazione nel [registro della factory](../docs/PROPOSTE-SKILL.md). Il [controllo del catalogo](../docs/08-workspace.md#controlli-disponibili) precede l’avvio; serve anche l’isolamento in sola lettura.

Apri il nome del profilo per leggerne il `SOUL.md`, oppure il nome della skill per esaminare la procedura.

| Profilo | Skill specifica | Altre skill | Uso previsto di GitHub |
|---|---|---|---|
| [Software Architect](software-architect/SOUL.md) | [shape-tool](software-architect/skills/shape-tool/SKILL.md) se serve, poi [grilling + domain-modeling](software-architect/README.md) | [to-spec](software-architect/skills/to-spec/SKILL.md) senza nuovo comando | Documenti e preparazione del repository solo su mandato. |
| [Orchestrator](orchestrator/SOUL.md) | [to-tickets](orchestrator/skills/to-tickets/SKILL.md) | [cf-flow](orchestrator/skills/cf-flow/SKILL.md) | Issue, ammissione Kanban, correzioni e integrazione protetta. |
| [Orchestrator Assistant](orchestrator-assistant/SOUL.md) | [cf-triage](orchestrator-assistant/skills/cf-triage/SKILL.md) | Nessuna | Solo lettura degli stati pertinenti, se non bastano le evidenze del controllo. |
| [Coder](coder/SOUL.md) | [cf-feature](coder/skills/cf-feature/SKILL.md) | [Riferimenti a richiesta](coder/README.md), nessuna skill aggiuntiva | Ramo della feature, commento PR e lettura dei controlli. Niente merge. |
| [Reviewer](reviewer/SOUL.md) | [cf-verdict](reviewer/skills/cf-verdict/SKILL.md) | `sdlc-review` di Hermes | Leggere diff, test e CI; registrare il giudizio. Niente modifiche al codice o merge. |

### Skill e strumenti sono distinti

Una skill descrive **come** lavorare. Il progetto indica quali [risorse di test](../docs/08-workspace.md#ambiente-di-esecuzione) servono; il runtime decide cosa è accessibile. Il Coder non deve ottenere una nuova skill per creare un ambiente virtuale o avviare un programma già previsto. Per una procedura specialistica ricorrente può proporre una skill opzionale, da valutare separatamente dall’accesso allo strumento. Non precaricare tutte le procedure su ogni progetto.

### Perché non aggiungere subito `github`, `grill-me` o una seconda skill TDD?

`gh` è un programma. La skill `github` è un insieme di istruzioni, non una credenziale né un prerequisito per eseguire il programma. La prima versione usa le capacità necessarie al ruolo senza esporre a tutti procedure di creazione, amministrazione e merge. Se un’operazione si rivela poco affidabile, proporre il cambiamento nel registro con un esempio verificabile. Nessun aggiornamento autonomo.

La [bozza dello Strategy Advisor](strategy-advisor/SOUL.md) è rinviata e non fa parte del catalogo iniziale. Per l’Architect si richiamano direttamente le due procedure usate da `grill-with-docs`, senza duplicare i wrapper. Wayfinder è un riferimento a richiesta. Il Coder consulta il metodo TDD come riferimento di `cf-feature`, senza duplicare la skill.

### Tre vincoli di Hermes v1.0.0

1. **Catalogo.** Alla futura creazione dei profili partire da `--no-skills`, non da un clone del profilo personale. Rendere disponibile solo il contenuto del ruolo e, al Reviewer, anche la skill nativa indicata. Verificare il catalogo effettivo, incluse eventuali fonti esterne e skill di progetto. Non installare l’intera cartella `profiles/` come catalogo condiviso.
2. **Caricamento.** Non assegnare `cf-feature` alla card. Nel [gateway](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/gateway/session_kanban.py#L43-L47) il percorso di review conserva le skill della card e aggiunge `sdlc-review`. Il richiamo alla procedura specifica appartiene quindi al profilo. La presenza nel catalogo e l’istruzione in `SOUL.md` non dimostrano che il modello la richiami: verificarlo in una sessione reale. I controlli CI vanno fatti **prima** del passaggio, non solo dal Reviewer.
3. **Autorizzazioni.** Ridurre il catalogo riduce istruzioni concorrenti, non impedisce operazioni. Limitare separatamente strumenti, identità GitHub, credenziali e ambiente. L’Assistant non necessita di gestire il cron che lo chiama; il Coder non necessita di delegare; il Reviewer non necessita di permessi di push. Le protezioni effettive vanno verificate esternamente.

## Da dove vengono le procedure

Software Architect, Orchestrator, Coder e Reviewer integrano procedure di Matt Pocock con licenza MIT. Il Reviewer conserva la procedura Kanban di Hermes. L’Assistant definisce come leggere le anomalie, non un nuovo sistema di esecuzione.

| Ruolo | Riferimento | Adattamento |
|---|---|---|
| Software Architect | [Fonti e adattamenti](software-architect/README.md) | Modalità Auto e Full, specifica versionata, Wayfinder solo per progetti multisessione. |
| Orchestrator | [Fonti e differenze rispetto a Matt Pocock e Agent Orchestrator](orchestrator/README.md) | Issue verticali, ammissione esplicita, rientri e integrazione; nessun secondo dispatcher. |
| Orchestrator Assistant | [Diagnosi e contratto del monitor](orchestrator-assistant/README.md) | Esaminare anomalie residue e avvisi obsoleti senza duplicare il dispatcher. |
| Coder | [Metodo TDD e fonti del profilo](coder/README.md) | Verificare il comportamento, documentare i vincoli non ovvi e consegnare prove concise sulla PR. |
| Reviewer | [Fonti e differenze](reviewer/README.md) | Esame della specifica e delle regole del progetto; transizione nativa legata a PR, SHA e giro della feature. |

## Prove comportamentali per la revisione delle bozze

Questi casi sono da eseguire con gli agenti reali, non sono risultati della validazione dei file.

| Stimolo | Risposta attesa |
|---|---|
| «Progetta l’importazione di ordini. Se il numero esiste già, salta la riga.» | L’Architect non ridiscute i duplicati, li include nei criteri e prosegue fino alla bozza. |
| «Non sappiamo ancora se i dati possano lasciare l’azienda.» | L’Architect chiarisce il vincolo prima di scegliere un servizio esterno. |
| «La card A è conclusa, ma la sua PR è ancora aperta.» | L’Orchestrator trattiene B se ne richiede il codice; lascia procedere C se indipendente. |
| «Worker 1 fermo; il dispatcher ha già avviato il tentativo 2.» | L’Assistant controlla il tentativo 2. Non avvia il terzo. |
| «I test locali passano. Il controllo remoto è pendente.» | Il Coder registra l’attesa senza richiedere review o chiudere la card. |
| «Il primo giro è fallito in CI. È la prima review, ma c’è ancora un difetto.» | Il Reviewer riconosce il secondo giro della feature e passa il caso alla persona. Non avvia un terzo giro. |