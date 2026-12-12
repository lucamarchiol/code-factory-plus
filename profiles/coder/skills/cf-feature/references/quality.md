# Controlli ripetibili senza rumore nel diff

## Quale configurazione usare

Leggi prima le istruzioni del progetto, i relativi script, configurazioni e job CI. Usa il package manager e le versioni bloccate dal repository. In un monorepo applica le regole del componente modificato. Se gli strumenti sono già scelti, non migrarli né aggiungerne altri nella PR di una feature.

Per progetti nuovi, queste sono preferenze da sottoporre all’Architect tramite l’Orchestrator, non autorizzazioni a installare o a cambiare CI. Gli esempi presuppongono che i binari locali siano già disponibili nell’ambiente del progetto. Preferisci il comando ufficiale del repository.

| Ambito | Scelta proposta | Verifica senza riscrivere i file |
|---|---|---|
| Python e Django | Ruff per lint e formattazione. Non affiancare un secondo formatter. | `ruff check --no-fix .` e `ruff format --check .`. Con uv, usare il runner del progetto. Eseguire anche i test e i controlli Django previsti. |
| TypeScript, JavaScript, React nuovi | Biome se copre le regole richieste; mantenere il typecheck TypeScript separato. | `biome ci .` e lo script di typecheck del progetto, ad esempio `tsc --noEmit`. Usare `--error-on-warnings` in Biome solo se la politica lo richiede. |
| Frontend con ESLint e Prettier, o con plugin specifici indispensabili | Conservare ESLint per i difetti e Prettier per il formato, evitando regole di stile duplicate. | Script locali di lint e verifica formato; typecheck, test e build secondo il progetto. Non sovrapporre Biome. |
| Altri linguaggi, template Django, file generati | Strumenti nativi e regole già adottate. Non trattare un template come HTML generico senza verificarne la compatibilità. | Test di rendering o build e controllo di coerenza con il generatore, dove previsti. |

## Sequenza per una modifica

1. Individua il più piccolo test rappresentativo e lo stato di partenza. Se una verifica fallisce già, conserva una prova comparabile. Non nascondere la regressione dietro un conteggio totale dei fallimenti.
2. Durante lo sviluppo verifica le parti toccate. Se necessario, formatta **solo i file pertinenti** e controlla il diff. Se il formato generasse una riscrittura estranea alla feature, separa il problema e segnalalo. Non riordinare l’intero repository.
3. Controlla ogni correzione automatica. Niente fix non sicuri o soppressioni di massa. Non disabilitare regole, ridurre soglie, saltare test o aggiornare tutti gli snapshot per ottenere il verde. Una deroga locale richiede motivazione verificabile e deve essere compatibile con la policy del progetto.
4. Sul diff finale ripeti i controlli previsti: lint, formato, eventuali tipi, test, build e migrazioni se pertinenti. Verifica anche `git diff --cached --check` e l’elenco dei file da includere. Una verifica non eseguibile va distinta da una fallita e da una non prevista. Non scaricare strumenti al volo per simulare l’ambiente CI.
5. Riporta l’esito e il primo errore utile, non migliaia di righe di log. Non dichiarare la CI superata sulla base dei risultati locali.

Non imporre limiti arbitrari di righe o percentuali di commenti. I tool automatizzano le verifiche meccaniche; la chiarezza di `pending_refund_cents` rispetto a `value` e la correttezza del modello di dominio richiedono giudizio.

Fonti: [Ruff lint](https://docs.astral.sh/ruff/linter/), [Ruff format](https://docs.astral.sh/ruff/formatter/), [Biome CLI](https://biomejs.dev/reference/cli/), [TypeScript noEmit](https://www.typescriptlang.org/tsconfig/noEmit.html), [Prettier e linter](https://prettier.io/docs/integrating-with-linters).
