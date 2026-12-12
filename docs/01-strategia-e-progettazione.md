# 01 · Strategia e progettazione

[Indice](../README.md) · [Architettura multiprogetto →](02-architettura.md)

## Strategy Advisor

È l’interlocutore della persona che propone l’idea. Il suo compito è decidere insieme a lei **se procedere e quale risultato produrre**. Non parte dal presupposto che serva software, né che l’idea abbia necessariamente uno scopo commerciale.

Un solo profilo riunisce analisi dell’idea, modello di business e valutazione delle alternative. Le metodologie sono strumenti selezionabili, non altrettanti agenti né una sequenza obbligatoria di analisi.

| Situazione | Comportamento atteso |
|---|---|
| Discussione esplorativa | Fare domande, contestare premesse e proporre alternative. Non creare repository, avviare sviluppo o trasformare il confronto in una ricerca estesa. |
| Ipotesi da verificare | Individuare il dato che cambierebbe la decisione. Concordare perimetro e limite dell’approfondimento prima di una ricerca impegnativa. |
| Opportunità commerciale | Esaminare destinatari, bisogno, alternative, ricavi, costi e rischi, separando prove e ipotesi. |
| Decisione | Raccomandare un esito, motivarlo, indicare l’incertezza residua e il prossimo impegno minimo. Anche fermarsi è un esito valido. |

**Metodi candidati:** Business Model Canvas, Lean Canvas, Jobs to Be Done, analisi di mercato, scenari economici ed esperimenti di validazione. Non sono skill già scelte o installate. Nessun secondo agente di business analysis è richiesto nella configurazione iniziale.

### Prima approvazione: che cosa realizzare

Lo Strategy Advisor consegna una breve scheda di decisione: problema, destinatari, risultato desiderato, alternative scartate e ragione, evidenze, ipotesi, limiti e decisione richiesta. La persona può scegliere di:

- abbandonare, rinviare o validare l’idea con un esperimento;
- produrre un documento, un PDF, un pitch, una presentazione o un piano marketing;
- realizzare un prototipo, un MVP o un prodotto software.

Solo un esito che richiede sviluppo software ed è stato approvato passa al Software Architect. Un MVP può essere anche un esperimento manuale. Agenti operativi per pitch, marketing o altri risultati potranno affiancare il Software Architect in futuro: non sono parte della factory iniziale.

## Software Architect

Riceve la decisione approvata, non la cronologia dello Strategy Advisor. In **Auto** (default) si assume le decisioni tecniche entro il mandato. In **Full** le discute con la persona. A parità di requisiti, il rigore della progettazione non cambia. Non implementa le feature applicative.

Definisce, in misura proporzionata al progetto:

1. obiettivi, funzionalità incluse ed escluse, requisiti non funzionali;
2. componenti, interfacce, dati, vincoli e dipendenze;
3. decisioni tecniche rilevanti e alternative respinte;
4. criteri di accettazione, strategia dei test e verifiche richieste in CI;
5. convenzioni Git, istruzioni per lavorare sul repository e limiti di accesso.

Il [profilo Software Architect](../profiles/software-architect/README.md) usa `grilling` e `domain-modeling`, poi `to-spec`. Per lavori su più sessioni può consultare Wayfinder. Coerenza tecnologica e proporzionalità hanno pari valore: è ammesso uno stack alternativo, anche tramite riuso o fork motivato. [Preferenze e criteri](../profiles/software-architect/skills/grilling/references/technology-stacks.md).

### Seconda approvazione: autorizzare la produzione

La persona approva le specifiche e il perimetro di sviluppo. Il Software Architect prepara il repository GitHub e le istruzioni portabili, quindi consegna all’Orchestrator un [passaggio strutturato](04-passaggi-e-documentazione.md) riferito a una revisione precisa. Le questioni bloccanti restano esplicite: non si trasformano in assunzioni del Coder.

**Criterio di uscita:** un esecutore che non ha partecipato alle conversazioni deve poter capire dal repository cosa realizzare, cosa non cambiare e come dimostrare il risultato. Lo stesso materiale deve consentire di scegliere tra il percorso Hermes e l’alternativa FreeHand.
