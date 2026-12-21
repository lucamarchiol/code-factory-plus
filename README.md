# Code Factory +

## Sviluppo · fase 3 nativa

**[Progetto, decisioni e stato delle prove](docs/Code-Factory.md)** · [Criteri di accettazione](docs/SPEC.md) · [Profili, cataloghi e configurazione](native/README.md)

Il Product Architect definisce il prodotto. Il Technical Lead conserva il piano, pubblica le issue su conferma e coordina la consegna. Kanban avvia l’Issue Lead, che invoca direttamente i tre specialisti Codex e ne riceve i risultati. La directory [native](native/) contiene le procedure e le configurazioni della candidata, non un servizio di orchestrazione aggiuntivo.

**Stato al 21 dicembre 2026: sviluppo, non rilascio.** Restano da verificare la continuità del piano tra sessioni, l’accesso GitHub dei ruoli, il passaggio del mandato, l’avvio isolato degli specialisti dal worker e il ciclo autonomo fino all’integrazione. Il dispatch automatico rimane disabilitato. Integrare i sorgenti non attiva il servizio.

## Installazione precedente · non usare per configurare `cf`

**Ingresso storico di Software Architect e Orchestrator:** [progettazione multiprogetto e piano non eseguibile](docs/26-progettazione-e-piano.md). I documenti restano separati. La pubblicazione e l’approvazione per pianificare sono distinte. Dopo la scomposizione in task, [pubblicare le issue GitHub e le dipendenze](docs/27-issue-da-piano.md) richiede una conferma separata. Non si autorizza né si avvia lo sviluppo.

## Materiale di riferimento e fasi successive

Le specifiche storiche, gli esempi di installazione e i controlli dell’esecuzione descritti sotto non sono le istruzioni di attivazione di questi due ruoli. Il codice nel repository non attiva servizi o permessi.

[Template di progetto](templates/project/README.md) · [Workspace e permessi](docs/08-workspace.md) · [Proposte di skill](docs/PROPOSTE-SKILL.md)

**[Profili e cataloghi autorizzati](profiles/README.md)** · Identità, procedure, fonti e prove di comportamento per ciascun ruolo. Questi file non modificano i profili Hermes in uso.

**[Software Architect · Auto e Full](profiles/software-architect/README.md)** · Guida al processo con `shape-tool`, scelte tecniche e specifiche per l’Orchestrator.

**[Orchestrator · dalle specifiche al merge](profiles/orchestrator/README.md)** · Pianificazione delle issue con `to-tickets`, coordinamento Kanban e integrazione su `dev` con `cf-flow`.

**[Coder · codice, test e consegna](profiles/coder/README.md)** · Nomi di dominio, documentazione mirata, controlli automatici e un solo commento di consegna per PR.

**[Reviewer · giudizio indipendente](profiles/reviewer/README.md)** · Verifica requisiti e standard sulla revisione coperta dalla CI.

**[Orchestrator Assistant · supervisione](profiles/orchestrator-assistant/README.md)** · Diagnosi delle sole anomalie residue, senza riavviare il lavoro.

## Percorso di un’idea

```text
                   Persona: mandato di progettazione
                           ↓
                   Software Architect ↔ Persona
                   Flusso ed esempi se servono → progetto → bozza
                           ↓ approvazione del progetto
                   Repository GitHub + specifiche portabili
                           ├── Hermes: Orchestrator → Kanban → Coder → CI → Reviewer
                           │               ↑                                  │
                           │               └──── ordine di integrazione ──────┘
                           │                           ↓
                           │                      merge su dev
                           └── Alternativa: FreeHand in Docker isolato
```

Lo Strategy Advisor e l’analisi commerciale sono [rinviati](docs/07-sviluppi-futuri.md).

L’**Orchestrator Assistant** sorveglia l’esecuzione Hermes e segnala anomalie. Non pianifica le feature e non decide i merge.

## Indice delle specifiche

| Documento | Domanda a cui risponde |
|---|---|
| [01 · Strategia e progettazione](docs/01-strategia-e-progettazione.md) | Quando un’idea diventa un progetto software? |
| [02 · Architettura multiprogetto](docs/02-architettura.md) | Quali ruoli e risorse sono condivisi? Che cosa resta separato? |
| [03 · Sviluppo e integrazione](docs/03-sviluppo-e-integrazione.md) | Chi dà il via alla review, corregge e decide l’ordine dei merge? |
| [04 · Passaggi e documentazione](docs/04-passaggi-e-documentazione.md) | Che cosa riceve ogni agente e quali file può aggiornare? |
| [05 · Supervisione e recupero](docs/05-supervisione.md) | Come si recupera il lavoro senza duplicarlo o consumare turni inutili? |
| [06 · Verifiche e decisioni aperte](docs/06-verifiche.md) | Cosa va ancora scelto o dimostrato prima di usare la factory? |
| [07 · Sviluppi futuri](docs/07-sviluppi-futuri.md) | Quali miglioramenti valutare dopo l’avvio della factory? |
| [08 · Workspace e permessi](docs/08-workspace.md) | Dove lavorano gli agenti, cosa possono scrivere e come si controllano le skill? |
| [09 · Strumenti e permessi](docs/09-strumenti-e-permessi.md) | Cosa può fare ogni ruolo, chi tutela i confini e come verificarli? |
| [10 · Cataloghi](docs/10-cataloghi.md) | Quali skill Hermes mantenere o escludere, e perché? |
| [11 · Modelli e quote](docs/11-modelli-e-quote.md) | Quali livelli di ragionamento, limiti ed escalation? Perché rimandare Gemini? |
| [12 · Consegna admin](docs/12-consegna-admin.md) | Come preparare, collaudare e arrestare la factory senza toccare la produzione? |
| [13 · Automazioni](docs/13-automazioni.md) | Quali integrazioni mancano fra cron, dispatcher e GitHub? |

## Decisioni di fondo

- **Discussione e produzione sono separate.** Nessun passaggio automatico dal brainstorming all’implementazione.
- **Un repository e una board Hermes per progetto software.** I profili si riutilizzano; il contesto operativo rimane circoscritto.
- **Una feature verificabile, una issue, una card di lavoro, una PR.** Le sessioni non fungono da archivio del progetto.
- **Una pipeline per tutte le feature.** Il Coder scrive anche i test. La CI precede la review indipendente. L’Orchestrator decide l’ordine dei merge.
- **Una correzione automatica, poi la persona.** I problemi di infrastruttura sono distinti dai difetti della soluzione.
- **Manutenzione minima.** Preferire le funzioni native e le protezioni di GitHub; introdurre codice specifico solo per requisiti che non si possono far rispettare altrimenti.

Le prove sul server e su un progetto di collaudo restano a carico della sessione amministrativa. Le regole relative a `dev` riguardano i repository gestiti dalla factory; non definiscono una strategia di rilascio in produzione.
