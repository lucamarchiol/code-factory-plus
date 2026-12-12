# 05 · Supervisione e recupero

[Indice](../README.md) · [Verifiche e decisioni aperte →](06-verifiche.md)

## Chi interviene

- **Dispatcher Hermes:** gestisce i worker e il recupero ordinario delle esecuzioni interrotte. Non richiede una chat principale aperta.
- **Orchestrator Assistant:** controlla periodicamente le anomalie rimaste dopo l’intervento nativo. Non è un secondo dispatcher.
- **Orchestrator:** decide priorità, assegnazioni, correzioni trasversali e ordine dei merge.
- **Persona:** decide sui casi irrisolti, sui cambi di perimetro e sulle autorizzazioni non previste.

## Controllo periodico

Un cron esegue un controllo preliminare senza modello. Se tutto è regolare non si avvia un turno dell’Assistant. Se c’è un’anomalia nuova o persistente, l’Assistant riceve solo i riferimenti al progetto, alla card, all’ultimo tentativo e alla PR coinvolta.

Il controllo periodico è distinto dal segnale di attività di un worker. Non basta un ritardo per concludere che un processo sia morto. Non risvegliare la conversazione dell’Orchestrator per ogni normale completamento: preferire notifiche passive e richieste di decisione mirate.

| Situazione | Risposta attesa |
|---|---|
| Worker interrotto | Verificare che il dispatcher abbia recuperato la card; non lanciare in parallelo un secondo tentativo. |
| Review interrotta | Verificare che sia ripresa la review e non una nuova implementazione. |
| PR già aperta ma non registrata | Correlare issue, branch e revisione; recuperare la PR esistente, non crearne una seconda. |
| CI fallita senza intervento | Segnalare il rientro mancante nel ciclo di correzione. Non avviare il Reviewer. |
| CI indisponibile, quota esaurita o credenziali non valide | Sospendere o applicare il recupero autorizzato e limitato. Non consumare il tentativo di correzione funzionale. |
| Card conclusa ma PR non integrata | Non sbloccare i successori. Chiedere all’Orchestrator di verificare lo stato di integrazione. |
| Secondo esito negativo della feature | Conservare le prove e richiedere intervento umano. Nessun ulteriore tentativo automatico. |
| Gateway o host indisponibile | Il cron interno non può ripristinare il proprio servizio. Riavvio e persistenza dipendono dall’ambiente di esecuzione. |

## Ripartenza sicura

Recuperare il lavoro significa ricostruire lo stato da card, commit, file, PR e risultati CI. Non significa ripristinare il ragionamento del modello. Prima di ritentare un’operazione con effetti esterni:

1. verificare progetto, card, tentativo corrente e assenza di un altro worker proprietario;
2. leggere lo stato Git e GitHub per individuare effetti già prodotti;
3. riutilizzare quanto esiste e ripetere soltanto il passaggio mancante, se autorizzato;
4. verificare l’esito e registrarlo; in caso di ambiguità bloccarsi e segnalare.

L’Assistant non modifica le protezioni di GitHub, non supera i limiti impostati e non cambia autonomamente il progetto. Frequenza, soglie, canale di notifica e azioni di recupero autorizzate sono [decisioni ancora aperte](06-verifiche.md).
