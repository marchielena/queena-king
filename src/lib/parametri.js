// Parametri da regolare a occhio con il pannello Tweakpane (tasto T).
export const par = {
  scala: 1, // grandezza del fiore
  spessore: 1.2, // spessore delle linee
  sway: 1, // quanto ondeggia
  vivacita: 0.6, // quanto si accendono i colori della persona
  durataFiore: 30, // secondi in cui il fiore resta visibile
}

// Intervalli tipici delle misure del volto: servono a tradurle in forme del fiore.
export const intervalli = {
  distanzaOcchi: [0.3, 0.5],
  lunghezzaVolto: [1.2, 1.8],
  larghezzaMascella: [0.6, 0.9],
  larghezzaOcchio: [0.15, 0.3],
  altezzaOcchio: [0.03, 0.1],
  larghezzaBocca: [0.28, 0.5],
  altezzaBocca: [0, 0.12],
  larghezzaNaso: [0.2, 0.4],
  lunghezzaNaso: [0.15, 0.35],
}
