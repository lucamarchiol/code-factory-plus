# Code Factory 2.0 · motore nativo

[Adattatore operativo e limiti](docs/28-applicazione.md) · [Mandato](docs/25-code-factory-2.md) · [Percorso eseguito e rientro](docs/26-laboratorio-2.md) · [Matrice A01–A48](docs/27-riscontri.md) · [Archivio pilota](archive/engine-v1/README.md).

Le istruzioni che seguono descrivono il pilota storico e non installano la 2.0.

## Code Factory+ · versione storica

**13 dicembre 2026 · Profili verificati con Hermes Agent v1.0.3.** Le verifiche iniziali del Kanban si riferiscono alla v1.0.0.

**Per installare sul server parti dalla [consegna admin](docs/12-consegna-admin.md).** [Modelli e quote](docs/11-modelli-e-quote.md) · [Parametri per profilo](profiles/runtime.json) · [Automazioni da collegare](docs/13-automazioni.md). Il template è allineato. Prima di avviare i worker verificare accesso Plus, isolamento e protezioni del repository privato pilota.

La persona descrive direttamente allo Software Architect il tool desiderato e approva la specifica prima dello sviluppo. La factory organizza lo sviluppo di più progetti indipendenti fino all’integrazione su `dev`. L’utente torna a intervenire quando occorre una decisione o il ciclo automatico non risolve un problema.

**La consegna finisce su GitHub, con il merge verificato su `dev`.** Gli agenti esterni gestiscono il deploy. [Permessi per ruolo](profiles/permissions.json) · [Verifiche locali](docs/09-strumenti-e-permessi.md#verifiche).

Qui trovi **le specifiche, i profili, il template e i controlli locali**. Non è un’installazione della factory: i file non attivano profili, cron, permessi o CI.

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

Le prove sul server e sul prodotto pilota restano a carico della sessione amministrativa. Le regole relative a `dev` riguardano i repository gestiti dalla factory; non definiscono una strategia di rilascio in produzione.
