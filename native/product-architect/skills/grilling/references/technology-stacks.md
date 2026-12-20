# Preferenze tecnologiche, non stack obbligatori

Applica **due criteri di pari peso**: coerenza con le tecnologie già utilizzate e proporzionalità di complessità, costi e risorse al problema. Non applicare un punteggio automatico. I requisiti verificabili e i vincoli del progetto vengono prima. Una preferenza non basta a giustificare un componente.

## Repertorio componibile

| Esigenza | Preferenze da considerare | Quando evitare il componente |
|---|---|---|
| Automazione, acquisizione, piccola utility | Python, dipendenze gestite con `uv` | Nessun framework web se non si serve un’applicazione web. |
| Dati | PostgreSQL per dati condivisi e accesso concorrente; SQLite per un archivio locale con scritture contenute | Non avviare un servizio database se un file soddisfa carico, durabilità, backup e ripristino. |
| Applicazione web, gestionale | Django, Admin e template Django; Tailwind per la UI | Non separare backend e frontend se i flussi funzionano bene lato server. |
| API e integrazioni | Django Ninja, OpenAPI; client generato quando utile | Non introdurre API separate per ogni pagina o una pipeline di generazione senza consumatori. |
| Interfaccia ricca | React, TypeScript, Vite, Tailwind; componenti shadcn, TanStack Query/Table secondo esigenza | Non scegliere una SPA solo per presentare formulari o tabelle semplici. |
| Lavori asincroni | Redis con RQ se serve una coda | Per un solo job occasionale valuta prima un comando pianificato. |
| Verifica | Ruff, test Django oppure pytest; per frontend TypeScript, typecheck e Vitest; GitHub Actions | Nei progetti esistenti riusa la suite: non imporre framework paralleli. |
| Esercizio | Ambiente riproducibile, Docker Compose e Caddy o hosting gestito quando opportuno | Non introdurre servizi permanenti, proxy o container senza una necessità operativa. |

La lista sintetizza le famiglie tecnologiche osservate in SalentoBici e CEROS. Non richiede di accedere ai due repository. Non importare vincoli, dati, versioni o credenziali da quei progetti. Per le versioni verifica supporto e compatibilità al momento della scelta e fissale nel progetto, non in questa lista.

## Metodo di selezione

1. Identifica il risultato minimo e i vincoli che spostano la scelta: carico, concorrenza, disponibilità, dati, dipendenze esterne, risorse e costo operativo. Non inventare carichi futuri per giustificare infrastruttura.
2. Su un prodotto esistente usa l’assetto attuale come termine di confronto. Una migrazione deve ripagare transizione, test e rischio di regressione. Su un nuovo progetto parti dalla soluzione minima sufficiente, non dalla tabella completa.
3. Dove plausibile confronta riuso di una libreria, estensione o fork con la soluzione minima. Per un candidato verifica su fonti primarie licenza e obblighi compatibili, provenienza, manutenzione, dipendenze, test, copertura dei flussi critici, costo di adattamento e aggiornamenti upstream. Scarta un fork se il debito di manutenzione assorbe il risparmio. Non presentare una verifica ineseguita come esito positivo.
4. Puoi scegliere un altro stack se migliora concretamente praticità, costo totale, affidabilità o riuso. Motiva il vantaggio rispetto alla migliore soluzione familiare. Se le opzioni sono equivalenti per costo e qualità, evita di introdurre tecnologie ulteriori.
5. Documenta su cosa si basa la scelta, cosa non serve, rischi, come verificarla e quale evento giustificherebbe un cambiamento. Per ogni servizio aggiunto indica necessità, impatto ricorrente e modalità di recupero. Distingui costi misurati, stimati e ignoti.

## Manutenzione da parte degli agenti

Pretendi interfacce esplicite, dipendenze fissate, configurazione riproducibile senza segreti nel codice, test del comportamento, diagnostica e istruzioni di ripristino proporzionate. Una nuova sessione deve poter avviare il progetto, riprodurre un difetto, verificare la correzione e ripristinare lo stato senza chiedere al committente come funziona il sistema.

**Esempio.** Un solo tracker scrive misure sullo stesso host, senza UI o accessi remoti. Valuta Python e SQLite con verifica di backup e ripristino. Non aggiungere Django, PostgreSQL, Redis o React per uniformità. Rivaluta la persistenza se cambiano gli scrittori concorrenti, il requisito di accesso remoto o le garanzie di disponibilità; non predisporre preventivamente la migrazione.
