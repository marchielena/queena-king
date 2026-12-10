# Script del processo (scansione -> pixel -> fiore)

Copie leggibili del codice dentro il file TouchDesigner (il .toe non e' su GitHub perche' contiene il plugin MediaPipe da 178 MB).

- identita.py: regia (attesa, scansione 8 s, trasformazione, fiore) e scelta del fiore dall'identita'. Tasto 1 -> ricomincia().
- macchina.py: chiama passo() a ogni fotogramma.
- tasto_1.py: il tasto 1 riavvia tutto.
- cambia_fiore.py: carica il fiore dal database-fiori locale.
