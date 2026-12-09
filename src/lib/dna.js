// Dal volto al "DNA" del fiore: le misure e i colori diventano pochi valori che decidono la forma.
import { intervalli } from './parametri'

const clamp = (v, a, b) => Math.max(a, Math.min(b, v))
const k = (v, [a, b], o0, o1) => o0 + (o1 - o0) * clamp((v - a) / (b - a), 0, 1)

function rgbToHsl([r, g, b]) {
  r /= 255; g /= 255; b /= 255
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b)
  let h = 0, s = 0
  const l = (mx + mn) / 2
  if (mx !== mn) {
    const d = mx - mn
    s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn)
    h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4
    h /= 6
  }
  return [h, s, l]
}

function hslToRgb([h, s, l]) {
  const f = (p, q, t) => {
    t = (t + 1) % 1
    return t < 1 / 6 ? p + (q - p) * 6 * t : t < 1 / 2 ? q : t < 2 / 3 ? p + (q - p) * (2 / 3 - t) * 6 : p
  }
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s
  const p = 2 * l - q
  return [f(p, q, h + 1 / 3), f(p, q, h), f(p, q, h - 1 / 3)].map((v) => Math.round(v * 255))
}

// Il colore vero della persona, acceso quanto basta per vedersi bene sul nero
export function vivace(rgb, quanto) {
  let [h, s, l] = rgbToHsl(rgb)
  s = clamp(s * (1 + quanto) + 0.18 * quanto, 0, 1)
  l = clamp(0.38 + l * 0.5 + 0.08 * quanto, 0.42, 0.85)
  return hslToRgb([h, s, l])
}

export function dnaDaMisure(m, colori, par) {
  const seme = Math.round(Object.values(m).reduce((a, v) => a + v * 1000, 0)) + 7
  return {
    seme,
    petali: Math.round(k(m.distanzaOcchi, intervalli.distanzaOcchi, 5, 13)),
    raggio: k(m.larghezzaOcchio, intervalli.larghezzaOcchio, 0.8, 1.25),
    apertura: k(m.larghezzaBocca, intervalli.larghezzaBocca, 0.55, 1),
    altezza: k(m.lunghezzaVolto, intervalli.lunghezzaVolto, 0.8, 1.15),
    punta: k(m.larghezzaMascella, intervalli.larghezzaMascella, 1.8, 0.6), // mascella larga: petali tondi
    filamenti: Math.round(k(m.larghezzaNaso, intervalli.larghezzaNaso, 18, 64)),
    rami: Math.round(k(m.lunghezzaNaso, intervalli.lunghezzaNaso, 2, 6)),
    curva: k(m.altezzaOcchio, intervalli.altezzaOcchio, -0.5, 0.5),
    colori: {
      petalo: vivace(colori.pelle, par.vivacita),
      stelo: vivace(colori.capelli, par.vivacita),
      filamento: vivace(colori.vestiti, par.vivacita),
    },
  }
}
