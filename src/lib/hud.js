// Disegno dell'interfaccia "da macchina": riquadri sui tratti, blob, linea di scansione, scritte.

const CHIARO = 'rgba(215, 221, 228, 0.92)'
const SPENTO = 'rgba(215, 221, 228, 0.45)'
const ACCENTO = '#8fd9d0'

// gruppi di punti del volto per ogni tratto (indici di MediaPipe)
const TRATTI = [
  { nome: 'occhio a', punti: [33, 133, 159, 145, 158, 153], misura: 'larghezzaOcchio' },
  { nome: 'occhio b', punti: [362, 263, 386, 374, 385, 380], misura: 'larghezzaOcchio' },
  { nome: 'sopracciglio', punti: [70, 63, 105, 66, 107, 300, 293, 334, 296, 336], misura: 'distanzaOcchi' },
  { nome: 'naso', punti: [129, 358, 168, 1, 2], misura: 'larghezzaNaso' },
  { nome: 'bocca', punti: [61, 291, 0, 17, 13, 14, 37, 267], misura: 'larghezzaBocca' },
  { nome: 'mascella', punti: [172, 397, 152, 136, 365], misura: 'larghezzaMascella' },
]

function riquadro(p, punti, pad = 0.12) {
  let x0 = 1, y0 = 1, x1 = 0, y1 = 0
  for (const i of punti) {
    x0 = Math.min(x0, p[i].x); x1 = Math.max(x1, p[i].x)
    y0 = Math.min(y0, p[i].y); y1 = Math.max(y1, p[i].y)
  }
  const w = x1 - x0, h = y1 - y0
  return { x0: x0 - w * pad, x1: x1 + w * pad, y0: y0 - h * pad * 2, y1: y1 + h * pad * 2 }
}

// Zona in cui cerco i blob (volto + busto) e riquadro del busto, in coordinate 0..1 del video
export function zonaPersona(p, aspect) {
  const top = p[10], chin = p[152]
  const faceH = chin.y - top.y
  const faceW = Math.hypot((p[454].x - p[234].x) * aspect, p[454].y - p[234].y) / aspect
  const cx = chin.x
  const clamp = (v) => Math.max(0, Math.min(1, v))
  return {
    reg: { x0: clamp(cx - faceW * 1.5), x1: clamp(cx + faceW * 1.5), y0: clamp(top.y - faceH * 0.4), y1: clamp(chin.y + faceH * 1.5) },
    busto: { x0: clamp(cx - faceW * 1.45), x1: clamp(cx + faceW * 1.45), y0: clamp(chin.y + faceH * 0.1), y1: clamp(chin.y + faceH * 1.5) },
  }
}

function rettangolo(ctx, map, b) {
  const x0 = map.sx(b.x1), x1 = map.sx(b.x0) // lo specchio scambia i lati
  const y0 = map.sy(b.y0), y1 = map.sy(b.y1)
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 }
}

function angoli(ctx, r, l) {
  l = Math.min(l, r.w / 2, r.h / 2)
  for (const [cx, cy, dx, dy] of [[r.x, r.y, 1, 1], [r.x + r.w, r.y, -1, 1], [r.x, r.y + r.h, 1, -1], [r.x + r.w, r.y + r.h, -1, -1]]) {
    ctx.beginPath()
    ctx.moveTo(cx + dx * l, cy)
    ctx.lineTo(cx, cy)
    ctx.lineTo(cx, cy + dy * l)
    ctx.stroke()
  }
}

function testo(ctx, s, x, y, colore = CHIARO, size = 10, align = 'left') {
  ctx.save()
  ctx.font = `${size}px "SF Mono", ui-monospace, Menlo, monospace`
  ctx.textAlign = align
  ctx.textBaseline = 'alphabetic'
  ctx.lineWidth = 3
  ctx.lineJoin = 'round'
  ctx.strokeStyle = 'rgba(0, 0, 0, 0.85)' // contorno scuro per leggere anche sui fondi chiari
  ctx.strokeText(s, x, y)
  ctx.fillStyle = colore
  ctx.fillText(s, x, y)
  ctx.restore()
}

// dati: { p, blobs, reg, busto, misure, progresso, idPresenza, t }
export function disegnaHud(ctx, W, H, map, dati) {
  const { p, blobs, reg, busto, misure, progresso, idPresenza, t } = dati

  // 1) blob: macchie chiare (piene) e scure (tratteggiate)
  ctx.lineWidth = 1
  for (const b of blobs) {
    const r = rettangolo(ctx, map, b)
    ctx.strokeStyle = b.chiaro ? CHIARO : SPENTO
    ctx.setLineDash(b.chiaro ? [] : [3, 3])
    ctx.strokeRect(Math.round(r.x) + 0.5, Math.round(r.y) + 0.5, Math.round(r.w), Math.round(r.h))
    ctx.setLineDash([])
    testo(ctx, `b${String(b.id).padStart(2, '0')}`, r.x + 2, r.y - 3, b.chiaro ? CHIARO : SPENTO, 9)
  }

  // 2) busto
  const rb = rettangolo(ctx, map, busto)
  ctx.strokeStyle = SPENTO
  ctx.setLineDash([6, 5])
  ctx.strokeRect(rb.x, rb.y, rb.w, rb.h)
  ctx.setLineDash([])
  testo(ctx, 'busto', rb.x + 6, rb.y + 14, SPENTO, 10)

  // 3) tratti del volto, con la loro misura
  ctx.strokeStyle = ACCENTO
  ctx.lineWidth = 1.5
  for (const tr of TRATTI) {
    const r = rettangolo(ctx, map, riquadro(p, tr.punti))
    angoli(ctx, r, 8)
    const v = misure[tr.misura]
    const etichetta = `${tr.nome}  ${v === undefined ? '—' : v.toFixed(3)}`
    const lato = r.x + r.w / 2 > W / 2 ? 1 : -1 // l'etichetta esce verso il bordo vicino
    const x = lato === 1 ? r.x + r.w + 14 : r.x - 14
    const y = r.y + r.h / 2
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(lato === 1 ? r.x + r.w : r.x, y)
    ctx.lineTo(x - lato * 4, y)
    ctx.stroke()
    testo(ctx, etichetta, x, y + 3, ACCENTO, 10, lato === 1 ? 'left' : 'right')
    ctx.lineWidth = 1.5
  }

  // 4) riquadro generale del volto
  const rv = rettangolo(ctx, map, riquadro(p, [10, 152, 234, 454], 0.04))
  ctx.strokeStyle = CHIARO
  ctx.lineWidth = 2
  angoli(ctx, rv, Math.min(rv.w, rv.h) * 0.2)

  // 5) linea di scansione che scende sulla zona della persona
  const rz = rettangolo(ctx, map, reg)
  const ciclo = (t / 2600) % 1
  const y = rz.y + ciclo * rz.h
  const g = ctx.createLinearGradient(0, y - 24, 0, y)
  g.addColorStop(0, 'rgba(143, 217, 208, 0)')
  g.addColorStop(1, 'rgba(143, 217, 208, 0.28)')
  ctx.fillStyle = g
  ctx.fillRect(rz.x, y - 24, rz.w, 24)
  ctx.fillStyle = ACCENTO
  ctx.fillRect(rz.x, y, rz.w, 1)

  // 6) scritte tecniche in basso
  const base = H - 22
  const perc = Math.round(progresso * 100)
  testo(ctx, `presenza #${idPresenza}`, 24, base - 34, CHIARO, 11)
  testo(ctx, progresso < 1 ? `lettura dei tratti ${String(perc).padStart(3, '0')}%` : 'lettura completata', 24, base - 18, ACCENTO, 11)
  // barra di avanzamento
  ctx.strokeStyle = SPENTO
  ctx.lineWidth = 1
  ctx.strokeRect(24.5, base - 8.5, 220, 5)
  ctx.fillStyle = ACCENTO
  ctx.fillRect(25, base - 8, 219 * progresso, 4)
  // fila di numeri che scorre
  const nums = Object.values(misure).map((v) => v.toFixed(4)).join('   ')
  const s = '   ' + nums
  const sc = Math.floor(t / 90) % Math.max(1, s.length)
  testo(ctx, (s + s).slice(sc, sc + 90), 270, base - 6, SPENTO, 10)
}
