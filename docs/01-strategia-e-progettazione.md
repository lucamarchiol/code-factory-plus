# 01 · Strategia e progettazione

[Indice](../README.md) · [Architettura multiprogetto →](02-architettura.md)

## Primo passaggio: il mandato di progettazione

La persona si rivolge direttamente allo Software Architect. «Progetta un tool per…» è un mandato sufficiente per definire e documentare lo strumento. Non autorizza scritture esterne, sviluppo o consegna. Una domanda esplorativa resta una conversazione. Lo [Strategy Advisor è rinviato](07-sviluppi-futuri.md).

Se il comportamento è da precisare, l’Architect usa [shape-tool](../profiles/software-architect/skills/shape-tool/SKILL.md): parte da un’operazione, distingue cosa cambia e cosa resta manuale, verifica regole ed eccezioni su esempi. Se la richiesta è già precisa, non ripete l’intervista. Le risposte alimentano la specifica, non una scheda da approvare separatamente.

## Software Architect

In **Auto** (default) si assume le decisioni tecniche entro il mandato. In **Full** le discute con la persona. A parità di requisiti, il rigore della progettazione non cambia. Non implementa le feature applicative.

Definisce, in misura proporzionata al progetto:

1. obiettivi, funzionalità incluse ed escluse, requisiti non funzionali;
2. componenti, interfacce, dati, vincoli e dipendenze;
3. decisioni tecniche rilevanti e alternative respinte;
4. criteri di accettazione, strategia dei test e verifiche richieste in CI;
5. convenzioni Git, istruzioni per lavorare sul repository e limiti di accesso.

Il [profilo Software Architect](../profiles/software-architect/README.md) usa `grilling` e `domain-modeling`, poi `to-spec` nella stessa sessione senza attendere un comando aggiuntivo. Prepara la bozza, le istruzioni e l’indice per l’Orchestrator nel perimetro autorizzato; senza permesso di scrittura li presenta in chat. Per lavori su più sessioni può consultare Wayfinder. Coerenza tecnologica e proporzionalità hanno pari valore: è ammesso uno stack alternativo, anche tramite riuso o fork motivato. [Preferenze e criteri](../profiles/software-architect/skills/grilling/references/technology-stacks.md).

### Approvazione della revisione: autorizzare la produzione

La persona approva le specifiche e il perimetro di sviluppo. Con le autorizzazioni necessarie, il Software Architect verifica che il repository GitHub contenga la revisione approvata e le istruzioni portabili, quindi consegna all’Orchestrator un [passaggio strutturato](04-passaggi-e-documentazione.md) riferito a una revisione precisa. Le questioni bloccanti restano esplicite: non si trasformano in assunzioni del Coder.

**Criterio di uscita:** un esecutore che non ha partecipato alle conversazioni deve poter capire dal repository cosa realizzare, cosa non cambiare e come dimostrare il risultato. Lo stesso materiale deve consentire di scegliere tra il percorso Hermes e l’alternativa FreeHand.
