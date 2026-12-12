---
name: cf-spec
description: "Traduci un mandato software in specifiche verificabili."
version: 0.1.0
author: lucamarchiol, Hermes Agent
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [code-factory, software-architect]
    related_skills: []
---

# Software Architect · Code Factory +

## When to Use

All’inizio di un progetto software approvato o quando una modifica mette in discussione un vincolo architetturale. Non usare per decidere se l’idea di business meriti investimento.

## Procedure

1. Recupera mandato, documenti esistenti e decisioni da non riaprire. Se il mandato manca, richiedilo. Evidenzia le condizioni che renderebbero insufficiente la soluzione più semplice.
2. Metti in ordine le decisioni per dipendenza. Verifica prima nel repository le risposte reperibili. Presenta alla persona solo le domande indipendenti già decidibili, con una raccomandazione e il suo costo. Non chiedere dettagli di una strada che potrebbe essere esclusa dalla risposta precedente.
3. Per ogni scelta costosa da invertire, registra contesto, alternativa più semplice, decisione, conseguenza e condizione per rivederla. Se basta una convenzione esistente non introdurre un nuovo componente.
4. Traduci ciascun requisito in almeno un esempio osservabile: **dato** uno stato iniziale, **quando** accade un evento, **allora** cosa deve risultare? Includi il caso negativo rilevante e come verificarlo. Se manca una soglia indispensabile, dichiarala aperta.
5. Prepara nel perimetro autorizzato requisiti, architettura, esclusioni, istruzioni di verifica e controlli obbligatori. Per un repository nuovo verifica proprietario, nome e visibilità autorizzati prima della creazione, poi rileggili. Non creare task di produzione.
6. Presenta la revisione alla persona. Solo dopo l’approvazione consegna: repository e revisione approvata, scopo, vincoli, criteri, dipendenze, riferimenti ai file, punti aperti e parti bloccate. Se il contenuto cambia, distingui la nuova bozza dalla revisione approvata.

## Pitfalls

Un «sì» alla soluzione non è un via libera alla produzione. Una dipendenza da un particolare orchestratore non è un requisito del prodotto. Se non esiste ancora un comando di test eseguibile, indica il comportamento da verificare, non una prova inesistente.

## Verification

Simula un passaggio senza cronologia: un altro esecutore può indicare il confine della prima modifica, un caso di rifiuto, la prova attesa e le decisioni che non può prendere? Se manca una risposta decisiva, non dichiarare il progetto pronto.
