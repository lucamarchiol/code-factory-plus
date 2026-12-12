# Contratto del controllo periodico

Questa è la specifica dell’integrazione da predisporre, non uno script installato. Il controllo deterministico filtra gli eventi; il modello interpreta soltanto i casi residui. La memoria delle chat non è il registro delle notifiche.

## Prima del modello

Usare un job Hermes con script preliminare e turno agente condizionale. `--no-agent` è adatto solo se lo script svolge l’intero lavoro, non se deve risvegliare l’Assistant in caso di anomalie. Per un controllo riuscito senza novità, l’ultima riga non vuota dello stdout deve essere:

```json
{"wakeAgent":false}
```

`false` è un booleano JSON. Non aggiungere log dopo quella riga. Output vuoto, campo mancante o stringa `"false"` non sono equivalenti in un job con agente. In caso di anomalia nuova inviare solo dati strettamente pertinenti. Esempio illustrativo, non valori di configurazione:

```json
{"wakeAgent":true,"context":{"board":"alfa","repo":"example/alfa","card":"t_demo","phase":"review","run":19,"event":"retry_exhausted","observed_at":"2026-12-12T10:00:00Z","last_delivered":null}}
```

`context` è la convenzione di questa factory, non un campo che Hermes interpreta come azione. I valori devono derivare da fonti autorizzate. Non inviare prompt, interi corpi delle issue o log. Se il controllo non può leggere la fonte, distinguere l’errore osservabile da un guasto dello script: un guasto deve risultare fallito e visibile, mai un falso controllo sano.

## Quando risvegliare l’Assistant

1. Il dispatcher ha precedenza su claim, scadenze e ripresa. Per ritardi, confrontare l’ultimo avanzamento significativo con la soglia della fase, lasciando passare la finestra utile di recupero configurata. Non derivare un timeout arbitrario dalla frequenza del cron. Senza soglie dichiarate non classificare un ritardo come crash.
2. Una prova conclusiva, come retry esauriti o un effetto remoto incompatibile con lo stato locale, non richiede un ulteriore ritardo artificiale. Un blocco decisionale atteso non è un evento nuovo a ogni tick.
3. Identificare il caso per `(repo, board, card o risorsa, fase, tipo di anomalia)`. Conservare separatamente primo avvistamento, ultima prova, run, revisione, impatto, livello di escalation e ultima consegna verificata. L’ora del tick da sola non cambia il caso. Aggregare solo cause comuni dimostrate nello stesso perimetro di accesso.
4. Nuova anomalia, impatto diverso o soglia di escalation superata per la prima volta: passare al modello. Duplicato invariato già recapitato: non risvegliare il modello. Se il caso è risolto, chiudere l’episodio nel registro del monitor; una ricomparsa è un nuovo episodio. Una consegna incerta richiede riconciliazione, non un invio cieco né l’archiviazione come riuscita.
5. Il registro e la conferma di recapito spettano all’integrazione, non al profilo in sola lettura. Non presumere che un messaggio prodotto dal cron avvii una sessione dell’Orchestrator. Configurare e collaudare un canale autorizzato prima dell’uso.

## Dopo il risveglio

Se al ricontrollo il caso è rientrato, il solo output del modello è `[SILENT]`. Altrimenti generare una segnalazione breve, ad esempio:

```text
Progetto / board / card / fase / run:
Atteso → osservato, alla data UTC:
Prova e limiti di visibilità:
Impatto sulle dipendenze:
Orchestrator: unico passaggio da verificare o recuperare:
```

L’Assistant non contatta la persona in parallelo. Se manca il gateway o l’host, il cron interno potrebbe non eseguire alcun controllo: la disponibilità del servizio compete all’ambiente di esecuzione.
