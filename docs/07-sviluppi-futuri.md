# 07 · Sviluppi futuri

[Indice](../README.md) · [Verifiche e decisioni aperte](06-verifiche.md)

Proposte fuori dal perimetro iniziale. Non sono controlli attivi né prerequisiti per avviare la factory.

## F01 · Individuare codice inutilizzato e dipendenze obsolete

**Obiettivo:** ridurre il codice da mantenere e il contesto superfluo per gli agenti che lavoreranno sul progetto.

Valutare controlli deterministici in CI, specifici per lo stack, senza introdurre un agente permanente. Distinguere tre casi:

- funzioni, moduli o componenti apparentemente non utilizzati;
- dipendenze dichiarate ma non più necessarie;
- dipendenze ancora utilizzate ma obsolete o non più mantenute. La sola disponibilità di una versione più recente non è sufficiente per considerarle obsolete.

Partire con segnalazioni non bloccanti. Verificare i falsi positivi, in particolare per caricamenti dinamici, registrazioni implicite dei framework, comandi e API pubbliche. Segnalare le nuove anomalie senza ripubblicare a ogni PR l’intero arretrato.

**Criterio di adozione:** il controllo deve individuare un caso noto di codice o dipendenza inutilizzata senza segnalare come eliminabile un componente caricato dinamicamente. Valutare separatamente i criteri di obsolescenza e il costo di manutenzione delle eccezioni. Nessuna rimozione o aggiornamento automatico: ogni modifica segue il normale percorso di test e review.
