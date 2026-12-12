# Stile del codice ed efficienza del contesto

## Nomi e struttura

Usa il nome che un collega cercherebbe partendo dall’issue. Conserva il lessico e la lingua del progetto. A parità di significato preferisci parole precise a prefissi ridondanti. Un nome breve è adatto se il suo ambito è evidente; un nome lungo non compensa un’astrazione sbagliata.

| Evita | Preferisci se questo è il significato |
|---|---|
| `utils.py`, `helpers.ts` per regole di fatturazione | `billing.py`, `invoiceTotals.ts` |
| `process(x, y)` | `payable_total_cents(subtotal_cents, credit_cents)` |
| `flag`, `check()` | `is_overdue`, `can_export_readings()` |
| `data`, `result2`, `tmp` oltre il loro ambito immediato | `filtered_readings`, `remaining_credit_cents` |
| `1000` ripetuto in conversioni e timeout | Unità nel nome e conversione in un solo punto |

**Esempio.** Questa regola ha senso solo se il contratto stabilisce che il credito non genera un totale negativo:

```python
def payable_total_cents(subtotal_cents: int, credit_cents: int) -> int:
    return max(0, subtotal_cents - credit_cents)
```

Il test `test_credit_cannot_make_total_negative` mostra il limite. Non aggiungere una docstring che traduce il nome né un commento che descrive `max`.

## Quando lasciare un commento

Prima prova, nell’ordine, un nome più preciso, una condizione esplicita, una funzione con un confine naturale e un test del caso limite. Se resta un’informazione che chi modifica il codice potrebbe perdere, commentala accanto alla riga interessata.

```python
# Il lettore legacy interpreta lo zero come «nessun limite»; rimuovere dopo il ritiro del firmware v1.
```

Questo è un esempio illustrativo, non un vincolo dei progetti. Per un workaround reale indica una causa verificata e, quando nota, la condizione per rimuoverlo. Un riferimento breve alla decisione è preferibile a una storia del problema. Se il vincolo non è accertato, non inventarlo.

- Niente commenti narrativi, intestazioni ornamentali, codice disattivato, changelog nei sorgenti o spiegazioni ripetute nei test. Non aggiungere docstring o JSDoc a funzioni interne autoesplicative.
- Per una API pubblica documenta solo ciò che la firma non esprime: unità, effetti collaterali, eccezioni, limiti o comportamento di compatibilità. Conserva i testi da cui framework, help o generatori ricavano informazioni necessarie.
- Conserva licenze, direttive per compilatore e strumenti, avvisi di generazione e vincoli di sicurezza o concorrenza. Non eliminare commenti utili preesistenti per raggiungere una percentuale. Una deroga puntuale al linter richiede un motivo concreto e la regola specifica.

## Semplicità senza scorciatoie

- Prima cerca l’implementazione canonica del comportamento: lo stesso filtro deve avere la stessa semantica nella vista e nell’esportazione. Non duplicare regole di business. Non astrarre due casi solo perché oggi hanno codice simile.
- Preferisci flusso esplicito e responsabilità coese. Niente gerarchie per ipotetiche estensioni, ma nemmeno funzioni microscopiche che obbligano a saltare tra file senza aggiungere significato.
- Non nascondere errori con un risultato vuoto, una cattura generica o un retry illimitato. Gestisci i casi previsti al confine corretto. Se il comportamento di errore cambia il contratto, portalo all’Orchestrator.
- Non modificare a mano artefatti generati: cambia la fonte e rigenera con il comando del progetto. Non aggiungere interruttori, eccezioni hardcoded per il test o `TODO` al posto della soluzione. Una lacuna reale va segnalata sulla PR, non nascosta.

## Un solo posto per ciascuna informazione

| Informazione | Destinazione |
|---|---|
| Operazione e concetti | Codice, tipi e nomi |
| Esempi e regressioni | Test leggibili attraverso le interfacce osservabili |
| Vincolo locale sorprendente | Commento breve vicino al punto vincolato |
| Funzionamento, limiti, verifiche ripetibili | Markdown della feature |
| Perché questa modifica, risultati sullo SHA corrente, rischi | PR e commento di consegna |
| Decisione generale o proposta per un file condiviso | Orchestrator |

Un buon controllo finale: chi riceve una segnalazione può trovare il comportamento cercando una parola del dominio, capire la regola dal test e riprodurre il problema dal Markdown senza aprire tutta la cronologia della PR?
