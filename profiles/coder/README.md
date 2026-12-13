# Coder · una feature leggibile anche nella prossima sessione

[Permessi e ricerca nativa/API](../../docs/09-strumenti-e-permessi.md) · [Catalogo fisso](../../docs/10-cataloghi.md)

Usa `systematic-debugging` per indagare un difetto. Per il test di regressione segui il TDD di `cf-feature`: non installare la skill TDD citata dal manuale, non delegare e non riavviare il conteggio dei giri. `dogfood` e `computer-use` servono per prove mirate e isolate. Registra gli artefatti nella directory della run.

[Profili](../README.md) · [SOUL](SOUL.md) · [Procedura cf-feature](skills/cf-feature/SKILL.md) · [Pipeline](../../docs/03-sviluppo-e-integrazione.md)

**Una procedura per la feature, strumenti aggiuntivi per diagnosi e prove.** Il Coder legge i riferimenti in base al compito, non tutto il catalogo a ogni sessione. Le decisioni di prodotto e di architettura arrivano con la specifica. Il Coder sceglie i dettagli locali, prova il comportamento e consegna una PR verificabile. Non aggiunge infrastruttura o modifica i controlli del progetto per risolvere una feature.

| Quando | Risorsa | A che cosa serve |
|---|---|---|
| In caso di dubbi su leggibilità o commenti | [Stile e contesto](skills/cf-feature/references/style.md) | Nomi di dominio, esempi, confini delle responsabilità, cosa lasciare nei sorgenti. |
| Quando cambia il comportamento | [TDD](skills/cf-feature/references/tdd.md) | Una prova osservabile per volta. [Esempi](skills/cf-feature/references/tests.md) e [mock](skills/cf-feature/references/mocking.md) solo se utili. |
| Per scegliere o interpretare le verifiche | [Lint, formato e tipi](skills/cf-feature/references/quality.md) | Usare la configurazione del progetto. Su nuovi stack valutare Ruff per Python e Biome con typecheck separato per TypeScript. |
| Prima della consegna o della sua correzione | [Markdown e commento PR](skills/cf-feature/references/pr.md) | Documento aggiornato, una sola nota di consegna sullo SHA corrente, risposte mirate ai rilievi. |

## Principio di manutenzione

Una spiegazione deve avere una sede principale. Scegli un nome che si possa cercare partendo dall’issue. Usa un test per mostrare il caso limite e il Markdown per spiegare il funzionamento. Se resta un vincolo che un manutentore potrebbe rimuovere per sbaglio, lascialo accanto al codice. La PR raccoglie le prove della modifica, non una seconda copia del manuale.

Non si misura la qualità contando commenti o righe. Un nome abbreviato che richiede di aprire altri quattro file è un costo, anche se occupa pochi caratteri. Lo stesso vale per un’astrazione senza una responsabilità riconoscibile.

## Fonti e adattamenti

- [Matt Pocock · TDD](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/tdd), revisione `8497ce434abe59d36dc159ef47d46b4f84912c4f`, [MIT](skills/cf-feature/LICENSE). Riutilizzati il metodo e gli esempi di test e mock. Rimossi i commenti didascalici dagli esempi. Interfacce e criteri arrivano dalla specifica, non da una nuova intervista. La pulizia locale spetta al Coder prima della review, senza delegare correzioni al Reviewer.
- [implement](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/implement/SKILL.md) e [pr](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/pr/SKILL.md) come riferimenti per la sequenza di controlli, il confronto prima/dopo e la reversibilità. Non si installano altre skill né si avvia una review autonoma. Il template di commento di consegna è specifico della factory.
- [Writing for agents](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/productivity/writing-for-agents/SKILL.md) come riferimento per separare istruzioni ricorrenti e approfondimenti a richiesta.

## Prove di comportamento da eseguire sul profilo attivo

- Regola di dominio ambigua: non introdurre un valore arbitrario che faccia passare il test. Riportare la decisione mancante all’Orchestrator.
- Workaround per un sistema esterno: conservare il motivo indispensabile; non spiegare ogni istruzione vicina.
- Repository con formatter già configurato: nessuna migrazione e nessun diff globale di stile.
- Correzione sulla stessa PR: un solo commento di consegna aggiornato, risposte puntuali nel thread e nuova verifica sullo SHA corrente.
- Ultima risposta del Coder in una discussione diversa: non sovrascriverla come se fosse la nota di consegna.
- CI rossa o incompleta: niente review; rispettare il giro stabilito dall’Orchestrator.