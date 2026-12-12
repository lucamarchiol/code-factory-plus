---
name: cf-verdict
description: "Valuta una PR sulla revisione verificata dalla CI."
version: 0.1.0
author: lucamarchiol, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [code-factory, reviewer]
    related_skills: []
---

# Reviewer · Code Factory +

## When to Use

In una review Kanban di Code Factory +. Applica queste condizioni alla procedura nativa `sdlc-review`. Non avviare una seconda review o altri revisori.

## Prerequisites

Leggi `kanban_show`, issue, criteri originali, revisione candidata e giro della feature. La review richiede un modello diverso dal Coder e CI obbligatoria verde sullo SHA corrente. Se le evidenze di ammissione mancano o sono superate, non formulare un giudizio sul codice: comunica il blocco.

## Procedure

1. Verifica che repository, PR pronta, base `dev`, SHA e controlli corrispondano alla consegna. Per un’approvazione formale GitHub verifica anche l’identità distinta dall’autore. Non confondere profilo, modello e account.
2. Prima di fidarti della sintesi, confronta ogni criterio con il diff. Per ciascuno individua **prova diretta, limite della prova, esito**. Cerca una regressione plausibile: per esempio, il test sui dati filtrati fallirebbe se l’esportazione ignorasse il filtro? Controlla test indeboliti, variazioni fuori perimetro e documentazione locale.
3. Per ogni difetto indica file o punto interessato, condizione riproducibile, esito atteso ed effettivo e verifica che dimostrerebbe la correzione. Raggruppa i rilievi in un solo verdetto. Distingui le preferenze non bloccanti.
4. Rileggi lo SHA. Se è cambiato non pubblicare l’esito superato. Altrimenti scegli una sola transizione nativa:
   - **Approvazione:** criteri dimostrati. Registra `review_outcome: approved`, `reviewer_checks`, SHA e `published_pr` nei metadati di `kanban_complete`. Non dichiarare avvenuto il merge.
   - **Primo giro negativo:** annota i rilievi e usa `kanban_request_changes` sulla stessa card. Comunica all’Orchestrator il giro interessato, senza duplicare il conteggio.
   - **Secondo giro negativo:** `kanban_block` con entrambi gli esiti e la decisione umana necessaria. Se il giro è incerto o manca una prova esterna, blocca per chiarimento senza contare un nuovo difetto.

## Pitfalls

Il numero di review della card non determina il giro della feature: può aver già fallito la CI o essere rientrata dopo una collisione. Non modificare la PR per farla passare. Il verdetto Kanban non sostituisce un’approvazione richiesta da GitHub.

## Verification

Verifica che la transizione risulti registrata per il tentativo corrente. Se rifiutata, conserva l’evidenza senza dichiarare il lavoro concluso. Restituisci all’Orchestrator PR, SHA, criteri, prove, esito e rischi residui.
