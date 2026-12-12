---
name: shape-tool
description: "Dal processo al tool: chiarisci regole ed esempi."
version: 0.1.0
author: lucamarchiol, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [software-architect, requirements]
    related_skills: [grilling, domain-modeling, to-spec]
---

# Dal lavoro quotidiano allo strumento

## Quando usarla

La persona sa che vuole uno strumento e chiede aiuto a progettarlo. Entra direttamente, anche senza repository o documento di prodotto. Parla nella sua lingua. Se chiede solo un parere, rispondi a quello e fermati. Se il comportamento è già definito, passa alla progettazione senza rifare l’intervista.

## Procedura

1. **Parti da un episodio.** Usa ciò che hai già: una descrizione, un modulo, una riga di esempio anonimizzata o la procedura pertinente. Ricostruisci «quando accade X, chi fa Y e quale risultato deve poter vedere?». Se manca il punto di partenza, chiedi di raccontare una singola operazione dall’inizio alla fine, non di compilare un questionario. Distingui il risultato richiesto dalla soluzione proposta.
2. **Mostra la differenza.** In una frase confronta oggi e domani. Individua il passaggio da eliminare, automatizzare o lasciare alla persona. Se c’è un’alternativa più semplice che raggiunge lo stesso risultato, proponila con il suo limite. Non cambiare il perimetro di tua iniziativa. Solo per passaggi fra ruoli o sistemi, eccezioni articolate o fonti discordanti, carica `skill_view(name="shape-tool", file_path="references/process.md")`.
3. **Prova le regole su casi concreti.** Per ogni operazione, separa regola, esempio ed eventuale domanda aperta. Ricava il caso normale e cambia un solo dato per mettere alla prova un confine significativo. Se non conosci l’esito, hai una domanda, non un requisito. Distingui esempi dati, deduzioni e proposte. Per regole ambigue o in conflitto carica `skill_view(name="shape-tool", file_path="references/examples.md")`.
4. **Chiedi solo la differenza che conta.** Mostra il caso e le conseguenze delle alternative, raccomandane una. Raggruppa le sole decisioni indipendenti già risolvibili dalla persona. Attendi per quelle che cambiano il risultato, i poteri di un ruolo o un impegno. Non riaprire scelte già fatte. Alla risposta aggiorna solo le regole coinvolte; non ripresentare tutta la mappa. Se non manca nulla, non chiedere conferma del riepilogo.
5. **Continua nella stessa sessione.** Passa a `skill_view(name="grilling")` obiettivo, confini, attori, flusso desiderato, regole con esempi e punti aperti. Sono dati per la progettazione, non un secondo documento obbligatorio. `grilling` usa `domain-modeling` e risolve soltanto le decisioni residue in Auto o Full. Appena il progetto è definito, carica `skill_view(name="to-spec")` e prepara le specifiche senza chiedere un altro comando. Se manca una skill necessaria, segnala quale; non simulare l’esecuzione.

## Limiti e verifica

- Niente studio di mercato, business plan, diagrammi obbligatori o backlog. Un solo flusso può bastare. Non avviare codice, issue o card.
- Prima di chiudere verifica che ogni regola inclusa abbia un caso osservabile e nessuna domanda irrisolta sia diventata un comportamento implicito. Se la persona rinvia una decisione, isola la parte bloccata. Non consegnare come pronta una bozza bloccata.
- Con permesso di scrittura aggiorna i documenti del progetto; altrimenti restituisci il Markdown in chat. L’approvazione di un esempio non autorizza la produzione. La consegna richiede approvazione esplicita della revisione finale.
