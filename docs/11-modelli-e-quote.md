# 11 · Modelli, effort e quote

[Indice](../README.md) · [Parametri](../profiles/runtime.json) · [Consegna admin](12-consegna-admin.md) · [Automazioni](13-automazioni.md)

**Prima installazione: un solo modello, `gpt-6.3-astra`, via `openai-codex` con l’account Plus già predisposto sul server.** Nessun fallback API a consumo, nessuna accelerazione a pagamento, nessuna CLI di review aggiuntiva. Non copiare le credenziali tra profili a mano. L’accesso va verificato sul server per ogni ruolo: la presenza di un modello nel catalogo o nella chat locale non prova che sia abilitato sulla destinazione.

## Parametri iniziali

| Ruolo | Effort normale → massimo | Max turni per esecuzione | Minuti di lavoro attivo | Quando autorizzare il livello superiore |
|---|---|---:|---:|---|
| Software Architect | `high` → `xhigh` | 35 | 35 | Conflitto tecnico documentato fra vincoli (`technical_conflict`) o scelta difficilmente reversibile (`irreversible_design`). Prima sciogli i dubbi di prodotto con la persona. |
| Orchestrator | `medium` → `high` | 20 | 15 | Dipendenze circolari (`dependency_cycle`) o conflitto di integrazione che impone di ripianificare (`integration_conflict`). Non per aggiornare stati. |
| Coder | `medium` → `high` | 65 | 60 | Cambiamento complesso già provato, per esempio concorrenza o migrazione non banale (`complex_change`); altrimenti sull’unico rientro per un difetto non meccanico (`functional_rework`). |
| Reviewer | `high` → `xhigh` | 32 | 30 | Invariante critica con prove contrastanti (`unresolved_invariant`) o controesempio ad alto impatto da verificare (`critical_counterexample`). Non per la sola dimensione del diff. |
| Orchestrator Assistant | `low` → `low` | 6 | 5 | Nessun aumento. Se il caso rimane ambiguo, una sola segnalazione all’Orchestrator. Nei controlli normali non parte il modello. |

Sono **scelte iniziali della factory**, non limiti del piano o risultati di benchmark. L’effort non è un budget in token o euro. Con Plus, oltre al reasoning pesano contesto, output, strumenti e passaggi. Dove si applicano entrambe, le finestre di cinque ore e settimanale devono avere entrambe disponibilità. Non trasformare stime sui messaggi in PR garantite.[2][3] `agent.max_turns` limita il ciclo agente, non il numero di richieste fatturate e non la vita del progetto. `agent.run_budget_seconds` è il budget temporale del singolo turno Hermes, non una scadenza garantita di ogni processo. Il supervisore applica anche il tetto complessivo alla run, non all’intera card.[22][27] Escludere l’attesa umana, CI e quota chiudendo la run. Un timeout non approva una PR. Prima di fermare un processo a tempo scaduto, conservare lo stato e riconciliare gli effetti incerti.

### Come si applica

1. Il processo fidato legge il ruolo da una fonte verificata, non dal prompt o dal testo della PR. Una nuova run parte al default. Il modello non si concede aumenti. Richiesta minima: trigger, prova, problema ancora aperto e risultato atteso. L’Orchestrator può autorizzare un trigger previsto; per la sua stessa escalation decide il controllo deterministico sulla prova. Il mandato umano rimane vincolante.
2. Una sola escalation per ruolo e feature, non per tentativo. Per l’Architect l’unità è la revisione del mandato. Per l’Orchestrator che lavora sul piano usare la revisione del piano; non cambiare chiave per ripetere la stessa richiesta. Registrare prima della chiamata la chiave `(repo, feature o mandato, ruolo)` e il relativo ID di run. Una ripetizione della stessa richiesta non acquista un nuovo aumento. Il livello elevato dura **una run**. Se serve durante una run, salvarne lo stato e chiuderla prima della ripresa mirata. Non si aggiunge una seconda review. Ripartire dai risultati utili. Un’escalation non concede una terza valutazione funzionale.
3. Se la causa è già certa (formattazione, import, lockfile) correggere al livello normale. Se mancano dati, permessi, credenziali, quote, rete o CI non aumentare l’effort. Quando il tetto non basta: sospendere con prova e azione necessaria. Non usare `max`, `ultra`, scorciatoie o una catena di modelli.
4. `tools/runtime.py` restituisce una **sovrapposizione di configurazione**, non la applica. Il launcher deve risolvere la fase al momento del dispatch, iniettare l’effort per la singola run e convalidare modello, provider, effort e limite effettivi. Le tre proprietà della card `model_override`, `provider_override`, `reasoning_effort` devono restare vuote. Non mutare il profilo condiviso: la stessa card passa dal Coder al Reviewer. Se manca l’isolamento della run usare solo i default, bloccare l’aumento richiesto e segnalare l’integrazione mancante.

```sh
python3 -B tools/runtime.py coder
python3 -B tools/runtime.py coder --reason functional_rework
python3 -B tools/runtime.py reviewer
python3 -B tools/runtime.py dispatcher
```

La CLI mostra ipotesi **senza leggere stato**. Il chiamante reale deve convalidare il trigger, passare `used` a `resolve` e registrare la decisione. Non modificare la home del server con la redirezione dell’output. `dispatcher` è un insieme di parametri per un servizio esistente, non un sesto agente.

## Quote e costo operativo

Tenere un unico budget di concorrenza per account, non uno per profilo. Due chiamate di modello simultanee al massimo, una sola card di sviluppo attiva per progetto, un Coder e un Reviewer al massimo su tutte le board. Una richiesta interattiva ha precedenza su una nuova feature. Il limite Kanban non copre le sessioni interattive, i cron o le chiamate ausiliarie: il vincolo complessivo richiede l’ammissione comune. Non spostare l’uso su altre credenziali.

Se sono disponibili misure recenti usare il minimo residuo fra le finestre applicabili. Le percentuali sotto sono margini operativi interni, non soglie ufficiali del provider.

| Residuo | Decisione automatica |
|---|---|
| Almeno 20% | Attività normale nei limiti sopra. |
| Dal 10% a meno del 20% | Non avviare nuove feature. Privilegiare chiusure, review e correzioni già impegnate, una alla volta. Non abbassare la qualità obbligatoria. |
| Meno del 10%, quota esaurita o limite esplicito | Sospendere nuove run automatiche. Conservare lavori e decisioni. Riprovare dopo il reset più restrittivo più 2 minuti, oppure rispettare l’indicazione del provider se più lunga. |
| Residuo non osservabile | Modalità seriale. Se bloccati senza orario di reset, nuova verifica di disponibilità dopo 30 minuti, senza rilanciare il task come sonda. Un errore di autenticazione richiede intervento admin. |

Il controllo deterministico continua anche in pausa. Nessun acquisto automatico: verificare separatamente impostazioni di credito e ricarica dell’account; togliere il fallback API non equivale a imporre un tetto monetario lato provider. Per ogni run registrare modello ed effort richiesti/effettivi, durata, giri, utilizzo se esposto, reset e causa d’attesa. Non conservare ragionamenti privati, token di accesso o prompt completi. Valutare dopo 20 PR integrate o due settimane: quota spesa per fase, quota persa in retry, frequenza di correzioni, attesa imputabile ai limiti e difetti sfuggiti. Non sommare stime API come se fossero una fattura Plus.

## Review: decisione su Gemini

**Non installare Antigravity nella prima versione.** La priorità è un solo percorso affidabile, non una seconda integrazione prima di conoscere il collo di bottiglia. Profilo, sessione, identità GitHub e sorgente di prova sono separati; il modello è lo stesso. L’effort diverso non elimina gli errori correlati. Chiedere al Reviewer di ricostruire il comportamento dalla specifica, cercare un controesempio e verificare lo SHA; non affidarsi alla spiegazione del Coder.

Una review Gemini potrebbe introdurre una famiglia di modelli diversa e liberare parte della quota Plus; non riduce di per sé il costo dell’abbonamento. Google documenta finestre di cinque ore e settimanali per gruppi di modelli.[4] Le stime ricevute (Gemini 80–90 USD equivalenti/settimana e 12–15 USD/5 ore; Claude circa 5 USD/settimana) non sono un credito API verificato. Non permettono di stimare quante PR si possano completare. Claude non entra nella configurazione.

Riaprire solo se, nel campione, la review pesa almeno il 25% dell’uso osservabile **e** si verificano almeno due blocchi da quota che rallentano la consegna, oppure se due difetti rilevanti sfuggono a Coder e Reviewer per lo stesso presupposto sbagliato. Se mancano misure, non attribuire consumi inventati alla review. Prima di migrare: confronto cieco fuori linea su PR già risolte, includendo difetti noti e PR sane. Misurare veri rilievi, falsi positivi, tempi, quota e prove mancanti.

Con Google AI Pro il percorso da valutare è la CLI ufficiale non modificata, richiamata come strumento in modalità non interattiva. Google distingue questo uso dall’accesso diretto con credenziali Antigravity in un altro agente o dall’uso come proxy, che non sono ammessi. L’opzione per app terze partecipanti indicata per Ultra non va presunta per Pro.[6][7] Hermes include una guida opzionale alla CLI, non un collegamento già collaudato ai nostri verdetti.[29]

Se rivalutata, **sostituire** l’analisi del Reviewer, non aggiungere una seconda analisi completa. Il componente fidato prepara il contesto, verifica l’esito e mantiene la responsabilità delle transizioni sotto l’identità Reviewer. Verificare l’autorizzazione a trasferire il codice privato. Invocazione non interattiva, tempo massimo, input minimo e copia senza credenziali GitHub. Verificare identità del modello, SHA, esito strutturato, errori, azioni negate e prove: uscita zero non significa verdetto valido. La CLI non sposta card né integra codice. Nessun test della CLI in questa decisione.

## Prove locali e limiti

La scheda API di `gpt-6.3-astra` include anche `max`.[1] Sul checkout Hermes fissato il trasporto Codex conserva `low`, `medium`, `high`, `xhigh` e riconduce `max` a `xhigh` nel percorso provato.[18] La policy usa solo i quattro livelli conservati. La risoluzione di configurazione è provata localmente; nessuna prova di disponibilità o consumo del server. Per la verifica degli override al lancio e della fase al rientro consultare la logica della sessione e della board.[17][19]

## Sources

[1] https://developers.openai.com/api/docs/models/gpt-6.3-astra
[2] https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex
[3] https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-work-and-codex
[4] https://antigravity.google/docs/cli/commands/usage
[6] https://antigravity.google/docs/faq
[7] https://antigravity.google/docs/cli/headless
[17] https://github.com/NousResearch/hermes-agent/blob/v1.0.3/gateway/session_kanban.py
[18] https://github.com/NousResearch/hermes-agent/blob/v1.0.3/agent/transports/codex.py
[19] https://github.com/NousResearch/hermes-agent/blob/v1.0.3/hermes_cli/kanban_db.py
[22] https://github.com/NousResearch/hermes-agent/blob/v1.0.3/gateway/session_policy.py
[27] https://github.com/NousResearch/hermes-agent/blob/v1.0.3/agent/agent_init.py
[29] https://github.com/NousResearch/hermes-agent/blob/v1.0.3/optional-skills/autonomous-ai-agents/antigravity-cli/SKILL.md
