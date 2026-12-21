# Code Factory + · Fase 3 — dall’incarico al rilascio

**Revisione F3.2 · nomenclatura nativa · Full · specifica candidata, non attestazione di esercizio.** Base del motore: `8cee05541f9de467f741666865bf63d7e71e7d90`. Le decisioni successive all’handoff prevalgono sulle alternative discusse. Una specifica non conferisce accesso né vale come mandato di sviluppo di un prodotto.

[Decisioni, alternative e stato delle prove](Code-Factory.md) · [Profili nativi](../native/README.md)

## Problema

La [progettazione](26-progettazione-e-piano.md) e la [pubblicazione delle issue](27-issue-da-piano.md) si fermano prima dell’esecuzione. Il titolare vuole affidare un piano o parte di esso, non fare review di codice. Vuole provare una versione stabile, descrivere ciò che osserva e poter risalire al lavoro che ha prodotto il comportamento. La Factory deve procedere anche senza il client aperto e senza confondere progetti o privilegi.

## Soluzione e indice per il coordinatore

1. Usare `product-architect` (Product Architect), `technical-lead` (Technical Lead), `issue-lead` (Issue Lead). Un solo profilo logico Issue Lead, una sessione per incarico. Il Technical Lead decide il lavoro; l’Issue Lead lo governa, non lo ridefinisce. Nessuna dipendenza operativa da profili amministrativi.
2. Ingresso: revisione di progetto approvata, piano e issue pubblicate, mandato distinto. Vedi F01–F03. GitHub è la fonte condivisa. Hermes Kanban esegue soltanto incarichi pronti, non replica il backlog.
3. Produzione: F04–F08. Kanban avvia l’Issue Lead. L’Issue Lead avvia direttamente i tre specialisti Codex CLI e ne riceve gli esiti, senza card intermedie. Sessioni in sequenza, contesti e container nuovi, nessuna delega libera. Git conserva i risultati intermedi. La revisione tecnica riguarda una candidata precisa.
4. Integrazione e osservabilità: F09–F13. Chiude il lavoro il risultato verificato in `dev`, non la fine di una CLI o di una card. Staging e produzione sono decisioni umane distinte.
5. Migrazione e rientro: F14. Il rilascio della Factory non è governato dai mandati conferiti per i prodotti.

## Storie utente

1. Come titolare voglio avviare un piano definito o un suo sottoinsieme e interrogarne lo stato senza generare lavoro.
2. Come Technical Lead voglio consegnare incarichi indipendenti in parallelo e sbloccare soltanto dipendenze realmente soddisfatte.
3. Come Issue Lead voglio verificare prima le condizioni di lavoro, poi gli artefatti, mantenendo contesti leggeri e separati.
4. Come titolare voglio test scritti separatamente, review riproducibile, correzioni limitate e nessuna autocertificazione.
5. Come titolare voglio sospendere o riprendere un progetto senza perdere gli altri; una disconnessione non deve duplicare la lavorazione.
6. Come Product Architect voglio ricostruire la versione osservata, il comportamento atteso, le PR pertinenti e le eventuali correzioni successive.
7. Come titolare voglio collaudare un insieme stabile di funzionalità e decidere le promozioni senza esaminare le singole PR tecniche.
8. Come amministratore voglio distinguere un difetto del motore da un problema di migrazione e recuperare l’installazione precedente.

## Criteri di accettazione

### F01 · Mandato esplicito (storia 1)

- A piano pubblicato, chiedere un aggiornamento non crea assegnazioni, card, branch o PR. Un commento, un’etichetta, un log, una issue modificata o una conferma di pubblicazione non avviano nulla.
- Technical Lead verifica repository e identità, piano, revisione, issue e dipendenze, conflitti, PR e lavoro umano; presenta contenuto, esclusioni, controlli, destinazione `dev` e limiti. Solo conferma separata del titolare nel canale Technical Lead, vincolata al riepilogo esatto, ammette il lavoro e l’integrazione in `dev`. Un mandato persistente non copre nuove richieste, modifiche sostanziali né prerequisiti esclusi. Rifiutare riuso e conferma proveniente da altro ruolo o sessione. Non modificare retroattivamente il piano.

### F02 · Dispatch (storie 1–2)

- Una board per progetto, una sola esecuzione attiva per identità stabile repository/issue. Un solo dispatcher responsabile di ciascuna board. Non importare il grafo GitHub. Due issue indipendenti possono partire insieme sullo stesso progetto o su due diversi; una terza attende. Limite complessivo iniziale configurabile: due incarichi. Un evento duplicato non genera una seconda card attiva o un secondo autore concorrente.
- Se il prerequisito è segnato chiuso ma manca la modifica in `dev`, non avviare. Integrare e verificare il risultato, poi verificare che la base del successore lo contenga. Una PR già presa in carico da una persona non viene duplicata.

### F03 · Isolamento e ammissione (storie 2–3)

- Ogni incarico ha un clone Git indipendente e una nuova sessione dello stesso profilo. Nessuna lettura della memoria, credenziali, workspace, dati di altri progetti o altre sessioni. Nessun apprendimento persistente condiviso. Prove negative anche da shell. Uno stato non verificabile non abilita la lavorazione.
- Ogni specialista riceve una copia isolata dalla revisione identificata in un nuovo container Docker, senza privilegi host, socket Docker, home condivise, dati reali, credenziali GitHub di scrittura o segreti di produzione. Solo canali provider e risorse necessari, con autenticazione separata dal codice eseguito. Servizi, database e file temporanei dedicati. Cancellare una lavorazione non altera altre copie, repository remoto o Factory.
- Skill proprie del fornitore con provenienza verificata e skill approvate, consultabili liberamente su richiesta e in sola lettura. Non ammettere skill, hook, plugin o configurazioni non affidabili da un prodotto. Nessuna installazione autonoma. Modello ed effort configurabili per incarico dal Technical Lead, non dal worker.

### F04 · Test (storie 3–4)

- La prima CLI riceve l’issue originale completa, specifiche pertinenti, contratti pubblici e istruzioni di ruolo, non riassunti sostitutivi o chat. Deriva casi osservabili ed esiti da requisiti approvati, compresi limiti ed errori. Conservare una revisione Git locale dei test e provarla sulla base: quando applicabile deve fallire per il comportamento assente, non per dipendenze rotte. Usare verifiche pertinenti per modifiche non funzionali.
- Tutti i test sono visibili. Il Developer non li elimina, indebolisce o disabilita, neppure cambiando la configurazione; può aggiungere test propri. Nessun insieme nascosto. Contestazione motivata all’Issue Lead: rimandare al Test Engineer un test errato, al Developer un difetto, al Product Architect tramite Technical Lead una specifica ambigua. Ripetere le verifiche dopo una variazione.

### F05 · Implementazione (storie 3–4)

- Una seconda CLI indipendente riceve la stessa issue e la revisione con i test. Modifica nel solo incarico, esegue test e debugging, non altera i documenti As Designed. Consegna mediante Git locale. L’Issue Lead verifica diff, test protetti, file nuovi e revisione. Vietato dedurre il completamento da messaggi, file Markdown, JSON o log della CLI.
- Codice comprensibile per struttura e nomi. Niente commenti narrativi; ammettere motivazioni non deducibili e annotate solo se verificabili, licenze e direttive necessarie. Non imporre documenti As Built separati né diari di sessione. Conservare i documenti effettivamente necessari all’uso e alla manutenzione.

### F06 · Review (storia 4)

- Terza CLI, ambiente pulito senza processi, dipendenze installate o dati ereditati. Ricostruire da manifest e istruzioni del prodotto; un requisito installato a mano dal Developer deve emergere. Verificare codice e test contro specifiche, cercare un controesempio e ripetere le prove. Il Reviewer non modifica la candidata. Distinguere difetti, impossibilità di verifica e problemi ambientali.
- Il verdetto indipendente si riferisce alla revisione esatta, all’incarico e all’esecuzione. L’Issue Lead non lo modifica né lo trasforma in approvazione ripetendo la stessa review. Non equivale a un’approvazione formale richiesta da GitHub. Correzione ⇒ nuova revisione, nuove prove e nuovo verdetto.

### F07 · Correzioni e drift (storie 3–4)

- Una review negativa raccoglie i rilievi in un solo giro. Massimo due correzioni automatiche dopo la prima valutazione; alla terza negativa escalation al Technical Lead, anche prima se non c’è progresso o manca una decisione. Debugging interno, guasto infrastrutturale e attesa quota non consumano giri funzionali. Non azzerare il limite con il riavvio di una CLI.
- Prima del merge correggere nella stessa lavorazione e PR. L’Issue Lead segnala difformità pregresse con atteso, osservato, prova, riferimenti e impatto senza estendere il mandato. Bloccare la sola parte dipendente quando necessario. Un requisito futuro non è drift.

### F08 · Recupero (storie 3–5)

- Alla quota esaurita attendere il reset senza cambiare provider o sostenere altra spesa. Se manca un esito, verificare processo, revisioni e risultati. Non lanciare un secondo esecutore se il precedente può ancora scrivere. Riprendere lo stesso harness se la sessione o il lavoro sono attendibili, chiedere verifica e completamento se appare finito; altrimenti scartare solo il tentativo e ripartire dall’ultima base verificata. Se la proprietà è incerta, sospendere e segnalare. Nessuna migrazione di sessioni fra harness.

### F09 · Consegna e firma (storie 3–4, 6)

- Dopo le prove locali e la review positiva, pubblicare solo la candidata autorizzata. Una sola PR di prodotto per modifica verso `dev`, aggiornata e riletta dopo ogni variazione; la punta deve coincidere con quella valutata. Se l’effetto di una scrittura è incerto, riconciliare su GitHub prima di ripetere.
- Corpo As Built: area funzionale, comportamento osservabile, issue, requisiti, componenti, prove, limiti ed eventuali deroghe con motivazione e condizione di rimozione. In fondo: **Scritto da: HERMES Agent “issue-lead”** e contributi Test Engineer, Developer, Code Reviewer; harness, modello effettivo ed effort richiesto per ciascuno, cambi per revisione e dati ignoti dichiarati. Dopo la migrazione usare il nome reale. Nessuna conversazione, segreto o ragionamento interno. È un indice storico, non una prova.

### F10 · Integrazione del prodotto (storie 2, 4, 6)

- Il Technical Lead confronta le deroghe con quelle ricorrenti nelle PR pertinenti. Richiede semplificazioni nel mandato, segnala il debito non bloccante, rinvia decisioni architetturali e blocca rischi concreti o deroghe di sicurezza. Nessun audit continuo né soglia di conteggio.
- Il Technical Lead verifica ed esegue direttamente il merge autorizzato, uno per progetto alla volta, esclusivamente su `dev`. Rileggere mandato, pausa, base, punta, controlli obbligatori, verdetto e protezioni. Prerequisiti mancanti o permessi non circoscrivibili ⇒ niente merge. Se cambia la base verificare la compatibilità; se cambia la candidata ripetere le prove. Niente bypass. Rileggere commit integrato, ramo e risultato prima della chiusura dell’issue; verificare anche la chiusura. Un esito Kanban non è un merge.

### F11 · Continuità e pausa (storie 1, 5)

- Eventi e riconciliazione nativa Hermes dei soli mandati attivi: provarne la copertura, non introdurre un secondo scheduler. Disconnettere il client, perdere un evento, duplicarlo e riavviare il coordinatore: riconciliare prima di proseguire, senza duplicati. In assenza di anomalie evitare cicli LLM periodici.
- Una pausa persistente impedisce nuovi incarichi, cicli di correzione e merge nel progetto. Lascia concludere il lavoro attivo entro i limiti ordinari, conserva le candidate e segnala anomalie senza aspettare indefinitamente. Distinguere pausa in corso e completata. Al riavvio mantenere la pausa; ripresa esplicita con verifica del mandato e della compatibilità. Altri progetti indipendenti.
- Notificare completamento, consegna pronta, pause concluse, decisioni necessarie e impedimenti gravi o non risolvibili; non ogni correzione o attesa temporanea.

### F12 · Promozione e rilascio (storia 7)

- A mandato completato preparare PR `dev` → `staging`, riepilogo, riferimenti e limiti. Aggiornare se cambia la candidata. Solo il titolare promuove e collauda; nessuna sorveglianza ordinaria del deploy di staging. Lo sviluppo può proseguire su `dev`. Correzioni ordinarie nella successiva promozione complessiva, non patch dirette in produzione.
- Solo a richiesta preparare PR `staging` → `main` sulla versione collaudata, segnalando differenze, migrazioni e rischi. Se staging è cambiato non estendere il collaudo. Merge umano. Distinguere sviluppo concluso, promozione, rilascio verificato, da verificare o fallito. Riscontrare versione servita e controlli funzionali pertinenti oppure artefatto distribuito per prodotti non web. Un merge da solo non prova il rilascio.

### F13 · Ritorno al Product Architect (storia 6)

- Partire dall’ambiente segnalato, non dalla punta odierna del ramo. Risalire alla versione, leggere PR integrate e issue anche chiuse, descrizioni complete, prove e requisiti; distinguere limiti di visibilità, modifiche superate, difetto riprodotto e ipotesi. Verificare se `dev` ha già la correzione. Dopo integrazione cercare duplicati e proporre un’unica issue collegata per un difetto confermato. Nessun incarico automatico fuori mandato. Le evoluzioni tornano alla progettazione.

### F14 · Migrazione del motore (storia 8)

- Per la candidata nativa con Product Architect, Technical Lead, Issue Lead e i tre ruoli CLI, allineare permessi, firme, verifiche del consenso, SOUL, riferimenti secondari, skill e cataloghi. Provare le fasi 1–3 in installazione separata, non copiare home, memorie o storico. Un solo responsabile per progetto. Nessun nuovo profilo Hermes per linguaggio o specialista. Non dismettere l’installazione precedente. Collaudo pre-merge della candidata distinta da distribuzione finale.

## Decisioni di realizzazione e verifica

Usare esclusivamente Hermes e GitHub tramite `gh` per coordinare la fase 3. Nessun programma, servizio, timer o registro aggiuntivo della Factory. Strumenti: Kanban per assegnazioni ed eventi, Git per revisioni locali, GitHub per issue, dipendenze e PR, Docker per isolare gli specialisti. Validare effettivo isolamento, gestione del ciclo dei processi, disponibilità ARM64, perimetro di scrittura e permessi non presidiati senza confidare nel solo prompt. Nessuna dipendenza obbligatoria dalle tecnologie di un singolo prodotto. Limiti di CPU, memoria, tempo e soglia del controllo periodico da misurare sul bersaglio prima di abilitarli; non sono soglie già collaudate.

Testare i confini pubblici e gli esiti, non il testo di un prompt. Casi minimi nel laboratorio privato: catena con biforcazione, lavoro concorrente su due progetti, tentativo fuori perimetro, contestazione di un test, review negativa, guasto di quota, pausa, riavvio, scrittura ambigua, ricostruzione e promozione. Una fixture non sostituisce un collaudo reale. Conservare esiti e revisione effettiva separati dall’approvazione.

## Esercizio e manutenzione

Seguire le [istruzioni di verifica](../native/README.md). Prima di attivare controllare dipendenze, identità, permessi, assenza di esecutori concorrenti, integrità dei cataloghi e rientro su versione e configurazione coerenti. Backup fuori dal repository. In caso di errore fermare il solo candidato, verificare l’assenza di processi residui e riesaminare gli effetti remoti prima della ripresa. Dopo una promozione verificare anche l’identità della versione in servizio. Non dichiarare attiva una funzione provata solo in locale.

## Esclusioni

Nessun GitHub Project, database parallelo del prodotto, agente aggiuntivo, test nascosto, archivio permanente di resoconti, selezione dinamica di provider, autoapprendimento persistente, deploy o rollback autonomo delle applicazioni, intervento sui repository reali per fare test, riattivazione del pilota storico o modifica retroattiva di ricevute. Non alterare protezioni per far passare il collaudo. Le fasi 1 e 2 esistenti non vengono sostituite da questo incremento.
