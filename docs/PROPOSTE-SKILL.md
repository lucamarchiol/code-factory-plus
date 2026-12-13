# Proposte di modifica alle skill

[Indice](../README.md) · [Regole di accesso](08-workspace.md) · [Catalogo approvato](../profiles/README.md)

Qui si raccolgono le richieste di tutti i progetti. **Una proposta non cambia i permessi e non installa nulla.** Solo il responsabile umano decide se accettarla. L’adozione è un intervento di manutenzione separato.

## Proposte registrate

<!-- Una voce per problema distinto. Nessun log, credenziale o dato del cliente. -->

| ID | Ruolo e skill | Problema osservato / prova | Modifica proposta e beneficio | Rischi e verifica di accettazione |
|---|---|---|---|---|
| SK-001 | Coder · [dogfood](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/skills/software-development/dogfood/SKILL.md) · Hermes v1.0.0, MIT | Per una UI il test automatico può non coprire il flusso reale. | Valutare la procedura di QA esplorativa solo per progetti web; limitare le prove alla feature. | Richiede browser isolato e output nella run. Verificare che identifichi un errore riproducibile senza esplorazioni o report estranei. |
| SK-002 | Coder · [computer-use](https://github.com/NousResearch/hermes-agent/blob/v1.0.0/skills/autonomous-ai-agents/computer-use/SKILL.md) · Hermes v1.0.0, MIT | Alcune applicazioni native non offrono un percorso CLI o web equivalente. | Valutare la procedura solo se un progetto richiede test GUI su macchina dedicata. | Verificare azione e risultato in una sessione di test isolata. Nessun accesso al desktop personale; senza isolamento non attivare. |

## Decisioni

| ID | Decisione e motivo | Data | Revisione adottata, se presente |
|---|---|---|---|
| SK-001 | Accolta: `dogfood` per Coder e Reviewer, sul solo flusso assegnato. | 2026-12-13 | [Catalogo](10-cataloghi.md), non installata |
| SK-002 | Accolta: `computer-use` per Coder e Reviewer; accesso limitato alla GUI di test dedicata. | 2026-12-13 | [Catalogo](10-cataloghi.md), non installata |

## Come proporre

L’agente segnala il problema nella consegna del proprio task. L’Orchestrator raccoglie la richiesta, verifica se esiste già e la inoltra per la registrazione in questo file. Una nuova prova sullo stesso problema aggiorna la proposta esistente. Riferimenti minimi: progetto autorizzato e identificativo del task, non il suo contenuto riservato. Se il destinatario non ha accesso al progetto, usare un esempio anonimizzato.

Usare ID stabili `SK-001`, `SK-002`, … assegnati al momento della registrazione. Specificare se si propone aggiunta, modifica o ritiro. Per fonti esterne indicare anche provenienza, versione e licenza. Non allegare codice da eseguire né copiare la skill. Solo il responsabile aggiorna le decisioni. Una proposta approvata resta distinta da una modifica effettivamente distribuita.