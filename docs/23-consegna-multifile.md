# Collegamento multifile del pilota

`feature_flow.py` installato come `pilot_flow.py` su hermes-100, stesso timer, lock, ledger e board. Nessun dispatcher concorrente: claim Kanban dell’esecutore seriale, non dispatch_once live. Flusso testuale conservato. Solo pilota privato su dev.

## Ammissione

Dopo approvazione della specifica in Desktop e piano bloccato (doc 22), l’amministratore esamina con `python3 -I -B /opt/cf-pilot/authorize_plan.py REVISIONE` il contenuto esatto e il digest del piano. Solo su mandato esplicito di sviluppo per quel piano, ripetere con il digest come secondo argomento. Non è un tool MCP. Il file privato development.json vale 24 ore; non sostituirlo durante un ciclo. A fine piano archiviarlo sotto lock dopo riconciliazione. Il digest riguarda una specifica locale, non una revisione Git pubblicata. Nessun mandato creato nel collaudo.

Un ticket alla volta. Verifica base e dipendenze, worktree, Coder Python standard, src/nome.py e nuovi tests/test_nome.py, sandbox, issue con link alle dipendenze, albero Git, PR, CI, review sullo SHA, check indipendente, squash, test e accettazione. Il primo candidato aggiunge load_tests in test_normalize.py per includere tests/ senza sostituire i test del pilota o modificare Actions. Il ponte entra nel prodotto solo con PR approvata. Limiti: moduli piatti, 12 file per proposta, risposta del Coder breve, nessuna dipendenza esterna.

## Riscontro

66 test factory. Su VPS base 31/31; stesso comando della CI in Docker su snapshot temporanei: 1 errore su 32 senza modulo, 32/32 con modulo. 33/33 con altro test nel modulo originale. Preflight senza card eleggibili e timer riuscito. Non è una run GitHub multifile né una prova di merge o recupero del nuovo percorso. Bozza CSV non approvata.

Rollback prima del primo incarico: con lock admin/serial.lock e ledger inattivo, ripristinare insieme i quattro moduli da /opt/cf-pilot/link-v1/before e accantonare authorize_plan.py e project_delivery.py; preflight. Dopo un merge multifile la vecchia versione non è compatibile con il nuovo snapshot. Non riavvolgere dev o ledger.
