# Patch scansione volto -> fiore (fiore_data-art_scansione.toe)

Come funziona: la camera trova il volto, 4 secondi di scansione con blob tracking misurano 4 numeri del volto
(distanza fra gli occhi, larghezza del naso, forma del viso, rotazione della testa). Ognuno e' collegato a una
caratteristica dei fiori del database (petali, foglie, grandezza dei petali, prospettiva): la persona riceve la foto
piu' vicina ai suoi numeri. Poi la persona diventa una nuvola di punti che si spezza e forma quel fiore.
Tasto **1** = ricomincia da capo. Il nodo `view` (dentro `/project1`) mostra tutto il processo.

## Per usarla (3 passi)
1. Scarica `release.zip` dalla pagina Releases di https://github.com/torinmb/mediapipe-touchdesigner (v0.6.1, open source)
   e copia `toxes/MediaPipe.tox` in `0002_10_12_2026/mediapipe/MediaPipe.tox`
   (e' troppo grande per GitHub, 178 MB, quindi NON e' nel repository).
2. Fai `git pull` per avere anche la cartella `database-fiori` e `fiori-caratteristiche.json`.
3. Apri `fiore_data-art_scansione.toe` con TouchDesigner 2025 e metti la camera davanti a un volto.

## Cartelle
- `script-processo/`: copia leggibile del codice dei nodi (identita, macchina, tasto_1, cambia_fiore, rete_blob) e
  `analizza_fiori.py`, che rimisura le foto del database e riscrive `fiori-caratteristiche.json` se il database cambia.
  Sono copie: il codice che gira e' dentro il `.toe`.
- `fiori-caratteristiche.json`: misure delle 168 foto del database.
