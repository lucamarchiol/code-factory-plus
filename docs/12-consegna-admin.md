# 12 · Consegna alla sessione admin

[Indice](../README.md) · [Parametri di esercizio](../profiles/runtime.json) · [Automazioni da collegare](13-automazioni.md) · [Collaudo](06-verifiche.md)

**Punto di ingresso per chi installa.** Server già predisposto con Hermes e accesso OpenAI tramite Plus, secondo il committente. Non reinstallare, non resettare il provider, non importare la home del Mac. La verifica finora è locale. Il repository contiene specifiche, procedure, parametri e verificatori: **non è un installer**. Il primo obiettivo è una PR dimostrativa integrata su `dev` in un repository di prova privato. Nessun deploy di prodotti.

## Scelte già prese

- Come riferimento, server Linux, un solo proprietario del dispatcher per le board, gestione del servizio con il supervisore già presente; usare systemd se l’host ne dispone. Non avviare un secondo gateway se ne esiste già uno idoneo. In un container usare il supervisore esterno equivalente. Verificare che un worker sopravviva o sia recuperato dopo il riavvio del servizio. SQLite su disco locale, mai condiviso in scrittura fra host.
- Cinque profili fissi creati senza clonare il profilo admin. Niente Strategy Advisor operativo, FreeHand, Gemini, Claude o scheduler permanente supplementare. Un progetto Hermes e una board espliciti per repository. Nessun collegamento automatico a tutti i repository dell’account.
- Un checkout fidato della factory, separato dai prodotti. Un solo workspace leggibile, worktree isolati e temporanei come in [08](08-workspace.md). Container effimero per run di sviluppo e prova, non una VM per agente. Per software che richiede desktop nativo usare una VM di prova dedicata o sospendere la sola prova. Il container non deve poter amministrare il server.
- Account umano: mandato, specifica, nuove spese, variazioni del catalogo, eccezioni irrisolte. Gli agenti operativi non hanno privilegi admin. Per gli avvisi usare il canale privato Hermes già associato al committente e verificato con un messaggio di prova autorizzato. Se assente, configurarlo prima del servizio non presidiato; non dedurre il destinatario dall’ultimo partecipante di una chat.

## 1 · Preflight senza effetti sul server

1. Registrare versione, SHA e stato del checkout server, sistema di supervisione, spazio e memoria disponibili, isolamento eseguibile, profili e dispatcher in uso, repository e piano GitHub del pilota. Niente dump di ambiente o token. Salvare un punto di ripristino delle impostazioni prima di cambiarle. Non sovrascrivere profili omonimi: confrontare e fermarsi se non sono della factory.
2. Fissare una revisione approvata della factory. Il commit Hermes testato è in `profiles/permissions.json`. Se il server è diverso, non retrocedere né rigenerare il lock alla cieca. Controllare le differenze su loader, toolset, worker, effort e skill; provare l’aggiornamento in laboratorio prima dell’adozione. Usare un checkout pulito e fidato, non una PR di prodotto.
3. Dalla radice della factory eseguire i controlli seguenti. `HERMES_PYTHON` è l’interprete dell’ambiente Hermes con dipendenze disponibili; `HERMES_CHECKOUT` il suo checkout sorgente. Non sono segreti.

```sh
python3 -B -m unittest discover -s tools
"$HERMES_PYTHON" -B tools/verify_hermes.py "$HERMES_CHECKOUT"
python3 -B tools/runtime.py dispatcher
for role in software-architect orchestrator coder reviewer orchestrator-assistant; do
  python3 -B tools/runtime.py "$role"
  python3 -B tools/check.py tools "$role"
done
```

4. Verificare il modello effettivamente selezionabile con Plus su ciascun percorso, inclusi worker e cron. Un turno breve per ruolo sul server solo dopo autorizzazione al pilota. Rifiutare fallback a chiavi API, tariffe accelerate, acquisto crediti o servizi a pagamento non concordati. Controllare anche i servizi ausiliari. Per i risultati registrare solo stato, modello, effort, timestamp e finestra quota se disponibile.

## 2 · Preparare senza abilitare il dispatch

- Tenere l’emissione sospesa: nessuna board reale collegata, card di prova `blocked`, nessun cron attivo. Usare `hermes profile create --help` per la sintassi locale e `--no-skills`. Verificare l’home risolta di ciascun profilo prima della copia. Installare il suo `SOUL.md`, poi le sole procedure in `profiles/skills.lock.json` leggendo le native dal checkout fissato, percorsi `hermes_skills` relativi a `skills/`. Il manuale essenziale può essere già stato generato: non duplicarlo. Usare directory pulite, non link. Controllare con `catalog`, caricamento effettivo e permessi reali sul filesystem.
- Applicare i valori di `tools/runtime.py RUOLO` mediante i comandi di configurazione supportati dalla versione sul server, su ciascun profilo corretto. Sono **valori da integrare**, non un file completo. Preservare login, connettori autorizzati e impostazioni estranee. Isolare la root Kanban secondo il layout del server. I cinque profili partono senza dispatcher proprio; `dispatcher` è la sovrapposizione da applicare **per ultima** all’unico gateway proprietario dedicato alla factory. Non applicarla a un servizio che gestisce board estranee. Nessun uso del modello del profilo admin come fallback.
- Profilo e procedure sono di sola lettura per l’identità operativa. Separare le scritture di stato Hermes, cache e telemetria dal catalogo. Non consentire a processi di test di leggere OAuth, home Hermes, chiavi GitHub, configurazione MCP o socket del motore container. Eseguire anche codice e browser in un ambiente isolato: scegliere il backend Docker del terminale non dimostra l’isolamento di tutti gli altri tool. Nessun `--privileged`, nessun mount scrivibile della root comune. Limitare CPU, memoria, durata e rete in base all’host. Se mancano risorse per due worker ridurre a uno, mai alzare il tetto per compensare ritardi.
- **Contesto:** il template [AGENTS.md](../templates/project/AGENTS.md) è aggiornato. Compilarlo sul pilota e provare il caricamento nel worktree, non solo nella root. Non ereditare memoria, profilo utente, regole da directory esterne o trascrizioni da altri incarichi. Proteggere la sorgente delle istruzioni rispetto alla PR. Programmare i cron con directory e profilo espliciti, fuori dai worktree non attendibili.

## 3 · Collegamenti

**Strumenti.** Seguire [09](09-strumenti-e-permessi.md). Registrare e filtrare gli strumenti in ogni processo, con rifiuto all’invocazione oltre che nel prompt. Isolare l’accesso agli effetti esterni in un componente fidato fuori dalla sandbox. Il lanciatore deve svolgere anche l’ammissione per ruolo, quota e fase; concretizzare il contratto di [13](13-automazioni.md). Verificare con `surface` la lista reale, non la lista generata dal JSON. Se il runtime reintroduce poteri vietati, fermarsi.

**Ricerca API.** Usare il server MCP HTTP ufficiale [Tavily](https://docs.tavily.com/documentation/mcp), alias `research`. Consentire solo `tavily_search` e `tavily_extract`, nessun sampling o strumento di scrittura. Non sostituire il backend nativo Codex. Collegare mediante flusso supportato con credenziale dedicata e quota autorizzata; se indisponibile, segnalare l’accesso mancante, non aprire abbonamenti. Verificare sul server i nomi realmente pubblicati e una ricerca pubblica per ciascun canale. Estratto del contratto da riprodurre con i comandi supportati, **senza credenziale**:

```yaml
mcp_servers:
  research:
    url: https://mcp.tavily.com/mcp/
    tools:
      include: [tavily_search, tavily_extract]
    sampling:
      enabled: false
```

**Eccezione pilota già collaudata:** per il solo pilota prevalgono [i due check vincolati al produttore](14-pilota-presidiato.md); Review richiede anche Checks in scrittura, mai Contents in scrittura.

**GitHub.** Usare due GitHub App installate solo sui repository autorizzati. Emissione di token brevi per singolo repository con i soli permessi dell’operazione. Le chiavi rimangono nel componente fidato. Non riusare l’identità di chi installa.

| Identità | Permessi da predisporre | Restrizioni del componente fidato |
|---|---|---|
| Consegna | Metadata e lettura dei controlli, stati e risultati Actions. Contents e Pull requests in scrittura per proposte e merge, Issues in scrittura per organizzazione. | Architect e Coder solo rami assegnati e relative PR. Orchestrator gestisce issue e integrazione. Le credenziali non arrivano agli agenti. Niente modifica workflow o regole. |
| Revisione | Contents, metadata, stati, controlli e risultati in lettura; Pull requests in scrittura per commento e verdetto. | Solo per PR candidate sullo SHA ammesso. Non modifica rami e non integra. Verificare che l’approvazione conti effettivamente sul repository pilota. |

Lettura del monitor via token ridotto, senza consegnarlo all’Assistant. Capire quali letture delle regole richiedono privilegi ulteriori: se il controllo Hermes non può verificare produttore dei check o regole, non forzare l’esito. Valutare accesso in sola lettura separato, non concedere amministrazione in scrittura.

**Controllo prioritario sul piano GitHub.** Il 13 dicembre 2026 la lettura delle protezioni di `main` e dei ruleset di questo repository privato ha restituito HTTP 403 con richiesta di upgrade. Non ne segue che valga per ogni prodotto. Prima di preparare il pilota eseguire le letture seguenti con l’identità amministrativa autorizzata sul suo repository, non con le identità dei worker. `REPO` è `OWNER/REPO`. Se `dev` non esiste ancora, predisporlo solo nel bootstrap autorizzato.

```sh
gh api "repos/$REPO" --jq '[.id,.private,.default_branch]'
gh api "repos/$REPO/rulesets" --paginate
gh api "repos/$REPO/rules/branches/dev"
gh api "repos/$REPO/branches/dev/protection"
```

Un 404 non conferma assenza di vincoli: verificare accesso, esistenza del ramo e regole effettive anche via ruleset. Se il piano non copre il privato, mantenere il repository privato e fermare l’attivazione prima dell’acquisto: scegliere un proprietario già abilitato oppure richiedere approvazione della spesa. Per il solo collaudo a secco usare fixture locali, non dichiarare provato il merge remoto. Per il bootstrap del solo pilota, prima di dare accesso alle App operative, l’admin predispone baseline e CI senza segreti, esegue i check su una PR di prova per identificarne il produttore, quindi verifica le protezioni effettive. Non allentare regole già presenti.

**Proteggere `dev` prima del primo worker.** Verificare [disponibilità per piano e repository privato](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule). Solo PR, una approvazione indipendente, invalidazione dopo nuovi commit, check obbligatori sulla revisione corrente, aggiornamento rispetto alla base, niente force push, cancellazione o bypass operativo. Limitare l’integrazione all’identità autorizzata; se il piano non rende effettiva la separazione richiesta, niente merge automatico. Non acquistare un piano in autonomia. Predefinito squash, senza auto-merge generalizzato. Niente segreti di produzione nella CI.

## 4 · Attivazione progressiva gestita dall’admin

1. Configurare il servizio esterno di riavvio e il backup. Verificare lo scope dei worker se il gateway è gestito da systemd. Abilitare su un solo progetto di prova il dispatcher proprietario e i controlli condizionali. Verificare in lettura che ogni card abbia board, progetto, worktree, base `dev`, contratto PR e profilo corretti. Un progetto diverso può essere collegato solo dopo prova di separazione.
2. Con una piccola feature autorizzata dimostrare test rosso/verde, PR, stop a CI rossa senza Reviewer, correzione, CI verde, review indipendente, merge verificato e pulizia. In prove separate simulare cambio HEAD, interruzione dopo apertura PR e dopo merge, seconda bocciatura, indisponibilità quota, tentativo di scrittura Reviewer e isolamento fra progetti. Nessuna prova negativa va eseguita su produzione. Eseguire gli [scenari applicabili](06-verifiche.md) e indicare esplicitamente quelli non eseguiti.
3. Consegna admin: versioni e SHA, profili effettivi, canale scelto, board/progetto, URL della PR pilota, check e approvazioni, commit integrato, rifiuti verificati, prova di ripresa e di arresto, limitazioni e decisioni richieste. Se un controllo obbligatorio non è provato lasciare il servizio in pausa; non chiamarlo operativo.

## Arresto, recupero e manutenzione

Prima bloccare nuove ammissioni, poi sospendere il dispatcher e i cron della sola factory. Riconciliare le run in corso prima di interromperle. Salvare manifest di stato, SHA e riferimenti remoti. In caso di compromissione revocare subito le credenziali coinvolte. Non cancellare card, worktree o PR non riconciliate. Ripristinare la revisione e le configurazioni precedenti, poi ripetere il preflight; nessun reset forzato dei prodotti.

Backup giornaliero cifrato di configurazioni, stato e board, sette copie giornaliere e quattro settimanali, fuori dall’host su destinazione autorizzata. Usare backup consistente SQLite o arresto controllato, non copiare il solo database in scrittura. Segreti nel sistema di custodia separato. Provare il ripristino in isolamento prima del servizio e dopo cambiamenti strutturali. Se il server ripristinato non è l’unico proprietario, non avviare il dispatcher.
