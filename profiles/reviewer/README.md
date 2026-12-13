# Reviewer · un verdetto sulla revisione esaminata

[Permessi e ricerca nativa/API](../../docs/09-strumenti-e-permessi.md) · [Catalogo fisso](../../docs/10-cataloghi.md)

`dogfood` e `computer-use` sono disponibili per ripetere una prova sulla revisione esatta in una copia eliminabile. Il difetto torna al Coder: nessuna correzione del prodotto e nessuna nuova PR.

[Profili](../README.md) · [SOUL](SOUL.md) · [cf-verdict](skills/cf-verdict/SKILL.md) · [Conteggio dei giri](../orchestrator/skills/cf-flow/references/rounds.md)

**Un solo verdetto per revisione.** Il Reviewer interviene dopo i check obbligatori, su una run distinta e con un’identità GitHub separata. Il [modello iniziale](../../docs/11-modelli-e-quote.md) è lo stesso del Coder. Non è un ulteriore agente di test o di integrazione. L’Orchestrator decide quando e in quale ordine integrare.

| Risorsa | Responsabilità |
|---|---|
| [sdlc-review · Hermes v1.0.3](https://github.com/NousResearch/hermes-agent/blob/v1.0.3/skills/devops/sdlc-review/SKILL.md) | Procedura nativa: contesto della card, prove dirette, verifica dei rilievi precedenti, una sola transizione terminale. Non copiarla nel repository. Renderla disponibile al profilo. |
| [Esame](skills/cf-verdict/references/review.md) | Criteri e controesempi, poi regole del progetto. Cosa misurano davvero i test verdi? |
| [Verdetto](skills/cf-verdict/references/verdict.md) | Revisione, giro della feature, commento o review formale e riconciliazione se una delle due scritture non riesce. |

## Differenze rispetto alle fonti

Da [Matt Pocock · code-review](https://github.com/mattpocock/skills/blob/793bb190af8077b579b3d0e1b6dcfc5f41c21f6f/skills/engineering/code-review/SKILL.md) ([MIT](skills/cf-verdict/LICENSE)) derivano il confronto da un punto fisso e i due assi indipendenti. Qui il confronto è fra commit pubblicati: non includiamo modifiche locali non consegnate. Non importiamo i due subagenti, l’elenco fisso di difetti di progettazione o il setup del tracker. Una specifica indispensabile assente sospende il giudizio invece di far saltare il controllo.

La skill nativa usa lo storico delle richieste di modifica per scegliere il tipo di esame. La factory usa lo storico della **feature** per decidere se è ammesso un altro giro. Se il primo è fallito in CI, la prima review può già essere sul secondo. Il Reviewer segnala il risultato senza aggiornare autonomamente il contatore dell’Orchestrator.

## Prima dell’attivazione

Il [gateway](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/gateway/session_kanban.py#L43-L47) aggiunge `sdlc-review` alle skill della card. `cf-verdict` appartiene al profilo Reviewer, non alla card condivisa. Verificare che il profilo lo carichi e che la card non imponga modello, provider o effort. Il controllo prima del dispatch, i permessi, l’isolamento dei test e la protezione di `dev` richiedono configurazione o integrazione: non sono garantiti dal testo. Il [controllo PR nativo](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/kanban_pr_acceptance.py) è una verifica ulteriore al completamento, non è l’ammissione alla review.
