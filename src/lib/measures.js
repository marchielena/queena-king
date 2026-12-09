// Legge le proporzioni del volto dai punti di MediaPipe (478 punti, valori 0..1).
// Tutte le misure sono relative alla larghezza del volto: sono numeri, non una foto.

const d = (a, b) => Math.hypot(a.x - b.x, a.y - b.y)
const mid = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 })

export function faceMeasures(p, aspect) {
  // le coordinate sono 0..1 sulla larghezza e sull'altezza: le porto alla stessa scala
  const q = p.map((pt) => ({ x: pt.x * aspect, y: pt.y }))
  const faceW = d(q[234], q[454])
  const faceH = d(q[10], q[152])
  const eyeL = mid(q[33], q[133])
  const eyeR = mid(q[362], q[263])
  const jawW = d(q[172], q[397])
  return {
    distanzaOcchi: d(eyeL, eyeR) / faceW,
    lunghezzaVolto: faceH / faceW,
    larghezzaMascella: jawW / faceW,
    larghezzaOcchio: (d(q[33], q[133]) + d(q[362], q[263])) / 2 / faceW,
    altezzaOcchio: (d(q[159], q[145]) + d(q[386], q[374])) / 2 / faceW,
    larghezzaBocca: d(q[61], q[291]) / faceW,
    altezzaBocca: d(q[13], q[14]) / faceW,
    larghezzaNaso: d(q[129], q[358]) / faceW,
    lunghezzaNaso: d(q[6], q[1]) / faceW,
  }
}

// Riquadro del volto in coordinate 0..1
export function faceBox(p) {
  let x0 = 1, y0 = 1, x1 = 0, y1 = 0
  for (const pt of p) {
    if (pt.x < x0) x0 = pt.x
    if (pt.y < y0) y0 = pt.y
    if (pt.x > x1) x1 = pt.x
    if (pt.y > y1) y1 = pt.y
  }
  return { x0, y0, x1, y1 }
}

// Colore medio di un piccolo quadrato attorno a un punto (coordinate 0..1)
function patch(ctx, w, h, x, y, size = 10) {
  const px = Math.max(0, Math.min(w - size, Math.round(x * w - size / 2)))
  const py = Math.max(0, Math.min(h - size, Math.round(y * h - size / 2)))
  const data = ctx.getImageData(px, py, size, size).data
  let r = 0, g = 0, b = 0
  const n = data.length / 4
  for (let i = 0; i < data.length; i += 4) { r += data[i]; g += data[i + 1]; b += data[i + 2] }
  return [Math.round(r / n), Math.round(g / n), Math.round(b / n)]
}

// Colori di pelle, capelli e vestiti, presi in tre punti rispetto al volto
export function faceColors(ctx, w, h, p) {
  const top = p[10], chin = p[152]
  const faceH = chin.y - top.y
  const avg = (a, b) => a.map((v, i) => Math.round((v + b[i]) / 2))
  return {
    pelle: avg(patch(ctx, w, h, p[205].x, p[205].y), patch(ctx, w, h, p[425].x, p[425].y)),
    capelli: patch(ctx, w, h, top.x, top.y - faceH * 0.18),
    vestiti: patch(ctx, w, h, chin.x, Math.min(0.97, chin.y + faceH * 0.9), 16),
  }
}
