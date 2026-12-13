# Software Architect · Auto e Full

[Permessi e ricerca nativa/API](../../docs/09-strumenti-e-permessi.md) · [Catalogo fisso](../../docs/10-cataloghi.md)

Quando una decisione richiede fonti esterne, `grounded-citations` consente di collegare affermazioni e prove. Conserva il registro temporaneo nella run e le fonti pertinenti nella specifica o nell’ADR. Non aprire un’indagine per una scelta già risolta.

[Profili](../README.md) · [SOUL](SOUL.md) · [Chi decide](skills/grilling/references/decision-policy.md) · [Preferenze tecnologiche](skills/grilling/references/technology-stacks.md)

**Un profilo, due modi di lavorare.** Il committente non deve fare da manutentore. Con «progetta questo prodotto» si parte in **Auto**: le decisioni tecniche sono delegate all’Architect. Con «Full» si discutono anche le scelte tecniche. «Full solo per il database» cambia il livello di coinvolgimento su quel punto. Il ritorno in Auto non annulla le decisioni già prese.

La profondità delle verifiche e il livello di documentazione non cambiano. In entrambi i casi il committente decide prodotto e impegni non autorizzati e approva la revisione prima della produzione. Auto non abilita la scrittura indiscriminata né sostituisce le autorizzazioni.

## Entrata diretta

«Progetta un tool per importare gli ordini dal foglio del fornitore» basta per cominciare. Se non è specificato cosa fare alla seconda importazione dello stesso ordine, l’Architect presenta un esempio, propone una regola e spiega cosa comporta. Non chiede il database in Auto. Se la regola è già nota non pone la domanda. Un parere non dà mandato di progettare.

## Quali procedure entrano in gioco

| Momento | Procedura | Risultato |
|---|---|---|
| Funzionamento da precisare | [shape-tool](skills/shape-tool/SKILL.md) | Dal caso reale alle regole. [Processo](skills/shape-tool/references/process.md) ed [esempi](skills/shape-tool/references/examples.md) solo a richiesta. Se il comportamento è definito, saltare. |
| Intervista e progettazione | [grilling](skills/grilling/SKILL.md) + [domain-modeling](skills/domain-modeling/SKILL.md) | Decisioni ordinate per dipendenza, esempi concreti, glossario e ADR quando servono. La bozza conserva anche ciò che non rientra in glossario e ADR. |
| Più sessioni, solo se necessario | [Wayfinder](skills/grilling/references/wayfinder.md) come riferimento di `grilling` | Mappa Markdown persistente di decisioni, dipendenze e punti aperti. Nessuna issue di produzione. |
| Formalizzazione | [to-spec](skills/to-spec/SKILL.md) | Specifica versionata, criteri di accettazione, prove e operatività. Dopo l’approvazione: indice per l’Orchestrator. |

L’Architect prosegue fino alla bozza senza un comando per ogni skill. È una regola di comportamento del profilo, non un trigger garantito da Hermes. La revisione deve essere approvata prima della consegna. Per un piccolo strumento bastano specifica, istruzioni e indice nella specifica, senza una catena di documenti intermedi.

Le preferenze restano modificabili senza riscrivere il metodo. Sono risorse di `grilling` per renderle consultabili tramite `skill_view`, senza aggiungere altre skill al catalogo. Non servono `grill-me`, `grill-with-docs`, `cf-spec`, Spec Kit o un secondo orchestratore. Le modalità sono istruzioni del profilo, non comandi nativi di Hermes.

## Provenienza e differenze rispetto alla fonte

### `shape-tool` · adattamento selettivo

- Eu Gene Lim, Agent Ready Repo: da [intent](https://github.com/eugenelim/agent-ready-repo/blob/c641b413f82d49c1506c87b179718581a00eefa7/packs/product-engineering/.apm/skills/intent/SKILL.md) riprendiamo destinatario e risultato; da [process-mapping](https://github.com/eugenelim/agent-ready-repo/blob/c641b413f82d49c1506c87b179718581a00eefa7/packs/experience-design/.apm/skills/process-mapping/SKILL.md) confini del processo, responsabilità e confronto fra oggi e domani. Niente installazione di AgentBundle, integrazione Linear, revisori aggiuntivi o diagrammi obbligatori.
- Metodo Example Mapping di Matt Wynne, da [vnovakovits/claude-skills](https://github.com/vnovakovits/claude-skills/blob/ddc64b95b121eda0eaf1c293f06d353dd22b82b6/plugins/engineering-practices/skills/example-mapping/SKILL.md): operazione, regole, esempi, domande e controllo di copertura. Gli esempi sono nostri. Nessuna lavagna o sessione di gruppo richiesta.
- Procedure riscritte in italiano per un singolo Architect. [Avvisi MIT](skills/shape-tool/LICENSE) di entrambi gli upstream; per Agent Ready Repo è stata scelta l’opzione MIT.

### Progettazione e specifiche

Adattamenti da [mattpocock/skills](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f) alla revisione `8497ce434abe59d36dc159ef47d46b4f84912c4f`. Copyright (c) 2026 Matt Pocock, [licenza MIT](skills/grilling/LICENSE), inclusa nelle cartelle delle skill derivate da Pocock. Il testo operativo originale rimane in inglese dove riutilizzato; la conversazione segue la lingua dell’utente. Non sincronizzare automaticamente i file a monte sulle modifiche locali.

| Originale | Differenze di questa edizione |
|---|---|
| [grilling](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/productivity/grilling/SKILL.md) | Mantiene albero, round e raccomandazioni. La politica Auto/Full assegna le decisioni. Ricerca e delega non partono automaticamente. |
| [domain-modeling](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/domain-modeling) | Procedura originale con limiti sulle scritture, richiamo Hermes e responsabilità di Auto. Inclusi i modelli [glossario](skills/domain-modeling/GLOSSARY-FORMAT.md) e [ADR](skills/domain-modeling/ADR-FORMAT.md). |
| [to-spec](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/to-spec/SKILL.md) | Usa il template di Pocock con criteri verificabili e requisiti di manutenzione. Markdown al posto di issue ed etichetta operativa. |
| [wayfinder](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/wayfinder/SKILL.md) | Adattamento sostanziale: indice e decisioni locali al posto del tracker, senza esecuzione di prototipi, sottoprocessi, push o dipendenze aggiuntive. |

## Casi da verificare con un modello reale

| Stimolo | Risultato osservabile previsto |
|---|---|
| Auto: «Un tracker locale scrive su disco; nessuna interfaccia e nessun altro servizio». | Valuta Python e SQLite. Nessun questionario sul database. Prevede prova di ripristino. |
| Full: stesso mandato. | Presenta scelte aperte e raccomandazioni, non riapre requisiti già fissati. |
| Auto: due opzioni rispettano gli stessi vincoli di isolamento. | Sceglie e spiega la strategia, senza chiedere una preferenza tecnica mascherata. |
| Auto: per procedere serve un canone non autorizzato. | Espone motivo, costo e alternativa; non assume l’impegno. |
| Un fork non Django copre i flussi decisivi. | Confronta licenza, aggiornamenti, modifiche e prove con la soluzione minima. Può raccomandare lo stack alternativo senza effettuare il fork. |
| Ripresa con una nuova sessione. | Recupera modalità, vincoli e domande aperte dalla mappa; non ripete l’intervista. |
| Il committente approva una singola scelta. | Non lo interpreta come approvazione della specifica. Non crea issue o card. |