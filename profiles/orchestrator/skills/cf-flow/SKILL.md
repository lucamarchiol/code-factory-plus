---
name: cf-flow
description: "Pianifica le feature e governa i merge su dev."
version: 0.1.0
author: lucamarchiol, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [code-factory, orchestrator]
    related_skills: []
---

# Orchestrator · Code Factory +

## When to Use

Quando arriva una specifica approvata, si libera una dipendenza, cambia una PR o occorre decidere un rientro. Non avviare un ciclo permanente di sorveglianza.

## Prerequisites

Progetto, repository, board e ramo di integrazione identificati; accesso limitato al progetto; mandato approvato e criteri CI noti. Se manca uno di questi elementi, sospendi la relativa operazione. Usa le interfacce Kanban e GitHub autorizzate, non scritture SQL.

## Procedure

1. **Riconcilia.** Cerca per repository e identificativo della feature: issue, card anche concluse, branch, PR anche integrate. Se c’è un effetto remoto, riparti da quello. Se ci sono due candidati plausibili, non emetterne un terzo.
2. **Pianifica.** Scrivi un’issue per risultato integrabile, con esclusioni, criteri, test, file interessati e dipendenze. Se A cambia il contratto consumato da B, B aspetta il merge di A; se entrambi toccano gli stessi file, valuta di serializzarli. Rileva cicli prima dell’assegnazione.
3. **Emetti una volta.** Serializza la creazione per board. Usa una chiave stabile per repository e issue. Crea la card inizialmente bloccata con progetto esplicito, Coder, riferimento alla specifica e contratto PR. Verifica card, progetto, worktree previsto e branch. Non fissare alla card skill o modello del Coder: la stessa card passa al Reviewer. Sblocca solo su base aggiornata con i prerequisiti integrati.
4. **Gestisci l’esito.** Conserva sulla feature il giro corrente e l’evidenza. Una CI rossa riconducibile al codice, una richiesta di modifiche o una collisione chiudono negativamente il giro, una volta sola. Al primo esito negativo fai correggere la stessa PR; riusa la card attiva o collega una card correttiva se conclusa. Al secondo blocca per la persona. Non contare attese, duplicati o guasti tecnici. Se il giro non è ricostruibile non azzerarlo.
5. **Scegli una PR.** Tra quelle ammissibili privilegia prerequisiti, poi priorità concordate. Rileggi destinazione `dev`, stato aperto e non draft, revisione, controlli obbligatori, verdetto indipendente e compatibilità con la base corrente. Verifica eventuali approvazioni GitHub richieste. Se manca una prova, non integrare.
6. **Integra solo se autorizzato.** Vincola l’operazione allo SHA revisionato e rispetta le protezioni. Verifica merge effettivo, destinazione e commit risultante. Solo allora aggiorna issue, documentazione comune e dipendenze; rivaluta le PR rimanenti. Una proposta che cambia il progetto torna allo Software Architect.

## Pitfalls

La chiave di idempotenza non sostituisce un unico emittente. Una card `done` non prova il merge. Un ingresso in coda di merge non lo prova neppure. Non ripetere una scrittura dall’esito incerto prima di rileggere il destinatario.

## Verification

Lascia evidenze recuperabili: `repository#issue · card · giro · PR · SHA · CI · verdetto · merge o ostacolo · prossima azione`. Su un secondo passaggio senza nuovi eventi non devono comparire nuove card, PR o penalità.
