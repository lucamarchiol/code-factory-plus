---
name: cf-feature
description: "Consegna una feature testata e documentata in una PR."
version: 0.1.0
author: lucamarchiol, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [code-factory, coder]
    related_skills: []
---

# Coder · Code Factory +

## When to Use

Per una feature assegnata o la sua correzione autorizzata. Non usare per pianificazione, review indipendente o merge.

## Prerequisites

Leggi la card e l’issue. Conferma progetto, worktree, branch, base, criteri, giro e PR eventualmente già esistente. Se la base non contiene un prerequisito o il lavoro appartiene a un altro tentativo, fermati e restituisci il riferimento all’Orchestrator.

## Procedure

1. Scegli un criterio osservabile. Per una correzione riproduci il difetto. Aggiungi un test che fallisca **per la ragione prevista**: un errore di import o di ambiente non dimostra il difetto. Se un test automatico non è applicabile, documenta il perché e il controllo alternativo ammesso.
2. Modifica solo quanto necessario e ripeti il test. Migliora il codice senza cambiarne il comportamento, quindi esegui le verifiche di regressione pertinenti. Registra eventuali controlli non eseguibili. Non allentare un’asserzione per rendere verde la suite.
3. Aggiorna la documentazione della feature: comportamento, limiti, test e impatti. Per i file generali consegna all’Orchestrator percorso, modifica proposta, ragione e carattere bloccante. Se il requisito è incoerente, non ridefinirlo.
4. Controlla il diff e pubblica solo sul branch assegnato. Apri o aggiorna una sola PR verso `dev` con riferimento all’issue. Rileggi repository, URL, base e SHA. Non chiedere ancora la review.
5. Controlla la CI obbligatoria sullo SHA corrente, confrontandola con l’elenco atteso. Se è pendente o illeggibile, registra l’attesa secondo il meccanismo previsto dal progetto; se manca un meccanismo di ripresa, segnala il blocco. Se è rossa, invia prove e giro all’Orchestrator. Non iniziare da solo un altro giro.
6. Solo a controlli positivi, con PR pronta e SHA invariato, richiedi la review con `kanban_request_review`, indicando il profilo Reviewer esplicito, `summary` e `metadata.published_pr`. Allega criteri, SHA, test, CI, documenti, rischi e proposte generali. Verifica che il passaggio sia stato accettato.

## Pitfalls

Una suite locale verde non è la CI remota. Un elenco vuoto di controlli non vale come successo. Il completamento diretto non sostituisce la review. Non avviare altri agenti per estendere l’incarico.

## Verification

Rileggi il risultato: una sola PR correlata alla feature, prove legate allo SHA, documentazione locale aggiornata e stato esplicito di attesa, blocco o passaggio al Reviewer. Nessun merge.
