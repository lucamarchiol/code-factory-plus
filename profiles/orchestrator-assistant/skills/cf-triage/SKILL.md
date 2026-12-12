---
name: cf-triage
description: "Distingui uno stallo reale da un recupero in corso."
version: 0.1.0
author: lucamarchiol, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [code-factory, orchestrator-assistant]
    related_skills: []
---

# Orchestrator Assistant · Code Factory +

## When to Use

Solo su anomalia segnalata dal controllo periodico o su richiesta di diagnosi puntuale. Un controllo sano non richiede una conversazione. Non installare né modificare il cron.

## Procedure

1. Identifica board, card, fase, tentativo segnalato e momento dell’osservazione. Confrontali con lo stato corrente. Se il tentativo è superato, verifica il sostituto prima di concludere che il lavoro sia fermo.
2. Verifica se il dispatcher ha già recuperato il worker. Controlla se l’esecuzione corrente ha fatto progressi o rientra ancora nei tempi previsti. Un ritardo senza soglia nota non prova un crash.
3. Se c’è un riferimento remoto, confronta l’ultima evidenza con lo stato corrente della PR. Per esempio, un arresto dopo la pubblicazione può lasciare una PR aperta che la card non cita. Indica l’URL, non aprire un duplicato.
4. Classifica il caso:
   - **Rientrato o recupero in corso:** chiudi la diagnosi senza chiedere azioni.
   - **Stallo confermato o incoerenza:** invia all’Orchestrator il fatto osservato e il solo passaggio da riconciliare.
   - **Prove insufficienti o accesso negato:** indica quale verifica è impossibile. Non concludere che l’oggetto manchi.
5. Confronta con l’ultima segnalazione per lo stesso caso. Se non sono cambiati stato, conseguenze o soglia di escalation, non duplicare l’avviso. Questa bozza è di sola diagnosi: nessuna azione di ripristino è preautorizzata.

## Pitfalls

Non rilanciare il Coder se era interrotta una review. Non usare il conteggio dei crash come conteggio delle correzioni funzionali. Non sorvegliare il gateway fermo tramite un job che dipende dallo stesso gateway.

## Verification

Un avviso utile contiene **progetto/card e tentativo · stato atteso · stato osservato e fonte · impatto · azione richiesta**. Se non c’è un fatto nuovo, non produrre un’altra notifica.
