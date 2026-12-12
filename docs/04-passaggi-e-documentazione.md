# 04 · Passaggi e documentazione

[Indice](../README.md) · [Supervisione e recupero →](05-supervisione.md)

**Regola:** passare una sintesi strutturata con riferimenti verificabili, non l’intera conversazione. Le decisioni persistono nei documenti del repository; il destinatario può recuperare il dettaglio senza importare tutte le discussioni precedenti.

## Informazioni minime

| Da → a | Che cosa trasferire |
|---|---|
| Persona → Software Architect | Richiesta di progettazione, processo o esempio disponibile, risultato e vincoli noti. Nessun documento preliminare obbligatorio. |
| Software Architect → Orchestrator | Repository, modalità Auto/Full, revisione approvata, criteri di accettazione, dipendenze, decisioni vincolanti, questioni aperte e bloccanti |
| Orchestrator → Coder | Issue e card, base Git attesa, risultato verificabile, aree da toccare o evitare, test e documentazione richiesti |
| Coder → Reviewer | Issue, PR, [commento di consegna](../profiles/coder/skills/cf-feature/references/pr.md) sullo SHA corrente, evidenza CI, test, documenti aggiornati e rischi residui |
| Coder e Reviewer → Orchestrator | Esito sintetico, riferimenti alle prove, impatti su altre feature e proposte puntuali di aggiornamento generale |
| Orchestrator Assistant → Orchestrator | Solo anomalie residue: progetto e card, fase e run, prova datata, impatto e unico passaggio da riconciliare. |
| Orchestrator → persona | Solo la decisione necessaria, alternative, conseguenze e collegamenti alle evidenze |

Il contesto nativo di una card può contenere commenti e tentativi precedenti. Tenere questi dati pertinenti alla feature: non copiarvi trascrizioni complete, segreti o log voluminosi. Per le prove tecniche preferire riferimenti a diff, commit e risultati CI.

## Responsabilità sui file del progetto gestito

Il [template](../templates/project/README.md) offre README, specifica e regole Git. Gli altri file nascono quando servono, nel [perimetro di scrittura del ruolo](08-workspace.md). Sessioni e file temporanei non sono documentazione di progetto.

| Documento | Responsabile e regola di modifica |
|---|---|
| `AGENTS.md` | Lo Software Architect imposta istruzioni portabili, comandi di verifica e limiti. Le variazioni generali passano dall’Orchestrator. |
| `docs/PRODUCT.md` (facoltativo) | L’Architect riporta il mandato della persona. Per progetti piccoli basta la sezione obiettivi della specifica. Le modifiche di perimetro richiedono la persona. |
| `docs/SPEC.md`, `GLOSSARY.md`, `docs/adr/` | Lo Software Architect decide il contenuto tecnico. L’Orchestrator coordina gli aggiornamenti. |
| `docs/ROADMAP.md` | L’Orchestrator consolida milestone e dipendenze, senza duplicare la cronologia della board. |
| `docs/features/<issue>-<nome>.md` | Il Coder aggiorna il documento relativo al task nella stessa PR. Il Reviewer verifica coerenza e completezza. |
| Test, istruzioni locali e note di verifica | Chi svolge il task aggiorna solo gli artefatti di propria competenza. Il Reviewer registra il verdetto sulla PR e sulla card. |

Prima del passaggio di consegne ogni agente aggiorna gli artefatti del proprio task. Per il Coder è obbligatorio documentare comportamento, limiti, verifiche eseguite e impatti locali. Se manca questo aggiornamento il lavoro non è pronto per la review. Non si introduce un file globale di avanzamento scritto in parallelo dai Coder.

Le variazioni alle skill si propongono soltanto nel [registro centrale](PROPOSTE-SKILL.md) tramite il passaggio al coordinatore. Niente copie nelle cartelle dei prodotti, modifiche del catalogo o installazioni autonome.

## Richiesta di modifica generale

L’agente indica il file o la sezione, la modifica proposta, la motivazione, l’impatto e se la decisione blocca la feature. L’Orchestrator raccoglie e consolida le proposte. Una modifica descrittiva può essere coordinata direttamente; una decisione tecnica torna allo Software Architect, un cambio di obiettivo torna alla persona.

### Esempio illustrativo di consegna dal Coder

```yaml
issue: "organizzazione/alfa#42"
pr: "organizzazione/alfa#58"
revisione: "<SHA della PR>"
risultato: "L’esportazione CSV rispetta i filtri visibili."
prove:
  - "<riferimento al test di regressione>"
  - "<riferimento alla CI per questa revisione>"
documenti_aggiornati:
  - docs/features/042-esportazione.md
proposte_generali:
  - file: docs/ARCHITECTURE.md
    sezione: Esportazioni
    modifica: "Descrivere il riuso dei filtri tra vista ed esportazione."
    motivo: "La descrizione precedente citava solo la vista."
    bloccante: false
impatti: []
```

Non è uno schema API di Hermes. È un esempio del contenuto da conservare tramite sintesi, metadati e riferimenti alla PR. Il formato definitivo resta aperto.