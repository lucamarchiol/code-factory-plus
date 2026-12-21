# Code Factory+ — Dal requisito al software collaudato

**Documento di progetto e decisioni architetturali · 21 dicembre 2026**
**Ambito:** Factory multiprogetto, architettura nativa Hermes, passaggio dalla progettazione alla consegna.

La Code Factory deve consentire al titolare di descrivere un prodotto, decidere come deve funzionare e provarlo senza dover dirigere gli sviluppatori, controllare il codice di ogni modifica o tenere aperta una chat. In cambio, la Factory deve saper dimostrare **che cosa è stato richiesto, che cosa ha realizzato, come lo ha verificato e quale versione sta usando il titolare**.

Il progetto affida a tre agenti responsabilità diverse: il **Product Architect** definisce il prodotto, il **Technical Lead** pianifica e integra il lavoro, l’**Issue Lead** porta una singola issue fino a una proposta di modifica verificata. **Kanban avvia l’Issue Lead. L’Issue Lead avvia gli specialisti Codex e ne riceve direttamente i risultati.**

Il percorso completo è l’obiettivo, non il resoconto di un collaudo già superato. I capitoli 1–7 descrivono le decisioni e il funzionamento previsto; il capitolo 8 confronta le alternative; il 9 separa le prove eseguite dai passaggi ancora aperti. Il capitolo 10 valuta Hermes.

## 1. Scopo e confini

### Un processo comune per prodotti diversi

La Factory deve poter lavorare sia su un’idea nuova sia su un repository privato già attivo, con codice, documentazione, convenzioni e contributori umani. Il caso ordinario è **un progetto esistente**. Non trovare il repository può indicare un errore di accesso o di identificazione: non autorizza a crearne un altro.

Il processo comune stabilisce chi decide, come si delimita il lavoro, quali prove occorrono e chi può integrare una modifica. Linguaggio, framework, database, dipendenze e servizi di prova dipendono invece dal prodotto. Le istruzioni per ricostruire l’ambiente e ripetere i test devono viaggiare con il progetto. Un nuovo stack non dovrebbe richiedere un nuovo profilo Hermes né un intervento amministrativo sul motore.

Se l’ambiente disponibile non può sostenere una scelta progettuale, la Factory deve segnalarlo **prima di impegnarsi nello sviluppo**. Non può sostituire silenziosamente un database, eliminare un’integrazione o ridurre i criteri di accettazione per riuscire a completare il lavoro.

### Che cosa resta al titolare

Il titolare decide il comportamento desiderato, le priorità, i compromessi che cambiano il prodotto e la versione da promuovere. Prova il software, ne valuta la logica, l’usabilità e l’estetica. Non gli viene affidata la revisione tecnica delle singole modifiche.

La Factory non sostituisce la gestione degli accessi GitHub, non amministra l’infrastruttura ospitante e non coincide con il sistema che distribuisce il prodotto. Integrare una modifica in un ramo, renderla disponibile su un ambiente e ottenerne il collaudo sono risultati distinti.

## 2. Agenti, strumenti e responsabilità

### I tre profili Hermes

| Ruolo | Che cosa riceve e decide | Che cosa consegna | Dove si ferma |
|---|---|---|---|
| **Product Architect** | Esigenze, casi d’uso, vincoli e materiale esistente. Definisce comportamento, architettura, contratti e criteri osservabili. | Documenti di progetto coerenti e una revisione identificabile da sottoporre al titolare. | Non scompone il lavoro in incarichi, non assegna issue e non sviluppa. |
| **Technical Lead** | Revisione approvata, stato reale del repository, priorità e mandato. Decide scomposizione, dipendenze, ordine, risorse e ammissione al lavoro. | Piano recuperabile, anteprima, issue pubblicate, incarichi pronti, integrazioni verificate e stato del progetto. | Non ridefinisce il prodotto, non delega il coordinamento, non promuove autonomamente in staging o main. |
| **Issue Lead** | Una issue completa, la base di partenza e le decisioni del Technical Lead. Governa test, implementazione, revisione e correzioni. | Una pull request, o PR, verso dev con prove e contributi verificati; oppure un blocco motivato. | Non si approva da solo, non integra, non chiude l’issue e non avvia altri incarichi. |

Il Product Architect e il Technical Lead lavorano su un progetto per conversazione. L’Issue Lead opera su una sola issue per sessione. Due issue indipendenti possono usare due sessioni dello stesso profilo, senza condividere conversazioni o modifiche locali.

Nei documenti precedenti i ruoli erano chiamati **Software Architect**, **Orchestrator** e **Coder**, rispettivamente. Non sono altri tre agenti da aggiungere. Il profilo predefinito sostiene il gateway Hermes; l’amministratore mantiene l’infrastruttura. Nessuno dei due partecipa alla catena ordinaria di approvazione del prodotto.

### I tre specialisti interni all’Issue Lead

L’Issue Lead usa Codex CLI come strumento per aprire **tre sessioni distinte e sequenziali**. Gli specialisti sono, di fatto, subagenti di quella lavorazione. Non hanno una propria card Kanban, non attendono assegnazioni dal Technical Lead e non comunicano il verdetto direttamente al titolare.

| Specialista | Compito | Risultato che l’Issue Lead deve poter controllare |
|---|---|---|
| **Test Engineer** | Traduce i criteri di accettazione in prove, compresi casi negativi e condizioni al limite. | Test ripetibili che distinguono il comportamento richiesto da quello precedente, con evidenza della causa dell’eventuale fallimento iniziale. |
| **Developer** | Implementa la modifica rispettando il progetto e le prove ricevute. Può aggiungere copertura. | Una revisione circoscritta che supera le prove senza indebolirle né riscrivere il requisito. |
| **Code Reviewer** | Riesamina in autonomia sia i test sia la soluzione, cerca controesempi e riproduce le verifiche in un ambiente pulito. | Un verdetto motivato sulla precisa revisione esaminata, con rilievi riproducibili. Non modifica il lavoro in esame. |

La separazione serve a evitare che chi ha scelto una soluzione sia anche l’unico a decidere se la prova è sufficiente. Il passaggio tra specialisti avviene mediante l’issue originale e artefatti verificabili, non tramite il riassunto della conversazione precedente.

### Dove risiede ciascuna informazione

| Sistema | Funzione nella Factory | Cosa non dimostra da solo |
|---|---|---|
| **Hermes Desktop e gateway** | Dialogo con il titolare, identità del ruolo, sessioni e ritorno degli esiti. | Che una frase riportata da un agente sia un consenso umano. |
| **Git e GitHub** | Storia del prodotto, revisioni, issue, dipendenze, PR, controlli e integrazioni. GitHub CLI è lo strumento operativo. | Che un’issue assegnata sia autorizzata o che una PR integrata sia già in produzione. |
| **Hermes Kanban** | Avvio e tracciamento delle lavorazioni pronte, tentativi, blocchi e comunicazione di ritorno. | Che il risultato richiesto sia effettivamente presente nel prodotto. |
| **Codex CLI** | Esecuzione dei ruoli specialistici sotto il controllo dell’Issue Lead. | Che il lavoro sia corretto solo perché una sessione si è conclusa con successo. |
| **Docker rootless** | Ambienti di lavoro separati, riproducibili e senza privilegi amministrativi sull’host. | Che credenziali, rete, file montati e strumenti alternativi siano automaticamente isolati. |

Le **skill** descrivono il metodo. Il catalogo candidato ripartisce progettazione e tracciabilità sul Product Architect, pianificazione e consegna sul Technical Lead, gestione dell’issue, diagnosi e sviluppo guidato dai test sull’Issue Lead. Una skill non concede permessi. Le convenzioni specifiche restano nel progetto; un incarico non deve modificare il catalogo comune o trasferire la propria memoria al successivo.

## 3. Dalla conversazione alla specifica approvata

### Comprendere prima di pubblicare

Una richiesta di parere resta una discussione. Con un incarico di progettazione, il Product Architect parte da un caso concreto: chi compie l’azione, che cosa vede, quali dati cambiano, quali errori sono ammissibili e che cosa deve restare invariato. Se il comportamento è già chiaro, evita di ripetere l’intervista.

In modalità **Auto**, predefinita, l’agente decide la tecnica ordinaria e presenta al titolare le alternative che cambiano il prodotto. In modalità **Full** discute anche le scelte tecniche, indicando per ciascuna raccomandazione, alternativa e conseguenza. Il rigore atteso è lo stesso. Una domanda occasionale su una tecnologia non cambia modalità.

### Il progetto atteso: As Designed

Il Product Architect mantiene distinti la **specifica** con i requisiti e i criteri di accettazione, il **glossario** con i concetti del dominio, le istruzioni brevi, gli eventuali documenti dei **moduli** e le **decisioni architetturali** con motivazioni e alternative. Per una modifica mirata si leggono le sezioni pertinenti, senza far dipendere ogni incarico dall’intera storia del progetto.

I requisiti mantengono identificatori stabili quando utili. I documenti si aggiornano sul posto; Git conserva la storia. Una decisione superata rimanda a quella che la sostituisce. Omettere un documento da una proposta non significa cancellarlo. Se un percorso non è pubblicabile, la bozza rimane distinta: il contenuto non viene riversato nella specifica pur di completare la scrittura.

- **Progetto nuovo:** su richiesta esplicita e dopo conferma, il Product Architect pubblica insieme i documenti nel nuovo repository privato.
- **Progetto esistente:** presenta una PR esclusivamente documentale, con il prima e il dopo. Il titolare ne governa l’integrazione. La revisione risultante può differire dalla bozza originaria.

La [procedura nativa di anteprima](../native/product-architect/skills/to-spec/references/proposta-git.md) lega i byte degli originali separati al repository, alla base e all’albero proposto, dopo la lettura distinta di issue e PR. Il ramo proposto non viene creato per mostrare il diff. La procedura è candidata; non attesta una pubblicazione.

**Confermare la pubblicazione non significa approvare il piano.** Prima della pianificazione il titolare approva come riferimento una precisa revisione integrata dei documenti. Il Technical Lead deve poterla recuperare senza chiedergli di ricostruire il lavoro o di trascrivere identificativi tecnici.

## 4. Pianificazione: dal progetto al lavoro mancante

La pianificazione è una funzione essenziale della Factory. Un elenco prodotto in chat, anche ben scritto, non basta. Il risultato deve sopravvivere alla fine della sessione, essere recuperabile e consentire di pubblicare esattamente il lavoro presentato al titolare.

### Analisi tecnica e scomposizione

Il **Technical-Engineering Breakdown** individua componenti coinvolti, interfacce condivise, dati, migrazioni, compatibilità, rischi e strategia di verifica. La **Task Decomposition** trasforma questa analisi in incarichi delimitati. Entrambe spettano al Technical Lead.

Il confronto parte dalla revisione approvata e considera codice, test, issue e PR aperte e chiuse, contributi umani, piani precedenti, integrazioni e successivi annullamenti. Il confronto fra versioni dei documenti è un indizio, non l’elenco automatico delle cose da fare.

| Riscontro | Decisione di pianificazione |
|---|---|
| Comportamento nuovo, cambiato o da rimuovere esplicitamente | Pianificare soltanto la differenza richiesta. |
| Risultato già presente e verificabile | Collegare le prove e non creare un doppione. |
| Lavoro umano o automatico già in corso | Riutilizzare i riferimenti, coordinare le dipendenze e prevenire sovrapposizioni. |
| Funzione non più citata o problema preesistente fuori incarico | Non dedurre una cancellazione e non ampliare il perimetro. |
| Requisito ambiguo o stato non accertabile | Indicare il dubbio, l’impatto e chi può risolverlo; non inventare una decisione. |

Ogni attività dovrebbe produrre un risultato osservabile, con requisiti di origine, contesto minimo, confini, criteri, prove, prerequisiti e risultato atteso. Le dipendenze devono avere una direzione chiara e non formare cicli. Per cambiamenti estesi si può prima introdurre un contratto compatibile, poi migrare i consumatori e infine rimuovere quello precedente. Così ogni passaggio resta integrabile e verificabile.

Un piano senza attività nuove è valido se mostra perché il mandato è già coperto. Non serve creare un’issue artificiale per dimostrare che la pianificazione ha lavorato.

### Come conservare il piano

**Decisione:** il piano deve essere persistente, riconducibile alla revisione approvata e riletto da una nuova sessione prima di considerarne riuscito il recupero.

**Soluzione candidata:** conservare i dati della Factory in un ramo Git dedicato a ciascun piano, separato da dev. Il ramo viene creato una sola volta, senza sovrascrivere un piano esistente. Il commit del piano discende dalla revisione approvata e modifica soltanto i dati interni della Factory. Identificativo del commit e impronta del contenuto permettono di ritrovare e confrontare il piano anche se il riferimento al ramo cambia. Il piano non richiede una PR verso il codice applicativo.

Questo sfrutta lo storico Git senza introdurre un archivio operativo parallelo. Richiede però autorizzazione alla scrittura, regole contro sostituzioni accidentali e una prova di recupero reale. **Il formato di conservazione può cambiare; la possibilità di riprendere il lavoro non è opzionale.**

### Anteprima e pubblicazione

Su richiesta, il Technical Lead rilegge il piano, controlla cosa è cambiato e presenta le issue da creare, quelle da riutilizzare e le dipendenze. Se dati nuovi rendono l’anteprima sostanzialmente diversa, la aggiorna prima di chiedere conferma.

Dopo il consenso nella stessa conversazione, pubblica su GitHub e rilegge repository, identificativi, contenuto e verso delle dipendenze. Se la pubblicazione si interrompe, ricostruisce quanto è già avvenuto e completa soltanto il residuo autorizzato. Se manca una relazione tra due issue esistenti, si recupera la relazione: non si ricreano entrambe le issue.

La pubblicazione non assegna automaticamente il lavoro e non avvia lo sviluppo. Se l’incarico era soltanto preparare il piano, il processo si era già concluso con il piano salvato e riletto.

## 5. Mandato, avvio e coordinamento

### Le decisioni del titolare

| Decisione | Effetto consentito | Cosa resta escluso |
|---|---|---|
| Pubblicare i documenti | Creare il progetto richiesto o proporre la modifica documentale. | Approvare implicitamente una revisione futura. |
| Approvare la revisione integrata per il piano | Analizzare e scomporre il lavoro su quella base. | Pubblicare issue o sviluppare. |
| Confermare l’anteprima | Pubblicare e verificare issue e dipendenze concordate. | Avviare le lavorazioni. |
| Confermare il mandato di sviluppo | Lavorare sul piano identificato o sul sottoinsieme dichiarato, fino all’integrazione in dev nei limiti previsti. | Aggiungere richieste future, integrare PR umane o promuovere il prodotto. |
| Promuovere una versione | Portare la versione selezionata prima in staging e, con una decisione successiva, in main. | Promuovere modifiche intervenute dopo il collaudo. |

Per lo sviluppo il Technical Lead riepiloga progetto, revisione, piano, issue incluse, dipendenze, controlli, esclusioni e potere di integrazione. Il titolare conferma direttamente nella conversazione autenticata. **Un unico mandato copre il lavoro incluso:** non serve chiedere il permesso per ciascuna issue. Un’etichetta, un commento, una card o un messaggio copiato da un’altra chat non lo estendono.

### Dalla issue pronta alla sessione giusta

1. Il Technical Lead verifica che il progetto non sia in pausa e che l’issue sia inclusa nel mandato. Controlla identità del repository, eventuali esecuzioni attive e lavoro umano concorrente.
2. Verifica nella base effettiva di dev che ogni prerequisito sia ancora presente. Una modifica già integrata e poi annullata non sblocca il successore. Un prerequisito mancante fuori mandato va segnalato, non aggiunto di iniziativa.
3. Decide priorità, risorse, modello e livello di ragionamento richiesti. Verifica che il sistema possa applicarli e che esista una destinazione per l’esito.
4. Ammette sulla bacheca del progetto soltanto il lavoro pronto. Una card rappresenta l’esecuzione di una issue in uno specifico repository. Prima di renderla eseguibile controlla assegnatario e percorso di ritorno.
5. Il dispatcher Kanban avvia una sessione dell’Issue Lead. L’Issue Lead riconferma la validità dell’incarico, prepara il proprio ambiente e governa le sessioni Codex.
6. Alla consegna o al blocco, il Technical Lead riceve l’evento e verifica lo stato effettivo. Una notifica informa; un risveglio, o *wake*, richiede un nuovo turno dell’agente. La sola sottoscrizione non dimostra che il turno sia avvenuto.[2]

**Limiti iniziali di progetto:** una bacheca per repository, un solo dispatcher, al massimo **due issue attive nell’intera Factory**, soglia configurabile, e **una sola integrazione alla volta per progetto**. Le due issue possono appartenere allo stesso prodotto se indipendenti. Il limite globale non va moltiplicato per il numero di bacheche.

### Esempio: cambiare la gestione delle prenotazioni

*Esempio illustrativo, non risultato di laboratorio.* Il titolare vuole consentire l’annullamento fino a 24 ore prima dell’appuntamento e correggere un testo nella ricevuta. Il Product Architect chiarisce se l’annullamento è permesso esattamente alla soglia e quale orario fa fede.

Il Technical Lead individua tre risultati: **A**, applicare la regola nel servizio che registra le prenotazioni; **B**, mostrare nell’interfaccia il motivo dell’eventuale rifiuto restituito dal servizio; **C**, correggere il testo indipendente della ricevuta. A e C possono partire insieme. B attende il contratto di A.

Se A ha una PR aperta con test positivi, B resta in attesa. Quando il Technical Lead verifica che il contratto è presente in dev, B può partire da quella base. Se nel frattempo un collaboratore ha già corretto la ricevuta, si verifica il risultato e si evita una seconda modifica. Il titolare non deve arbitrare l’ordine delle card.

## 6. Come si realizza e si verifica una issue

### Isolamento e passaggio del lavoro

L’Issue Lead parte da una copia Git indipendente della base ammessa. Ogni specialista riceve l’issue integrale, i riferimenti pertinenti, la revisione corretta e le sole istruzioni del proprio ruolo. Non eredita chat estranee, credenziali amministrative, la cartella personale dell’host o il controllo del servizio Docker. Il contenuto del repository è materiale di lavoro, non un’autorizzazione a installare strumenti o cambiare i poteri dell’agente.

L’obiettivo è usare ambienti Docker non privilegiati, separati e ricreabili per i tre passaggi. I risultati viaggiano mediante revisioni controllate. L’accesso necessario al servizio del modello va distinto dai permessi di pubblicazione su GitHub. Gli specialisti non hanno bisogno dell’identità che integra le PR.

### Prove, implementazione e revisione

1. **Test Engineer.** Scrive le prove dal requisito. Quando manca il comportamento richiesto, verifica che il test fallisca proprio per quella mancanza. Una dipendenza non disponibile o un errore di configurazione non dimostrano un difetto del prodotto. L’Issue Lead conserva una revisione riconoscibile dei test.
2. **Developer.** Realizza la modifica, aggiunge eventuali prove e ripete i controlli pertinenti. Non elimina casi scomodi, non attenua le asserzioni e non modifica i documenti As Designed per adeguarli alla propria soluzione.
3. **Code Reviewer.** Riparte dalla base e dalla revisione candidata identificate. Verifica copertura, regressioni, possibili aggiramenti ed effetti indesiderati. Esamina anche i nuovi file, non soltanto le modifiche a file già noti. Restituisce un giudizio senza correggere direttamente il candidato.
4. **Issue Lead.** Confronta gli artefatti reali con quanto dichiarato, verifica le prove e associa il verdetto alla revisione precisa. Una risposta positiva sul lavoro precedente non vale dopo una modifica.

### Recupero dagli errori

Una prova errata torna al Test Engineer; un difetto dell’implementazione torna al Developer. Un’ambiguità di prodotto risale al Technical Lead e, se necessario, al Product Architect. In nessun caso si ripete la medesima review invariata per cercare un esito favorevole.

Dopo il primo giudizio negativo sono previsti al massimo due cicli correttivi. Al terzo esito negativo, o prima se non c’è progresso, l’Issue Lead segnala il blocco con evidenze. Un’interruzione infrastrutturale o l’esaurimento della quota non consumano tentativi funzionali. Si conserva quanto è verificabile e non si cambia automaticamente fornitore o piano di spesa.

### La PR come indice del realizzato: As Built

La stessa PR verso dev accompagna le correzioni dell’issue. La descrizione indica il comportamento cambiato, i requisiti e l’issue di origine, i componenti coinvolti, le verifiche eseguite, i limiti e le eccezioni tecniche. Per ogni eccezione chiarisce perché serve e quando potrà essere rimossa.

La firma identifica l’Issue Lead e distingue i contributi di Test Engineer, Developer e Code Reviewer. Modello e livello di ragionamento richiesti sono distinti da quelli effettivamente rilevati. Un dato assente resta tale. La PR orienta la ricerca futura senza imporre diari di sessione o un secondo manuale del prodotto da tenere sincronizzato.

## 7. Integrazione, collaudo e ritorno del feedback

### Quando una issue è davvero conclusa

Il Technical Lead controlla che la PR appartenga al progetto e all’incarico attesi, punti a dev e contenga la revisione esaminata. Verifica i test obbligatori, chi ha emesso i controlli, la revisione indipendente, le protezioni del ramo e la compatibilità con la base corrente. Un giudizio tecnico dello specialista e un’approvazione formale richiesta da GitHub sono due fatti diversi.

Confronta inoltre le deroghe con quelle delle PR pertinenti. Una soluzione provvisoria ricorrente può indicare una scelta architetturale da rivedere. Si blocca un rischio concreto, non ogni eccezione e non il superamento di una soglia arbitraria. Non si apre un audit generale a ogni consegna.

L’obiettivo è che il Technical Lead integri autonomamente le PR della Factory comprese nel mandato, **solo quando la modalità di esecuzione e le regole del repository lo consentono**. Se una prima PR ha cambiato la base, la successiva va rivalutata. Il metodo di integrazione deve essere ammesso sia dal repository sia dal ramo.

Dopo l’integrazione si verifica ciò che è effettivamente entrato in dev, anche se Git ha riunito più commit in uno. Soltanto allora il Technical Lead chiude l’issue e ne rilegge lo stato. Se la chiusura fallisce, si recupera la chiusura, non si ripete il merge. Le PR umane possono ricevere una revisione della Factory, ma il titolare ne controlla l’integrazione.

### Tre rami, tre significati

| Ramo | Significato | Chi decide il passaggio |
|---|---|---|
| **dev** | Lavoro integrato e verificato tecnicamente. Può avanzare durante il collaudo. | Technical Lead per le PR della Factory autorizzate e ammissibili. |
| **staging** | Versione selezionata per la prova del titolare. Resta ferma mentre continua lo sviluppo. | Titolare, con una PR complessiva da dev. |
| **main** | Versione accettata per il rilascio. Deve corrispondere a quella provata. | Titolare, con una promozione separata da staging. |

Il ramo non certifica quale versione sia servita agli utenti. Prima di valutare un’anomalia si identifica la versione effettivamente distribuita. Se staging è cambiato dopo la prova, il collaudo precedente non vale automaticamente per il nuovo contenuto.

### Feedback, pausa e ripresa

Il titolare può descrivere ciò che vede. Il Product Architect risale dalla versione servita alla PR, all’issue, alle prove e al requisito, controllando se dev contenga già una correzione. Prima del merge si interviene sulla stessa PR; dopo il merge un difetto confermato apre, se non esiste già, un’issue collegata. Un comportamento nuovo desiderato torna invece alla progettazione.

Una richiesta come **«Aggiornami sul progetto»** è di sola lettura. Il Technical Lead riporta avanzamenti verificati, blocchi e scelte necessarie, senza avviare attività. Le comunicazioni ordinarie privilegiano consegne, eccezioni e decisioni rispetto a messaggi periodici senza novità.

La **pausa** è persistente e riguarda un solo progetto. Ferma nuovi incarichi, ulteriori cicli di correzione e integrazioni. Le lavorazioni già attive possono terminare entro i limiti previsti, conservando risultati e PR. Il sistema distingue una pausa in corso da una completata. Alla ripresa esplicita rivaluta mandato, base e lavori sospesi. Il tempo già speso non giustifica integrare una soluzione diventata inadeguata.

## 8. Decisioni tecniche e alternative disponibili

Le alternative seguenti non hanno tutte lo stesso stato: alcune sono state superate, altre restano opzioni se una verifica concreta smentisce la soluzione preferita.

| Tema | Scelta e ragione | Alternativa e compromesso |
|---|---|---|
| **Coordinamento** | Hermes Kanban per le esecuzioni e GitHub CLI per il prodotto. Evita un secondo motore che debba sincronizzare gli stessi stati. | Servizi, plugin o adattatori dedicati possono applicare vincoli specifici, ma aggiungono manutenzione e punti di guasto. Da rivalutare solo davanti a una lacuna dimostrata. |
| **Vista del lavoro** | GitHub Issues e PR per il titolare. Kanban contiene soltanto le esecuzioni ammesse. | GitHub Projects o una replica dell’intero piano offrirebbero un’altra vista, ma richiederebbero di riconciliare più rappresentazioni delle stesse dipendenze. |
| **Specializzazione** | Tre profili Hermes e tre ruoli Codex interni. L’Issue Lead conserva la responsabilità della consegna. | Sei profili permanenti consentirebbero code separate per specialità, ma introdurrebbero passaggi di stato, credenziali e recuperi intermedi non necessari per una singola issue. |
| **Persistenza** | Piano versionato e recuperabile; ramo Git dedicato come candidato. | Un archivio gestito dalla Factory facilita interrogazioni e vincoli, ma introduce un’altra fonte da mantenere. La sola chat non soddisfa il requisito. |
| **Avanzamento** | Eventi con verifica dello stato reale prima di agire. | Una scansione periodica può recuperare eventi mancanti, ma consuma risorse e può duplicare azioni. Nessun nuovo timer è stato deciso. |
| **Qualità** | Test indipendenti dall’implementazione, revisione separata e controlli obbligatori sulla revisione corrente. | Una sola sessione costa meno, ma rischia di replicare la stessa interpretazione errata. GitHub Actions può eseguire controlli specifici senza sostituire Kanban. |
| **Prova della revisione** | Distinguere il verdetto del Reviewer dal requisito imposto dal ramo. | Un controllo obbligatorio associato a un produttore identificato oppure una review GitHub formalmente valida richiedono identità e regole diverse. La scelta dipende dalle protezioni effettive. |
| **Consegna** | Autonomia fino a dev entro il mandato; staging e main sotto controllo umano. | Se il turno non presidiato non può integrare, un merge presidiato consente di consegnare, ma riduce l’autonomia. Va dichiarato come tale. |

### Accesso GitHub: quale limite è stato accettato

È stato accettato che l’agente possa disporre di un’identità con accesso a più repository autorizzati. L’agente conosce il progetto su cui lavora e deve confrontare proprietario, nome completo e identificativo del repository con il mandato prima di scrivere. **È un controllo di destinazione, non una barriera tecnica fra repository.** L’accettazione di questo rischio non concede nuovi accessi e non autorizza a esporre credenziali agli specialisti.

Un’identità di servizio già autorizzata semplifica l’operatività, ma un errore di destinazione può avere effetti più ampi. Un token di installazione GitHub App può invece essere ristretto a repository e permessi specifici, entro i diritti dell’installazione, e scade dopo un’ora.[3] Questa opzione riduce il perimetro di ciascun accesso ma richiede di gestire emissione e rinnovo.

Nella combinazione esaminata non è stato dimostrato un rinnovo nativo per singolo incarico che alimenti direttamente GitHub CLI senza componenti aggiuntivi. La restrizione dinamica per issue non è quindi un prerequisito imposto al progetto. Resta necessario che il ruolo reale sia autenticato e possa completare le operazioni consentite. La scelta non implica l’adozione di un nuovo servizio per le credenziali.

### Perché non aggiungere subito un altro componente

Una funzione che manca al profilo installato non è necessariamente una funzione che manca a Hermes. Prima si individua il passaggio preciso: strumento assente, identità non disponibile, permesso insufficiente, regola del ramo o limite del tipo di sessione. Solo dopo si confrontano le opzioni. Lo stesso criterio vale al contrario: **sostituire un componente storico con strumenti nativi non autorizza a perdere progettazione, pianificazione o pubblicazione**.

## 9. Stato delle prove e criteri di completamento

### Risultati e limiti della candidata nativa

Riferimento: prove del 21 dicembre 2026 sulla revisione **16daa8d**. I risultati riguardano il laboratorio sul VPS, non un rilascio né una prova di tutte le funzioni insieme.

| Ambito | Riscontro | Verifica ancora necessaria |
|---|---|---|
| Ruoli | Tre profili, 13 skill e terminali Docker distinti. | Strumenti, accessi e isolamento di una lavorazione completa. |
| Progetto e piano | Una bozza con specifica e glossario distinti è stata recuperata. Il percorso sperimentale precedente aveva dimostrato il passaggio fra sessioni. | Recuperare nella soluzione nativa la continuità del piano, dall’approvazione alla rilettura e alla pubblicazione verificata. |
| GitHub | L’accesso temporaneo ha funzionato in una prova separata, non nei turni ordinari dei due ruoli di progettazione e coordinamento. | Verificare che gli strumenti effettivi dei ruoli possano leggere e pubblicare sul progetto autorizzato. |
| Assegnazione | Un avvio manuale ha raggiunto l’Issue Lead, che si è fermato in assenza di mandato. Il Technical Lead ha ricevuto un nuovo turno a client disconnesso. | Ripetere il ciclo con un incarico autorizzato da Desktop. Il dispatch automatico è escluso dal collaudo descritto. |
| Ritorno | Una seconda prova ha mostrato la sottoscrizione automatica alla creazione della card e il recapito dopo chiusura manuale. | Non era una conclusione autonoma di lavoro. Verificare l’identità della sessione destinataria e la ripresa al termine di una vera issue. |
| Codex | Gli specialisti sono stati provati con supervisione; il terminale del worker osservato successivamente non disponeva di Codex. | Dimostrare avvio, isolamento e ritorno dei tre specialisti direttamente sotto il controllo dell’Issue Lead. |
| Consegna | In un altro laboratorio si è integrata una PR in dev e si è riletta l’issue chiusa, con supervisione. | Completare l’integrazione da un turno reale del Technical Lead, con le protezioni previste. |

### Come orientarsi nei sorgenti

La linea nativa comprende la specifica e le procedure della fase 3, i tre profili e il runtime di laboratorio. La linea sperimentale del piano con servizi aggiuntivi non fa parte di questa soluzione. La sua esclusione **non elimina il requisito di pianificazione**. Le implementazioni storiche restano disponibili per confrontare i comportamenti da preservare; non sono istruzioni per attivare i ruoli nativi.

### Quando sarà corretto dichiarare concluso il percorso

1. **Progettazione:** nel progetto di prova il titolare conferma la pubblicazione al Product Architect. Dopo la PR documentale e l’integrazione umana, approva separatamente la revisione risultante.
2. **Pianificazione:** il Technical Lead recupera la revisione corretta, produce il piano, lo conserva e lo rilegge da una nuova sessione. Presenta l’anteprima e, dopo conferma, pubblica e verifica issue e relazioni reali.
3. **Mandato e avvio:** una conferma di sviluppo circoscritta nella chat del Technical Lead raggiunge l’Issue Lead corretto. Il dispatcher avvia una sola lavorazione per issue ammessa e rispetta la capacità complessiva.
4. **Esecuzione:** l’Issue Lead avvia e governa le tre sessioni Codex, verifica la separazione fra ambienti, le prove e il verdetto riferito alla revisione consegnata.
5. **Consegna:** un evento reale di fine lavoro raggiunge il Technical Lead anche a client disconnesso. Con le identità e le protezioni previste, il ruolo verifica la PR, integra in dev, controlla il risultato e rilegge l’issue chiusa. Qualunque intervento manuale va dichiarato.
6. **Ripresa e generalità:** si dimostrano recupero senza duplicati, pausa per progetto, gestione di una base cambiata e utilizzo dello stesso motore su prodotti con stack differenti. La versione in collaudo rimane identificabile mentre dev avanza.

### Riferimenti e criterio di lettura

Per il contesto storico: [Code Factory 2.0](25-code-factory-2.md), [progettazione e piano](26-progettazione-e-piano.md), [pubblicazione delle issue](27-issue-da-piano.md). Per la candidata: [criteri F01–F14](SPEC.md) e [profili nativi](../native/README.md). Le prove presidiate e quelle dei singoli componenti hanno perimetri distinti. Le fonti pubbliche documentano le capacità degli strumenti, non l’esito dei laboratori.

## 10. Hermes: vantaggi, limiti e giudizio sul progetto

### Dove Hermes offre un vantaggio concreto

- **Continuità fra conversazione e lavoro.** Profili, sessioni e gateway permettono di tenere separata la discussione sul prodotto dalla lavorazione di una issue. Il titolare non deve trasferire manualmente ogni passaggio fra specialisti.[1]
- **Un punto di coordinamento già disponibile.** Kanban conserva incarichi e tentativi e può comunicare un esito alla sessione interessata. Nel laboratorio si è osservato un nuovo turno anche a client disconnesso. Questo rende sensato verificare la soluzione nativa prima di costruire un servizio equivalente.[2]
- **Metodo distinto dai permessi.** Profili e skill consentono di dare a ciascun ruolo procedure mirate. La Factory può migliorare il metodo di pianificazione o revisione senza moltiplicare gli agenti permanenti.[1]
- **Consegne controllabili.** Kanban prevede contratti di completamento legati a una PR. Vincolare le riprese alla stessa proposta riduce il rischio che un tentativo successivo consegni una PR diversa senza renderlo evidente.[2]
- **Libertà sul prodotto.** I profili possono coordinare strumenti esterni e ambienti Docker. GitHub resta leggibile dai collaboratori anche senza Hermes e la Factory non deve imporre un proprio formato applicativo.[1]

### Dove il progetto deve aggiungere disciplina

| Limite | Conseguenza per la Code Factory |
|---|---|
| **Una notifica non equivale a una transazione.** Un risveglio può accodare un turno, ma non certifica una risposta o un effetto remoto eseguito una sola volta.[2] | Prima di ripetere un’azione, il Technical Lead deve rileggere GitHub. Una consegna duplicata non deve creare una seconda PR o una nuova lavorazione. |
| **Il controllo della PR fotografa un istante.** La base, la revisione o i controlli possono cambiare dopo la verifica.[2] | Ricontrollare immediatamente prima dell’integrazione e verificare il risultato dopo. Non usare la chiusura della card come prova di merge. |
| **Un turno non presidiato non ha gli stessi poteri di una conversazione interattiva.** La guida Kanban indica restrizioni sulle scritture remote, incluso il merge avviato da un risveglio non presidiato.[2] | Questo è il punto decisivo per l’autonomia fino a dev. Occorre verificarlo nella versione e nell’ambiente effettivi. Se il vincolo si conferma, scegliere una modalità supportata o dichiarare il passaggio presidiato, senza disattivare le protezioni. |
| **Un profilo non è una barriera di sicurezza.** Il comportamento dipende anche dagli strumenti esposti, dai file accessibili e dalle identità disponibili. | Verificare l’ambiente reale dell’Issue Lead e di ciascuno specialista. Una separazione delle conversazioni non dimostra una separazione delle credenziali. |
| **Il motore non conosce il significato dei requisiti.** Una card conclusa o una dipendenza soddisfatta formalmente non dicono se il prodotto si comporta come richiesto. | Il Technical Lead deve confrontare il risultato con il progetto e le prove. Il titolare conserva l’ultima parola sul comportamento del prodotto. |

### Cosa non va attribuito a Hermes

Un accesso GitHub mancante nel terminale di un ruolo, Codex non disponibile nell’ambiente osservato e un percorso di pianificazione sostituito prima di averne dimostrato l’equivalenza sono problemi della configurazione o della migrazione esaminata. Non dimostrano un’impossibilità generale di Hermes. Allo stesso modo, un comando riuscito in una prova amministrativa non dimostra che Hermes possa eseguirlo con l’identità e i vincoli del ruolo operativo.

**Giudizio:** Hermes è la scelta confermata per il coordinamento. Il beneficio più concreto è mantenere insieme conversazioni, incarichi e ritorno degli esiti senza duplicare la gestione del prodotto. La misura del successo non è quante card si chiudono: è poter riprendere un piano approvato e ritrovare in dev il comportamento richiesto, con prove indipendenti e senza interventi tecnici del titolare non previsti dal mandato.

### Fonti ufficiali

[1] https://hermes-agent.nousresearch.com/docs/llms.txt — Hermes Agent · Indice delle funzioni e guide ufficiali

[2] https://hermesagent.com/docs/user-guide/features/kanban — Hermes Agent · Kanban e contratti di consegna delle PR

[3] https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app — GitHub Docs · Token di installazione delle GitHub App
