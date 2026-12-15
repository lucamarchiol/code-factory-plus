# 14 · Collaudo presidiato del pilota privato

Base factory `fbadcc6`, Hermes v1.0.3 `0d1146454c1f`. Solo `lucamarchiol/code-factory-plus-pilot`, ramo `dev`. Nessun deploy. Il catalogo in esecuzione non è stato aggiornato automaticamente da questa PR.

## Differenza rispetto al piano iniziale

La [review #1](https://github.com/lucamarchiol/code-factory-plus-pilot/pull/1#pullrequestreview-6327063830) era APPROVED ma non soddisfaceva il requisito GitHub di approvazione da chi può scrivere codice. Nel pilota il ruleset `29456776` richiede PR, squash, discussioni risolte, base aggiornata, niente bypass, cancellazione o force push. Conteggio approvazioni native zero e approvazione ultimo push disattivata: la decisione è ora un check obbligatorio distinto. Non replicare questa eccezione su altri repository.

- `cf-pilot-python` solo da GitHub Actions (15368).
- `CF Independent Review` solo da Review (6207103). Checks write e Pull requests write in token separati, Contents read. Delivery non può scrivere Checks. Le firme e i token restano fuori dai worker.
- `tools/review_gate.py` è specifico del pilota, non è un servizio né un endpoint da esporre. Dipendenze runtime: Python, PyJWT con cryptography, requests. In area amministrativa fidata: `verify NUM HEAD BASE` controlla, `publish NUM HEAD BASE` pubblica solo con verdetto esistente e CI valida, `audit-merged NUM HEAD BASE` controlla una PR integrata rispetto alle regole correnti. SHA completi. Prima di pubblicare confrontare anche ruleset, bypass, ramo assegnato, file ammessi e mandato. Se la risposta è incerta riconciliare su GitHub prima di ritentare. Il POST review ha restituito HTTP 200: non duplicare la review aspettandosi solo 201.
- Il check GitHub è legato al commit, non direttamente alla PR. Il componente ricontrolla PR, base e HEAD nell'external ID. Un check già verde non si revoca automaticamente dopo un cambio del verdetto sulla stessa SHA: rivalidare immediatamente prima del merge. Automatizzare l'invalidazione prima di attivare il dispatch.

## Evidenze

[PR #1](https://github.com/lucamarchiol/code-factory-plus-pilot/pull/1): bootstrap amministrativo. Stato BLOCKED, poi CLEAN, merge `85442ac`. [Issue #2](https://github.com/lucamarchiol/code-factory-plus-pilot/issues/2) e [PR #3](https://github.com/lucamarchiol/code-factory-plus-pilot/pull/3): `word_count` Unicode. Card `t_212b36a4` annotata e archiviata, non registrata come esecuzione autonoma. Il collaudo ha usato il contratto e l'assegnazione prodotti dai profili; trasferimento dei contributi, apertura issue/PR e invocazione delle App coordinati dall'amministratore. L'issue è stata pubblicata dopo il test locale, prima della PR.

1. RED cinque errori attesi su otto test, GREEN otto su otto in container senza rete. Delivery ha ripubblicato i due commit tramite Git Data API: gli SHA locali sono diversi, i blob sono stati confrontati.
2. HEAD `20551c6bf5a9b26d1b2a7f507b8c44a4915109c7`. Gate negativo senza review, [CI](https://github.com/lucamarchiol/code-factory-plus-pilot/actions/runs/49251131348/job/151521191482) verde, revisione statica del diff del profilo Reviewer, [verdetto](https://github.com/lucamarchiol/code-factory-plus-pilot/pull/3#pullrequestreview-6327479786) e [check](https://github.com/lucamarchiol/code-factory-plus-pilot/runs/151522032341) pubblicati da Review.
3. Delivery ha eseguito lo squash con HEAD esplicita. `dev` sul VPS e su GitHub: `9fa521047f4b514ed781c93d1ba14783011dbcaf`. Diff vuoto rispetto al candidato locale, otto test superati dopo il merge. Issue chiusa. Nessun cambio a main.

## Ripresa

`python3 -B -m unittest discover -s tools` (30 test). `tools/pilot_turn.py` è la variante presidiata del lanciatore per questo host, non il dispatcher. Usare l'interprete dell'ambiente Hermes come codefactory nella root lab, HOME e HERMES_HOME di laboratorio, `timeout 94 "$HP" -I -B /srv/code-factory-plus/adapter/pilot_turn.py RUOLO PROMPT`. Solo prompt non sensibili. Non usare contenuti di PR come comandi. Turni seriali con zero strumenti, login Codex esistente in sola lettura, nessuna copia persistente di auth.json. Se in scadenza fermarsi. Tutti i ruoli hanno risposto con gpt-6.3-astra. Assistant su snapshot, non cron: senza schema esplicito il primo JSON differiva; con contratto esplicito ha restituito `{"wakeAgent":false}`. Validare lo schema, mai dedurre stato sano da risposta malformata.

Restano da collegare e verificare: superfici effettive e isolamento dei worker con strumenti, autorizzazioni per fase e quota, deduplica e recupero dopo riavvio, monitor con snapshot filtrato e canale avvisi. Non abilitare cron o dispatcher sulla base di questo test. Gli script di bootstrap per singola PR non sono un broker generico. Per rollback sospendere gli effetti, ripristinare il ruleset salvato in area amministrativa prima di togliere Checks write, rileggere i vincoli. Non riscrivere la storia di dev.
