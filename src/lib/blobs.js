// Blob tracking: trova le macchie chiare e scure dell'immagine nella zona della persona
// e le segue da un fotogramma all'altro, dando a ognuna un numero.

const GW = 64 // risoluzione di lavoro: piccola, così è velocissimo
const buf = document.createElement('canvas')
const bctx = buf.getContext('2d', { willReadFrequently: true })
let precedenti = []
let prossimoId = 1

export function azzeraBlob() {
  precedenti = []
  prossimoId = 1
}

// reg: zona in coordinate 0..1 del video. Restituisce i blob in coordinate 0..1 del video.
export function trovaBlob(sorgente, vw, vh, reg) {
  const rw = (reg.x1 - reg.x0) * vw
  const rh = (reg.y1 - reg.y0) * vh
  if (rw < 8 || rh < 8) return []
  const gw = GW
  const gh = Math.max(8, Math.round((GW * rh) / rw))
  buf.width = gw
  buf.height = gh
  bctx.drawImage(sorgente, reg.x0 * vw, reg.y0 * vh, rw, rh, 0, 0, gw, gh)
  const px = bctx.getImageData(0, 0, gw, gh).data

  const lum = new Float32Array(gw * gh)
  let somma = 0
  for (let i = 0; i < lum.length; i++) {
    lum[i] = 0.299 * px[i * 4] + 0.587 * px[i * 4 + 1] + 0.114 * px[i * 4 + 2]
    somma += lum[i]
  }
  const media = somma / lum.length
  const cls = new Int8Array(lum.length)
  for (let i = 0; i < lum.length; i++) cls[i] = lum[i] > media * 1.25 ? 1 : lum[i] < media * 0.6 ? -1 : 0

  // raggruppa le celle vicine della stessa classe
  const visto = new Uint8Array(lum.length)
  const trovati = []
  for (let s = 0; s < cls.length; s++) {
    if (!cls[s] || visto[s]) continue
    const tipo = cls[s]
    const pila = [s]
    visto[s] = 1
    let x0 = gw, y0 = gh, x1 = 0, y1 = 0, n = 0
    while (pila.length) {
      const i = pila.pop()
      const x = i % gw, y = (i / gw) | 0
      n++
      if (x < x0) x0 = x
      if (x > x1) x1 = x
      if (y < y0) y0 = y
      if (y > y1) y1 = y
      for (const j of [i - 1, i + 1, i - gw, i + gw]) {
        if (j < 0 || j >= cls.length || visto[j] || cls[j] !== tipo) continue
        if ((j === i - 1 && x === 0) || (j === i + 1 && x === gw - 1)) continue
        visto[j] = 1
        pila.push(j)
      }
    }
    // scarto le macchie troppo piccole e quelle enormi (sfondo)
    if (n < 5 || (x1 - x0 + 1) > gw * 0.45 || (y1 - y0 + 1) > gh * 0.45) continue
    const W = reg.x1 - reg.x0, H = reg.y1 - reg.y0
    trovati.push({
      x0: reg.x0 + (x0 / gw) * W, x1: reg.x0 + ((x1 + 1) / gw) * W,
      y0: reg.y0 + (y0 / gh) * H, y1: reg.y0 + ((y1 + 1) / gh) * H,
      area: n, chiaro: tipo === 1,
    })
  }
  trovati.sort((a, b) => b.area - a.area)
  const migliori = trovati.slice(0, 14)

  // ognuno eredita il numero del blob più vicino del fotogramma prima
  const liberi = new Set(precedenti.map((_, i) => i))
  const risultato = migliori.map((b) => {
    const cx = (b.x0 + b.x1) / 2, cy = (b.y0 + b.y1) / 2
    let best = -1, bestD = 0.07
    for (const i of liberi) {
      const p = precedenti[i]
      const dd = Math.hypot((p.x0 + p.x1) / 2 - cx, (p.y0 + p.y1) / 2 - cy)
      if (dd < bestD) { bestD = dd; best = i }
    }
    if (best >= 0) {
      liberi.delete(best)
      const p = precedenti[best]
      const k = 0.4
      return {
        ...b, id: p.id,
        x0: p.x0 + (b.x0 - p.x0) * k, x1: p.x1 + (b.x1 - p.x1) * k,
        y0: p.y0 + (b.y0 - p.y0) * k, y1: p.y1 + (b.y1 - p.y1) * k,
      }
    }
    return { ...b, id: prossimoId++ }
  })
  precedenti = risultato
  return risultato
}
