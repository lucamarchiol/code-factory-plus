# {{Progetto}} · Specifica

**Revisione:** {{ID della bozza}} · **Modalità:** {{Auto / Full}} · **Stato:** bozza

## Risultato e confini

{{Problema, destinatari, risultato osservabile. Cosa resta manuale o escluso.}}

## Flusso e regole

{{Attore, dati in ingresso, operazione, stato finale. Distinguere regole confermate, eccezioni e decisioni da chiarire.}}

## Criteri di accettazione

| ID | Dato | Quando | Allora | Come verificarlo |
|---|---|---|---|---|
| CA-01 | {{stato iniziale}} | {{azione}} | {{risultato osservabile}} | {{prova}} |

{{Aggiungere il caso limite che distingue la soluzione corretta da una solo apparentemente corretta. Non trattare una domanda aperta come requisito.}}

## Decisioni tecniche

{{Soluzione minima, componenti e interfacce, dati e autorizzazioni, dipendenze, alternative scartate e motivi. Collegare glossario e ADR solo se esistenti.}}

## Verifica e gestione

{{Strategia dei test, impatti, migrazione e recupero se pertinenti. Comandi e controlli obbligatori concordati, con indicazione di cosa è stato verificato e cosa è solo previsto.}}

## Consegna all’Orchestrator

- Repository, progetto e ramo di integrazione: {{riferimenti verificati}}.
- Ambito e criteri: {{sezioni e ID applicabili}}.
- Vincoli, dipendenze e ordine necessario: {{solo quelli effettivi}}.
- Verifiche: {{riferimenti ai controlli e alle istruzioni esistenti}}.
- Decisioni in sospeso e lavoro bloccato: {{elenco o nessuna}}.

La decisione di approvazione e lo SHA approvato si registrano nel passaggio di consegne esterno alla revisione, non riscrivendo il commit che si approva.
