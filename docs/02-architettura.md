# 02 · Architettura multiprogetto

[Indice](../README.md) · [Sviluppo e integrazione →](03-sviluppo-e-integrazione.md)

## Unità di isolamento

Un [workspace comune](08-workspace.md) ospita la factory e i repository dei progetti. I ruoli condividono la stessa fonte di verità, non la stessa directory di scrittura. Nessun checkout permanente per agente.

Per **board** si intende una board del Kanban nativo di Hermes, non una GitHub Project board. Ogni progetto software ha un repository GitHub, un progetto Hermes collegato alla copia locale del repository e una board dedicata. L’associazione va verificata anche sulla singola card.

| Risorsa | Progetto Alfa | Progetto Beta |
|---|---|---|
| Repository | `organizzazione/alfa` | `organizzazione/beta` |
| Board e cronologia operativa | `alfa` | `beta` |
| Issue di esempio | `alfa#42` | `beta#42` |
| Esecuzione | Sessione e worktree della feature Alfa | Sessione e worktree della feature Beta |
| Profili | Gli stessi profili, entro un unico perimetro di fiducia | Gli stessi profili, entro un unico perimetro di fiducia |

I nomi sono esempi. Un numero di issue da solo non identifica il lavoro. Il repository, l’issue, la board, la card e la PR devono essere correlabili. I profili si riutilizzano tra progetti.

## Ruoli e autorità

| Profilo | Decide o produce | Non deve |
|---|---|---|
| Software Architect | Definisce specifiche e decisioni tecniche, prepara il repository | Implementare le feature o cambiare il mandato approvato |
| Orchestrator | Pianifica, crea issue e card, coordina documenti generali, stabilisce e autorizza l’ordine di integrazione | Scrivere il codice delle feature, approvarsi il lavoro o aggirare i controlli |
| Orchestrator Assistant | Diagnostica anomalie in sola lettura e segnala il passaggio mancante | Ridefinire priorità, aprire feature o decidere merge |
| Coder | Scrive test, codice e documentazione locale; apre e aggiorna la PR | Modificare unilateralmente regole generali, approvare o integrare la propria PR |
| Reviewer | Verifica criteri, diff e prove con una sessione indipendente; approva o chiede modifiche | Correggere il codice, decidere l’ordine dei merge o ignorare la CI |

Lo Strategy Advisor è [rinviato](07-sviluppi-futuri.md). I profili non sono conversazioni permanenti. L’Orchestrator lavora in sessioni circoscritte al progetto e ricostruisce la situazione dalle fonti persistenti. Il dispatcher Hermes assegna il lavoro già autorizzato: la chiusura della chat di pianificazione non deve fermare la coda.

## Quale fonte prevale?

| Domanda | Fonte autorevole |
|---|---|
| Quali vincoli e decisioni valgono? | Specifiche e decisioni approvate nel repository |
| Che cosa richiede una feature? | GitHub Issue con criteri di accettazione e riferimenti alla specifica |
| Chi sta lavorando e cosa impedisce di proseguire? | Card, tentativi e commenti Hermes Kanban |
| Quale modifica è stata proposta e revisionata? | Pull request e relativa revisione Git |
| Quali controlli sono passati? | Risultati CI pertinenti alla revisione da integrare |
| Il lavoro è effettivamente disponibile? | Merge verificato nel branch `dev` del repository corretto |

Nessuna replica bidirezionale di due backlog. Se l’issue contraddice una specifica approvata, il Coder segnala il conflitto all’Orchestrator anziché scegliere autonomamente.

## Esecuzione e accessi

La soluzione non richiede macOS. Una VPS sempre disponibile è la collocazione preferita per il gateway e il dispatcher; il Mac può essere un client. Altri ambienti sono possibili. Ogni board ha un solo host di esecuzione e un solo responsabile del dispatch. Non condividere il database SQLite attivo fra host indipendenti.

Un worktree separa i file di lavoro, non i privilegi. Una sessione nuova non impedisce la condivisione di memoria persistente o credenziali. Limitare i permessi al ruolo e al progetto. Per clienti o perimetri di fiducia distinti, separare anche ambienti, credenziali e stato. Non salvare segreti nei Markdown o nelle card.

## Confine di responsabilità

La factory consegna su GitHub. Solo l’Orchestrator integra su `dev`; nessun ruolo distribuisce il prodotto. Agenti esterni sono responsabili di ambiente di produzione, credenziali, deploy e rollback. I profili sono fissi, con [ricerca nativa e via API per tutti](09-strumenti-e-permessi.md). Cambiano la copia del progetto e le risorse della run, non il catalogo o i permessi del ruolo.

## Percorso alternativo: FreeHand

Dopo la progettazione si può affidare il repository a FreeHand con un LLM, dentro un container Docker isolato, con GitHub CLI e accessi limitati al solo progetto. Le specifiche, i criteri di accettazione e i controlli del repository restano gli stessi. Non si presume che FreeHand replichi Kanban o la separazione dei ruoli Hermes.

È un’alternativa di esecuzione, non un secondo sistema che lavora simultaneamente sulle stesse issue. Prima di usarla va definito chi esercita review e integrazione indipendenti. Non è previsto un adattatore FreeHand–Kanban nella configurazione iniziale.
