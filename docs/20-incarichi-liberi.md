# Pilota privato · incarichi testuali senza catalogo

Il runner `tools/feature_flow.py` sostituisce **sul server** `/opt/cf-pilot/pilot_flow.py`. Il vecchio `tools/pilot_flow.py` resta storico, non installare entrambi come servizi. Usa lo stesso timer, lock, board e ledger (richiede l’ultima consegna con SHA, blob e numero test verificati). Dipendenze nuove: `feature_policy.py` in /opt/cf-pilot, aggiornamenti factory_control, pilot_acceptance e istruzioni `pilot-orchestrator-feature.md` nel solo Orchestrator. Il digest del controllo compare negli args per riconciliare il processo residente. Backup VPS `prefree` e `.cf-pre-automation/free-v1`: ripristinare insieme solo a ledger inattivo e compatibile; altrimenti sospendere e riconciliare prima.

## Uso

In una nuova conversazione Desktop dell’Orchestrator chiedere direttamente la modifica. Il modello specifica titolo e accettazione. `submit_feature` registra una card in attesa; il servizio verifica origine locale, richiesta e coerenza con il mandato. `await_feature` restituisce la ricevuta nel turno, non è una notifica push se la chat viene interrotta. Stato `serial_feature` e quota normal necessari. La prova CLI richiede un permesso temporaneo separato, digest SHA256 della sola richiesta normalizzata nel file amministrativo cli-test, validità 600 secondi. Nessun permesso permanente CLI.

## Limiti

Una funzione pura per incarico nella libreria di testo normalize.py e casi generati in test_normalize.py; niente I/O, dipendenze, altri progetti o variazioni alla CI. Test precedenti preservati. RED su almeno un nuovo caso; suite intera GREEN, sandbox e policy percorsi prima della pubblicazione. Al massimo due tentativi complessivi, inclusi rifiuti del Reviewer o CI negativa. Dopo aggiornamento branch solo fast-forward e nuova verifica sul nuovo SHA. Scritture dubbie: sospendere senza duplicare. `stopped` richiede riconciliazione, non è un via libera per una nuova esecuzione. La cronologia MCP espone le ultime 20 ricevute.

## Evidenza al rilascio

Suite factory 55 test. Su VPS: base 23/23, prova transitoria in Docker 3 fallimenti RED e 26/26 GREEN senza modificare il pilota. Nuovo processo residente; discovery Orchestrator 5 tool, Reviewer 3. Lettura di una ricevuta storica via await_feature. Questi controlli non provano il ciclo completo da Desktop né il secondo giro reale. Quota in pausa al rilascio.
