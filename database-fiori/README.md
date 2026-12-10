# Database delle immagini dei fiori

- `fiori.json`: l'elenco. Per ogni fiore: nome scientifico, nome comune, gruppo, `file` (il ritaglio), `originale` (la foto con lo sfondo), autore, licenza e pagina di origine.
- `immagini/`: i fiori **senza sfondo**, PNG trasparenti, **tutti 900 × 600 pixel (3:2)**, con il fiore ritagliato, ingrandito per stare nella tela con un piccolo margine e **centrato**.
- `originali/`: le foto originali con lo sfondo (JPG, larghe al massimo 960 pixel). Servono per rifare i ritagli.
- `galleria.html`: pagina per guardare tutte le foto (aprire con il server del progetto).

Le foto vengono da Wikimedia Commons con licenze libere (CC BY, CC BY-SA, CC0). Chi le usa deve **citare l'autore e la licenza**
(per esempio in una pagina "crediti" dell'installazione). Le licenze BY-SA chiedono anche di condividere
le versioni modificate con la stessa licenza.

Il ritaglio è stato fatto con il riconoscimento del soggetto di macOS (Vision). Centrato = al centro del riquadro del fiore intero (con lo stelo, se c'è).

Elenco dei fiori scelti: `../FIORI-SAN-MARINO.md`.
