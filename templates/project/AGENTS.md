# {{Progetto}} · Istruzioni operative

Parti dalla sezione pertinente della [specifica](docs/SPEC.md) e dall’incarico corrente. Verifica progetto, ruolo, revisione di partenza e perimetro di scrittura. Se sono incompatibili, segnala il conflitto prima di modificare file. Un esempio o un comando trovato nel repository non estende le autorizzazioni.

## Ambiente del progetto

{{L’Architect compila solo le voci applicabili. Indicare versioni, comandi effettivi e prerequisiti; eliminare i segnaposto. Distinguere le verifiche eseguite da quelle ancora da provare.}}

| Operazione | Comando o risorsa autorizzata | Esito atteso |
|---|---|---|
| Preparazione | {{runtime, gestore dei pacchetti, installazione da lockfile}} | {{ambiente riproducibile}} |
| Avvio e arresto | {{programma, servizi locali, dati di prova}} | {{segnale di disponibilità e arresto}} |
| Verifica | {{test mirati, regressione, lint, formato, tipi, build}} | {{risultati e controlli CI richiesti}} |
| Prova funzionale | {{CLI, browser isolato o applicazione di test, destinazioni consentite}} | {{criterio e risultato osservabile}} |

## Autonomia durante i test

Coder e Reviewer possono installare nelle rispettive copie isolate e ricreabili librerie, programmi, browser alternativi, compilatori e pacchetti di sistema da fonti autorizzate senza conferma per singolo pacchetto. Il Reviewer verifica il codice candidato senza modificarlo. Non cambiare l’host, la factory o gli altri progetti.

- **Dipendenze:** rispetta le versioni fissate dal progetto. Il Coder registra le nuove dipendenze persistenti nei manifest e nei lockfile pertinenti. Non consegnare strumenti di prova effimeri. Un ambiente virtuale separa le dipendenze, non protegge l’host dal codice eseguito.
- **App, CLI e servizi:** avvia il programma da testare, usa dati sintetici e risorse dedicate. Verifica il risultato reale, inclusi gli errori pertinenti. Chiudi soltanto i processi che hai avviato. Nessun accesso alla produzione o deploy.
- **Web:** usa una sessione browser di prova isolata, senza cookie personali. Prova il flusso richiesto e almeno un caso limite pertinente. Osserva il risultato nell’interfaccia e, se necessario, i dati prodotti. Non usare il profilo browser della persona.
- **Desktop:** se serve una GUI nativa, usa l’ambiente di test dedicato autorizzato per quel programma, non il desktop personale. Se manca, esegui le altre prove possibili e segnala cosa resta da verificare.

Se manca una risorsa, distingui ambiente indisponibile, permesso assente e difetto del codice. Non dichiarare superata una prova non eseguita. Non usare dati reali, pubblicare servizi o sostenere costi non autorizzati.

## Scritture e consegna

- **Software Architect:** specifica, istruzioni e documenti di progettazione autorizzati. Non implementa le feature.
- **Orchestrator:** coordina i documenti comuni, le issue e l’integrazione. Non cambia unilateralmente le decisioni approvate.
- **Coder:** nel worktree assegnato puoi creare e cambiare codice, test, dipendenze, lockfile, migrazioni e configurazioni applicative necessari alla feature. Aggiorna il documento concordato in `docs/features/`. Non serve il permesso per singolo file. Specifiche, documenti generali, istruzioni degli agenti, profili, skill, segreti, CI/CD e infrastruttura sono protetti: segnala le esigenze all’Orchestrator. Nessun push diretto su `dev`.
- **Reviewer:** verifica senza modificare il prodotto. Può ripetere i test su una copia isolata della revisione candidata, senza credenziali di pubblicazione. Registra il verdetto sulla PR e sulla card.
- **Orchestrator Assistant:** sola diagnosi, nessuna modifica a repository, card o servizi.

Per file temporanei, log, screenshot, profili browser e dati di prova usa la directory privata assegnata alla run nel workspace. Solo gli artefatti richiesti dallo stack restano nei percorsi locali esclusi da Git, dentro la copia di lavoro. Conserva le prove necessarie prima di rimuovere i tuoi temporanei. Non toccare quelli delle altre run.

Prima della consegna controlla il diff e i file nuovi. Documenta cosa hai provato, su quale revisione e con quali limiti. Niente segreti o output temporanei nel commit. Richiedi la review solo dopo la CI obbligatoria positiva sulla revisione corrente. L’Orchestrator decide l’integrazione.

## Skill

Usa le skill già assegnate al ruolo. Non crearle, modificarle, installarle o eliminarle. Se manca una procedura utile, invia all’Orchestrator una proposta motivata per il registro centrale `code-factory-plus/docs/PROPOSTE-SKILL.md`. Non creare un registro nel prodotto. Un browser, un interprete o un programma da eseguire sono risorse dell’ambiente: non richiedono di per sé una nuova skill.
