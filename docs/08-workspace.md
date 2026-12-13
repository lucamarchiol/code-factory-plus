# 08 · Workspace e permessi

[Indice](../README.md) · [Template di progetto](../templates/project/README.md) · [Proposte di skill](PROPOSTE-SKILL.md)

## Una vista per la persona

Un unico workspace per tutti i ruoli. Ogni prodotto conserva il proprio repository, la propria board e una sola copia principale leggibile. Nessuna cartella personale degli agenti. Il percorso assoluto dipende dall’host; questo è il layout, non un’istruzione per spostare checkout esistenti.

```text
workspace/
├── code-factory-plus/      regole, profili, template e proposte
├── projects/
│   ├── alfa/               repository del prodotto
│   │   ├── README.md       uso e avvio
│   │   ├── docs/SPEC.md    comportamento, prove e consegna
│   │   └── .worktrees/     copie Git di lavoro gestite da Hermes
│   └── beta/
└── .tmp/                   area tecnica per dati di lavoro effimeri
```

La radice non è un repository Git. Le home Hermes, le credenziali, i database di board e i profili installati restano fuori dal workspace. Non montare l’intera radice in scrittura a ogni worker. Per un progetto con accessi separati esporre solo i percorsi necessari, non i dati degli altri progetti. Un workspace comune non significa un unico indice Git, un branch condiviso o una stessa home Hermes.

Il progetto Hermes punta a `projects/<progetto>` come cartella primaria, non a `workspace/`. Esplicitare progetto e board per card. Verificare che il [worktree nativo](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/kanban_db_workspace.py#L702-L711) sia quello della card prima di scrivere. Se manca o coincide con la copia principale, fermare il worker. Non ripiegare su un checkout condiviso. La copia principale segue `dev` ed è aggiornata solo dal responsabile dell’integrazione dopo verifica del merge, senza sovrascrivere cambi locali.

## Chi può cambiare cosa

| Ruolo | Nel repository del prodotto | Fuori dal repository |
|---|---|---|
| Software Architect | Documenti iniziali autorizzati, specifiche, decisioni, istruzioni e impostazione del template | Nessuna produzione o gestione delle skill |
| Orchestrator | README e roadmap condivisa su ramo dedicato. Per decisioni tecniche torna all’Architect | Issue, Kanban e integrazione protetta. Raccoglie le proposte di skill |
| Coder | Codice, test, configurazione applicativa, migrazioni, manifest, lockfile e documento della propria feature nel worktree della card | Il proprio ramo e la PR; non le protezioni, i profili, la CI o il deploy |
| Reviewer | Sola lettura. Esecuzione di prove solo in copia isolata temporanea, senza credenziali di pubblicazione | Verdetto sulla PR e transizione della propria card |
| Orchestrator Assistant | Nessuna modifica | Diagnosi in lettura; restituisce un messaggio, non cambia lo stato |

Il permesso di decidere un merge non autorizza modifiche arbitrarie al contenuto. Nessuna scrittura concorrente sullo stesso documento comune. Le proposte generali passano all’Orchestrator. Il Coder sceglie i file necessari ma non amplia il mandato funzionale. Il reviewer non sistema la PR che deve giudicare.

## Nuovi progetti

Copiare solo il contenuto di `templates/project/`, compresi i file nascosti, in una cartella nuova e vuota. Non applicare il template sopra un repository esistente. Per un progetto già avviato rispettare le convenzioni esistenti, integrando solo le parti mancanti autorizzate. Non copiare la factory, i profili, gli strumenti di verifica o i registri nei singoli prodotti.

Il template include `README.md`, [AGENTS.md](../templates/project/AGENTS.md), `docs/SPEC.md` e `.gitignore`. Sostituire tutti i campi `{{…}}` e togliere quelli non pertinenti. Prima di abilitare i worker servono istruzioni di progetto approvate e comandi di verifica controllati: il template da solo non autorizza lo sviluppo. Aggiungere codice, test, `docs/features/`, ADR e roadmap solo quando c’è contenuto effettivo. Niente cartelle vuote, copie numerate o altri diari di avanzamento.

**Prima dell’attivazione:** il template `AGENTS.md` conserva la precedente restrizione sulle dipendenze dichiarate e sull’ampliamento dei file. Non usarlo per avviare un worker finché non sarà allineato e approvato. In caso di conflitto fermarsi; non ignorare le istruzioni più restrittive.

## Ambiente di esecuzione

Il limite sui **file da consegnare** non impedisce di preparare un ambiente di prova. L’Architect indica in `AGENTS.md` cosa richiede il progetto. Il responsabile dell’ambiente rende disponibili le risorse autorizzate prima della run. La feature usa quel sottoinsieme senza chiedere conferma per ogni esecuzione. Il Coder non modifica la politica o il catalogo.

| Esigenza | Autonomia del Coder entro il mandato | Confine |
|---|---|---|
| Runtime e pacchetti | Creare ambienti e installare anche nuove librerie, programmi, browser e pacchetti di sistema da fonti autorizzate nella sandbox ricreabile | Mai sull’host. Versionare manifest e lockfile delle dipendenze del progetto; gli strumenti di prova occasionali restano nella run. Un `venv` non è una sandbox. |
| CLI, API, database o server locale | Avviare il programma della feature, fornire input di prova, interrogare il risultato e arrestare i propri processi | Dati sintetici, porte e servizi dedicati alla run. Nessun effetto su ambienti condivisi o produzione. |
| Web | Usare la suite del progetto o un browser con profilo pulito; verificare percorso utente, errori e stato finale | Solo applicazione e destinazioni approvate. Niente account personali, cookie della persona o artefatti nella root. |
| GUI nativa | Testare l’applicazione in una sessione grafica o VM predisposta per i test | Nessun controllo automatico del desktop personale. Se l’ambiente non è disponibile, riportare il limite. |

Il Reviewer può ripetere queste prove sulla revisione esatta in una copia effimera senza credenziali di pubblicazione. Un’esecuzione di test può scrivere nel proprio ambiente senza autorizzare il Reviewer a cambiare la PR. Se manca uno strumento, distinguere un impedimento di ambiente da un difetto. Completare le prove indipendenti possibili e segnalare quella mancante. Non chiedere una nuova skill per un eseguibile mancante.

I controlli su `skills.lock.json` e sui percorsi Git non configurano interpreti, browser, reti o VM. Il template descrive il contratto: l’abilitazione effettiva resta una verifica del runtime.

## Temporanei

Per gli output di lavoro usare una sola area per esecuzione: `workspace/.tmp/<progetto>/<card-o-sessione>/<run>/`. L’ambiente di avvio crea la directory privata con identificativi verificati, senza attraversare link, e vi indirizza `TMPDIR`, `TMP`, `TEMP` e le cache configurabili. Non decidere il percorso da un testo libero. Se non è disponibile, non spargere log o prove nella home o nel progetto. Cache e dipendenze vincolate dallo stack restano nei percorsi convenzionali esclusi da Git e confinati alla copia di lavoro. `.gitignore` non impedisce una scrittura o un’aggiunta forzata.

Al termine conservare le sole evidenze utili nella PR, negli artefatti CI o nel documento di competenza. Rimuovere solo i propri temporanei dopo aver verificato la consegna. Per un crash, il responsabile dell’ambiente verifica stato terminale, assenza di proprietari attivi e possibilità di ripresa prima di eliminare una directory. Non usare l’età come unica prova di abbandono. Non cancellare worktree come fossero file temporanei: la loro gestione spetta a Git e Hermes. Nessuna pulizia automatica è installata da questo repository.

## Cataloghi chiusi

La fonte autorizzata è [skills.lock.json](../profiles/skills.lock.json) su una revisione della factory approvata dalla persona. Indica per ciascun ruolo le sole skill ammesse e la loro impronta, riferimenti inclusi. Lo Strategy Advisor non è un profilo operativo. Solo la persona, in manutenzione separata, può approvare una variazione e aggiornare la versione distribuita. Nessun agente della factory può creare, aggiornare, installare, cancellare o trasferire skill, nemmeno attraverso shell, script, cataloghi o una modifica al progetto. Il divieto vale anche per le procedure di manutenzione automatica.

**Un solo registro:** [PROPOSTE-SKILL.md](PROPOSTE-SKILL.md) nella factory. Le proposte arrivano con la consegna del task, anche per i ruoli in sola lettura. L’Orchestrator le raccoglie e le deduplica. La registrazione è serializzata da un unico responsabile centrale: solo la sezione «Da valutare», senza scrivere nelle decisioni. Fino a quando manca un canale limitato a questo scopo, registra la persona; non dare agli agenti un token di scrittura generale sulla factory. Una proposta non conferisce nuovi poteri.

### Da imporre nell’ambiente, non nel prompt

1. Usare `--no-skills`, senza clonare il profilo personale. La sincronizzazione preserva `hermes-agent` anche con questo flag. Assemblare le procedure indicate nel [catalogo fisso](10-cataloghi.md) usando il checkout Hermes fissato in [permissions.json](../profiles/permissions.json). Verificare su disco, poi con il loader e nel contesto effettivo della run.
2. Configurare `skills.project_discovery: false`, `skills.trusted_project_dirs: []`, `skills.external_dirs: []`, `skills.auto_load: []`, `skills.inline_shell: false`. Disabilitare `curator.enabled` e `auxiliary.background_review.enabled`. Non ammettere percorsi aggiuntivi o plugin che inseriscano skill. Il [gateway](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/gateway/session_kanban.py#L43-L47) conserva le skill della card in review: lasciare vuota la lista della card e usare il catalogo del profilo.
3. Consentire lettura e ricerca delle skill, non `skill_manage`, `manage_catalog` o strumenti equivalenti. In [Hermes v1.0.0](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/tools/toolsets.py#L120-L125) il toolset `skills` include anche la gestione: abilitare il gruppo non equivale a renderlo di sola lettura. [L’approvazione](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/hermes_cli/config_defaults.py#L1396-L1430) `skills.write_approval: true` è solo una difesa aggiuntiva. Non è il registro della factory e non intercetta ogni scrittura da shell.
4. Rendere catalogo, configurazione, profili, strumenti di controllo e intera factory non scrivibili dall’identità operativa. Separare le directory di stato necessarie a Hermes. Applicare permessi reali o mount in sola lettura e credenziali distinte anche per i processi figli. Limitare le scritture GitHub al progetto e al ruolo. Se non è possibile verificare l’isolamento o se il catalogo diverge, non avviare il worker.

### Controlli disponibili

[check.py](../tools/check.py) usa Python 3 e Git, non modifica file. Eseguirlo dalla revisione **fidata** di `code-factory-plus`, mai dal codice proposto nella PR. Esempi:

```sh
python3 -B tools/check.py catalog reviewer "$CATALOGO_PREPARATO"
python3 -B tools/check.py changes coder "$PROGETTO" "$BASE_SHA" "$HEAD_SHA" \
  --doc docs/features/042-import.md
```

`catalog` controlla la directory delle skill, non la radice della home. `changes` confronta due SHA completi dalla base comune. Rifiuta percorsi protetti, link, submodule e rinomine che rimuovono file protetti. Per il Coder non serve una lista preventiva dei file: solo `--doc` deve corrispondere al documento della feature comunicato dal piano fidato. Senza questo parametro non può toccare `docs/`. Il controllo non verifica contenuto, pertinenza funzionale o presenza obbligatoria della documentazione. Completare con CI e review. Ogni esito non zero è uno stop.

Questi controlli sono eseguibili, ma non ancora collegati al dispatcher o alla CI. Non intercettano scritture locali in tempo reale, non controllano i permessi del filesystem e non sostituiscono le protezioni remote.