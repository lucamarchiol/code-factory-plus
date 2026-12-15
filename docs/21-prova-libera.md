# 21 · Primo incarico libero sul pilota privato

15 dicembre 2026. Il cron monouso delle 02:00 CET non ha prodotto il collaudo: al controllo era ancora pianificato, poi ha registrato un errore per interruzione. Nessuna seconda card. Avvio diretto dalla CLI Orchestrator (`oneshot`), senza nome di funzione, titolo codificato o operazioni di catalogo. Non è una prova Desktop.

> Aggiungi alla libreria del pilota una funzione che restituisca le parole uniche nell’ordine della prima comparsa, confrontandole senza distinguere maiuscole e minuscole e mantenendo la grafia originale. Usa gli spazi Unicode come separatori. Scrivi i test e integra su dev.

Board cf-pilot, progetto p_8fca4e4f, card t_09935862. Prima proposta del Coder: `unique_words(text)`. Base 23/23, RED 8 errori attesi, GREEN 31/31. Prova separata e transitoria su candidato in sandbox: 34/34 includendo sigma greco, spazi Unicode e ripetizioni. Test della factory: 55/55.

[PR 11](https://github.com/lucamarchiol/code-factory-plus-pilot/pull/11), head fc926486233405e6475c2a5cb12a894005d48cb0; review 6343221780 APPROVED e check CF Independent Review (6207103) e cf-pilot-python (15368) riusciti sulla stessa head. Merge su dev da Delivery alle 02:21:55 UTC: ec54af5d32ed08fb25cac3d6722baf1ce0d87a09.

Checkout VPS allineato, albero e6a430b5e3d3a75a06a83546ad03e1b01905eca7 uguale al candidato, 31/31 dopo il merge. [Issue 10](https://github.com/lucamarchiol/code-factory-plus-pilot/issues/10) chiusa completed. Accettazione nativa positiva sulla head e URL della PR 11, nessuna run residua, card done dopo 268 secondi. Nessun intervento di amministrazione tra richiesta e chiusura. Non è stato necessario il secondo giro.
