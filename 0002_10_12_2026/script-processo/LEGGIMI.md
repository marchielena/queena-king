# Script del processo (scansione -> pixel -> fiore)

Copie leggibili del codice dentro il file TouchDesigner (il .toe non e' su GitHub perche' contiene il plugin MediaPipe da 178 MB).

- identita.py: regia (attesa, scansione 8 s, trasformazione, fiore) e scelta del fiore dall'identita'. Tasto 1 -> ricomincia().
- macchina.py: chiama passo() a ogni fotogramma.
- tasto_1.py: il tasto 1 riavvia tutto.
- cambia_fiore.py: carica il fiore dal database-fiori locale.

## Dal volto al fiore (aggiornamento)
- `analizza_fiori.py`: misura ogni foto del database (petali, foglie, grandezza dei petali, prospettiva) e scrive `0002_10_12_2026/fiori-caratteristiche.json`. Si rilancia se il database cambia.
- `identita.py`: in 4 secondi di scansione misura 4 numeri del volto (distanza occhi, larghezza naso, forma del viso, rotazione della testa), li collega alle 4 caratteristiche del fiore e sceglie la foto piu' vicina. La spiegazione completa e' in cima al file.

- `fiore_procedurale.py`: disegna il fiore finale con i 4 numeri del volto (petali, foglie, grandezza, prospettiva); i colori li prende dalla foto del database scelta. Nella smaterializzazione la persona diventa una nuvola di punti con grana, righe di glitch e punti piu' piccoli.
