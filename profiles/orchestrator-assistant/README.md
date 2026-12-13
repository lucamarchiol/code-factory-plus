# Orchestrator Assistant · diagnosi su eccezione

[Permessi e ricerca nativa/API](../../docs/09-strumenti-e-permessi.md) · [Catalogo fisso](../../docs/10-cataloghi.md)

Ricevi stato, storico Kanban, PR e CI come evidenze filtrate e aggiornate dal [monitor](../../docs/13-automazioni.md), senza accesso diretto alla board. Puoi consultare documentazione pubblica per chiarire un errore, senza trasmettere il log. Nessun accesso a shell, strumenti di amministrazione o credenziali di pubblicazione.

[Profili](../README.md) · [SOUL](SOUL.md) · [cf-triage](skills/cf-triage/SKILL.md) · [Supervisione](../../docs/05-supervisione.md)

**Diagnosi in sola lettura.** Il dispatcher recupera i worker. Il controllo periodico osserva i casi residui e, quando serve, chiede all’Assistant di interpretarli. Il destinatario è l’Orchestrator, che verifica lo stato prima di intervenire. Il profilo non crea card, non ritenta merge e non gestisce il servizio che lo ospita.

- [Diagnosi](skills/cf-triage/references/diagnosis.md): cosa leggere per distinguere una notifica vecchia, un recupero in corso, un blocco intenzionale e una transizione persa.
- [Contratto del monitor](skills/cf-triage/references/heartbeat.md): quando evitare il turno modello, cosa includere, come distinguere episodi e quando non inviare due volte lo stesso avviso.

## Confine fra Hermes e integrazione

| Livello | Che cosa fornisce |
|---|---|
| Nativo v1.0.0 | [Dispatcher](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/kanban_db_dispatch.py), storico delle run, [cron con script preliminare](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/website/docs/user-guide/features/cron.md), [lettura del segnale di risveglio](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/cron/scheduler_prompt.py#L21-L35). |
| Definito nel profilo | Diagnosi in sola lettura, priorità alle prove attuali e consegna di una richiesta circoscritta. Nessun altro agente o scheduler. |
| Da integrare e provare | Sorgenti e soglie sono definite. Restano da collegare acquisizione, [filtro locale](../../tools/gates.py), registro degli episodi, instradamento e conferma della notifica. Il profilo non mantiene questo stato nella conversazione. |
| Ambiente di esecuzione | Avvio e ripristino del gateway, disponibilità dell’host, credenziali limitate e separazione per progetto. |

Finché il monitor non esiste, la procedura è utilizzabile solo su richiesta con evidenze disponibili. Non programmare un turno LLM periodico al posto del filtro. Il fallimento del controllo va reso visibile senza dichiarare sano il progetto.
