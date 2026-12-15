# 25 · Code Factory 2.0 — decisioni e programma di sostituzione del motore

**15 dicembre 2026 · Documento di progetto, non rilascio.** Questa è la direzione concordata per sostituire l’intero motore di esecuzione del pilota. Non autorizza di per sé sviluppo, accessi, acquisti, modifiche agli ambienti o pubblicazione. Le scelte consigliate sono indicate come tali. Il comportamento descritto è quello atteso, non una dichiarazione di funzionalità già disponibile.

## 1. Come si usa la Factory

**Il caso normale è un progetto esistente.** Se la persona dice «Aggiornami su XYZ» si identifica il repository corretto, si legge e si riferisce. Se il riferimento è ambiguo si chiede quale repository; se non si trova il progetto, non se ne crea un altro. Nessuna modifica al solo scopo di conoscerlo.

**Un progetto nuovo richiede una richiesta esplicita**, per esempio «Avviamo un nuovo progetto per XYZ chiamato ZXY». Non esiste una formula obbligatoria. Definire un nuovo progetto non autorizza automaticamente sviluppo, spese o pubblicazione. Identificare proprietario, nome e visibilità; non duplicare un repository esistente. Per i nuovi progetti il ramo di integrazione previsto è `dev`. Per quelli esistenti si rispettano i rami e le protezioni effettive, senza imporre `dev` o cambiare il ramo predefinito.

GitHub è la fonte di verità condivisa per i progetti: codice, documentazione approvata, richieste, decisioni di perimetro, PR, prove, revisioni e integrazioni. Hermes Kanban è lo strumento con cui Orchestrator organizza il lavoro autorizzato: dipendenze, priorità, assegnazioni, tentativi e blocchi. Non è un secondo elenco di tutte le idee del repository. Una chat non è l’archivio del progetto. Una card chiusa non dimostra l’integrazione.

## 2. Quattro responsabilità, senza altri agenti tecnici

| Ruolo | Compito e autonomia |
|---|---|
| Software Architect | Decide e motiva le scelte tecniche. Su un prodotto esistente ricostruisce architettura, dipendenze, contratti, vincoli e prove, partendo dalle fonti pertinenti. Conserva l’impianto; una migrazione o una riscrittura richiede una proposta separata. In Auto non delega alla persona le scelte tecniche ordinarie. |
| Orchestrator | Ricostruisce lo stato da GitHub e Kanban, riconosce le attività umane, organizza issue, card, dipendenze, revisioni e ordine di integrazione. Risolve piccoli difetti e semplificazioni attraverso il Coder entro il mandato. Riporta all’Architect le decisioni architetturali e alla persona gli ampliamenti di perimetro. |
| Coder | Produce codice, test, configurazione applicativa, migrazioni, dipendenze riproducibili, documentazione pertinente e PR. Si riusa lo stesso profilo anche in più sessioni, con contesti e copie di lavoro isolati. Non si approva il lavoro. |
| Reviewer | Verifica criteri, diff e prove in una sessione indipendente sulla revisione esatta dopo i controlli previsti. Può rivedere anche PR umane. Non riscrive il lavoro che giudica e non esegue il merge. |

Il supervisore storico non acquista una funzione tecnica nella catena. Curator-admin mantiene la Factory: non è un passaggio ordinario per aprire un progetto o integrarne una feature. Il deploy applicativo resta esterno. Più sessioni non significa parallelismo illimitato.

## 3. Dall’appunto all’incarico

### Quando chiedi «Aggiornami su questo progetto»

1. Orchestrator legge il repository indicato. Al primo aggiornamento ricostruisce il lavoro aperto; ai successivi esamina issue nuove, riaperte o modificate, discussioni rilevanti, assegnazioni, PR, CI, merge e blocchi dall’ultimo riscontro attendibile. Non confonde una lettura parziale con assenza di novità.
2. Distingue risultati integrati, lavori in corso, interventi umani, impedimenti e appunti da discutere. Raggruppa duplicati o richieste sovrapposte, segnala incompatibilità e richieste già soddisfatte. Conserva il collegamento alle issue originali.
3. Per ogni decisione necessaria propone il risultato atteso, l’alternativa più semplice, l’impatto e una raccomandazione. Chiede alla persona il comportamento desiderato, la priorità e i limiti, non di progettare la soluzione tecnica. È possibile accettare, precisare, unire, rinviare o scartare più richieste con una risposta.
4. La richiesta di aggiornamento è in sola lettura: non crea card, non modifica GitHub, non assegna il Coder e non avvia modelli in background per ogni issue aperta. Questo non sospende la sorveglianza dei lavori già autorizzati.

### Quando diventa lavoro

- Una issue scritta dal titolare o da un collaboratore è inizialmente un appunto. Non è un comando. Nessun automatismo conseguente alla sola apertura, modifica o assegnazione.
- Dopo il confronto, si precisa sull’issue esistente ciò che è concordato: obiettivo, confini, criteri di accettazione, eventuali dipendenze e riferimenti. Una richiesta ampia si può scomporre in sotto-issue verificabili. Non moltiplicare inutilmente le issue o le PR.
- `factory:approved` è il segnale esplicito alternativo da GitHub per una richiesta già chiarita. Verificare chi l’ha applicata, che fosse autorizzato e quale contenuto sia stato approvato. Non è obbligatorio per chi approva un piano in chat. Un’etichetta preesistente non copre modifiche sostanziali successive, requisiti mancanti o conflitti con il mandato. In caso di dubbio si torna alla discussione, senza avviare lo sviluppo.
- Per i piani già approvati non si chiede nuovamente il consenso per ogni card. Approvare una specifica per pianificare, autorizzare il lavoro e autorizzare il merge sono decisioni distinte. I riscontri operativi rimangono separati dai testi modificabili dagli agenti.
- Per ogni unità verificabile presa in carico: issue GitHub ↔ card Hermes ↔ branch e PR. Chiave stabile per repository e issue. Una correzione aggiorna lo stesso lavoro, non apre una catena di duplicati. Se una persona ha già preso in carico la richiesta, Orchestrator si coordina con lei, non assegna lo stesso lavoro al Coder. Dopo un merge verifica il ramo, il commit e l’esito dell’issue; non presume la chiusura automatica.

**Esempio di confine.** Se il filtro di una lista già prevista non rispetta la selezione, Orchestrator può farlo correggere nel lavoro autorizzato. Se una issue propone di aggiungere permessi per gruppo, si chiarisce prima il requisito. Una semplificazione non deve eliminare comportamenti approvati, cambiare contratti, introdurre spese o espandere la feature. La dimensione della modifica non determina da sola il mandato.

## 4. PR e collaborazione umana

Le PR restano leggibili e utilizzabili anche in assenza della Factory. Indicare cosa cambia, perché, come verificarlo, prove e limiti, riferimenti a issue e card. Mantenere le identità tecniche di consegna e review distinte. Nel testo della PR e del verdetto indicare per i contributi AI il ruolo, il modello effettivamente utilizzato e, quando verificabile, il livello di ragionamento richiesto (`reasoning_effort`). Se cambiano fra i giri, attribuirli alla revisione pertinente. Non dedurre dati assenti dal profilo, non pubblicare ragionamenti interni o chat e non attribuire il lavoro umano all’AI.

Per le **PR umane**, la Factory può effettuare la review; il titolare guida il merge da GitHub. Orchestrator osserva l’esito e aggiorna le dipendenze. Per le PR della Factory, l’integrazione automatica richiede un mandato esplicito che la comprenda e controlli validi sulla revisione corrente. In assenza di tale mandato si attende il titolare. Una nuova revisione invalida la precedente autorizzazione tecnica alla review; una modifica sostanziale del perimetro richiede una nuova decisione di prodotto.

## 5. Documentazione di progetto e accessi

**Decisione:** `codefactorydata/` interna e versionata nel repository del prodotto. Solo file specifici della Factory che servono davvero. Se esistono già documenti di progetto si rimanda alle fonti, senza duplicarle. Non sovrascrivere istruzioni, struttura o documentazione del team. Nessun segreto, log operativo, database, trascrizione, stato privato, skill o copia dell’infrastruttura nel prodotto.

**Scelta consigliata per il ramo:** cartella nel normale albero del progetto, non ramo permanente separato. La revisione del codice contiene le istruzioni pertinenti. Cambi documentali indipendenti possono usare un ramo temporaneo e una PR solo documentale. Una modifica del prodotto che cambia anche le istruzioni mantiene codice e indicazioni coerenti nella stessa revisione, rispettando le responsabilità di scrittura. Un ramo permanente richiederebbe una seconda associazione fra versioni; non fornisce riservatezza. Il caricamento della cartella da una nuova sessione va collaudato, non presunto.

**GitHub:** il titolare gestisce personalmente l’eventuale estensione della visibilità a tutti i repository e della facoltà di crearli. Nessun cambio di chiavi o permessi è implicato da questo documento. Visibilità non equivale a presa in carico. Un incarico resta limitato a repository, operazioni e ruolo autorizzati. La creazione è separata dai permessi ordinari di sviluppo e review. Nessun accesso amministrativo generale agli agenti.

## 6. Programma di sostituzione integrale del motore

Il pilota aveva trasformato una dimostrazione Python in un vincolo generale: generazione JSON, percorsi e test prefissati, repository fisso, coordinamento duplicato. Il mandato originario richiedeva invece autonomia del Coder in isolamento e controlli pertinenti al singolo prodotto. Si sostituisce il motore; non si perde il materiale utile e non si aggiungono ricette per stack.

| Fase | Risultato da ottenere | Prova per avanzare |
|---|---|---|
| 0. Conservare il pilota | Archiviare nel repository della Factory, sotto `archive/engine-v1/`, sorgenti, integrazioni, servizi, test, documenti, differenze locali e versione installata. Documentare limiti, motivazione, mappa dei percorsi, hash e ripristino; escludere segreti e dati operativi privati. | Inventario confrontato con VPS e Git, ripristino isolato verificato, nessun import o avvio automatico dall’archivio. Base di riscontro: `fbadcc6`; ultimo checkout pilota osservato: `bf62588`, inclusi i commit locali `00db74a` e `bf62588`. Ricontrollare prima della copia. |
| 1. Provare il Coder prima di costruire altro | In ambiente isolato, su una feature non ideata per il pilota, il Coder usa strumenti reali, prepara dipendenze e servizi, scrive file e testa il risultato. | Nessun adattatore che ricostruisce file da JSON. Nuova sessione in grado di riprendere dal repository. Se fallisce, fermare l’investimento e documentare il limite. |
| 2. Ripristinare la regia nativa | Un solo dispatcher per board. Orchestrator governa le decisioni, Hermes gestisce il lavoro. L’integrazione fidata controlla ammissione, identità, risorse, ricevute ed effetti esterni. | Passaggio reale Coder → CI → Reviewer → correzione sulla stessa PR, senza perdere il lavoro dopo un’interruzione. Nessuna sovrapposizione con l’esecutore precedente. |
| 3. Adottare e creare progetti | Esercitare sia un repository esistente con convenzioni proprie sia un progetto nuovo richiesto esplicitamente. | Nessuna riscrittura iniziale, nessuna creazione implicita, documenti coerenti, accessi separati e nessun intervento ordinario di curator-admin. |
| 4. Integrare GitHub e collaborazione | Applicare la distinzione appunto/incarico, la tracciabilità e il controllo del merge. | Verificare issue incompleta, duplicata, modificata dopo approvazione, contributo umano in corso, PR umana e integrazione verificata sul ramo corretto. |
| 5. Rendere osservabili gli esiti | Esporre a Orchestrator stato, prova, orario, blocco e decisione richiesta, anche prima dell’ammissione. Distinguere difetto di prodotto da guasto tecnico. | Un rifiuto non appare come attesa; un servizio sano non nasconde un lavoro fermo. Nessuna doppia esecuzione o consumo di un giro funzionale per un guasto di ambiente. |
| 6. Collaudare e sostituire | Riprendere gli scenari A01–A48 di `docs/06-verifiche.md` e le prove aggiuntive sopra. Operare su prodotti diversi con lo stesso motore. | Prova completa fino alla consegna verificata su progetti eterogenei, comprese review e ripresa. Solo dopo riconciliazione, backup e autorizzazione al passaggio, sostituire l’esecutore in servizio con possibilità di rientro. |

**Non confondere il programma con la sua esecuzione.** Il salvataggio di questo documento non archivia né disattiva il pilota, non sposta card, non crea repository e non riavvia homechore.