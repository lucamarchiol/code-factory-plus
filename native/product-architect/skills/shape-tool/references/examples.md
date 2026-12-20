# Dalla regola alla prova di accettazione

Prendi una sola operazione. Scrivi la regola in parole di dominio; sotto, esempi concreti con stato iniziale, azione ed esito visibile. Tieni separate le domande. Usa identificativi locali solo se facilitano i rimandi. Non occorrono una lavagna o una sintassi di test particolare.

**Operazione:** assegnare una bici a una prenotazione. **R1:** sono vietate le sovrapposizioni per la stessa bici. B7 è prenotata dalle 09:00 alle 12:00. B8 è libera. Non sono presenti altri vincoli noti.

| Caso | Richiesta | Esito rispetto a R1 |
|---|---|---|
| E1 | B7, 11:00–13:00 | Rifiutare, mantenere la prenotazione esistente |
| E2 | B8, 11:00–13:00 | Nessun conflitto sulla bici richiesta |
| Q1 | B7, 12:00–13:00 | Da decidere: il cambio può essere immediato? |

E1 ed E2 mettono alla prova il significato di «stessa bici». Q1 non è un test fallito: è una decisione mancante. Non introdurre un margine di manutenzione arbitrario. Se la persona conferma il cambio immediato, precisare R1 e sostituire Q1 con un esempio accettato. Se richiede un intervallo, definirne durata e decorrenza e verificare appena prima e al limite. Se ha già specificato il vincolo, non ripetere la domanda.

## Verifica incrociata

- Regola senza esempio: costruisci un caso a partire dai dati noti. Se devi inventare una politica per prevedere l’esito, fermati su quel punto.
- Esempio senza regola: cerca una condizione implicita o una contraddizione. Non trasformare una singola consuetudine in un obbligo generale.
- Due risultati diversi per lo stesso input: controlla stato iniziale, ruolo e momento. Se coincidono, presenta il conflitto con le fonti, senza scegliere in silenzio.
- Molte varianti sotto una sola regola: separa le condizioni indipendenti. Non espandere tutte le combinazioni senza motivo.

## Passaggio a `to-spec`

Esempio di criterio per E1: «Data B7 già prenotata 09:00–12:00, quando si richiede B7 per 11:00–13:00, la richiesta è rifiutata e la prenotazione iniziale rimane invariata». Il Issue Lead potrà provarlo senza dipendere da una struttura dati specifica. Riporta l’esito una sola volta nella specifica; l’indice per l’Technical Lead rimanda a quel criterio.
