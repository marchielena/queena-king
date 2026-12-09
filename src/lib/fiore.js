// Il fiore astratto: linee sottili e puntini luminosi (stelo, rami, petali, filamenti).
// Ogni pezzo ha un "ordine di crescita" u tra 0 e 1: lo stelo nasce per primo, i filamenti per ultimi.

const clamp = (v, a, b) => Math.max(a, Math.min(b, v))

function rng(seme) {
  let a = seme >>> 0
  return () => {
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

const bez = (p0, p1, p2, p3, t) => {
  const u = 1 - t
  return {
    x: u * u * u * p0.x + 3 * u * u * t * p1.x + 3 * u * t * t * p2.x + t * t * t * p3.x,
    y: u * u * u * p0.y + 3 * u * u * t * p1.y + 3 * u * t * t * p2.y + t * t * t * p3.y,
  }
}

// Spostamento orizzontale dovuto al "vento": più in alto, più ondeggia
export function onda(x, y, t, fiore, par) {
  const h = clamp((fiore.yBase - y) / (fiore.yBase - fiore.yCima), 0, 1)
  return Math.sin(t * 0.9 + y * 0.011) * par.sway * fiore.H * 0.018 * h * h
}

export function generaFiore(dna, W, H, par) {
  const r = rng(dna.seme)
  const cx = W / 2
  const yBase = H * 0.94
  const yCima = yBase - H * 0.62 * dna.altezza * par.scala
  const R = H * 0.17 * dna.raggio * par.scala
  const poli = []
  const col = (c) => c.join(',')
  const cPetalo = col(dna.colori.petalo), cStelo = col(dna.colori.stelo), cFil = col(dna.colori.filamento)

  // stelo
  const curva = dna.curva * H * 0.14
  const a = { x: cx, y: yBase }, d = { x: cx, y: yCima }
  const b = { x: cx + curva, y: yBase - (yBase - yCima) * 0.35 }
  const c2 = { x: cx - curva, y: yBase - (yBase - yCima) * 0.7 }
  const stelo = Array.from({ length: 70 }, (_, i) => bez(a, b, c2, d, i / 69))
  poli.push({ pts: stelo, u0: 0, u1: 0.32, col: cStelo, linea: true, alpha: 1 })

  // rami laterali, ognuno con una foglia piccola e un nodo luminoso in punta
  for (let i = 0; i < dna.rami; i++) {
    const t = 0.18 + (0.55 * (i + 0.5)) / dna.rami
    const base = stelo[Math.floor(t * 69)]
    const lato = i % 2 ? 1 : -1
    const lung = H * (0.07 + r() * 0.07)
    const p1 = { x: base.x + lato * lung * 0.4, y: base.y - lung * 0.15 }
    const p2 = { x: base.x + lato * lung * 0.9, y: base.y - lung * 0.55 }
    const p3 = { x: base.x + lato * lung, y: base.y - lung * 0.95 }
    const u0 = 0.14 + t * 0.2
    poli.push({ pts: Array.from({ length: 18 }, (_, j) => bez(base, p1, p2, p3, j / 17)), u0, u1: u0 + 0.12, col: cStelo, linea: true, nodo: true, alpha: 0.9 })
    // foglia
    const ang = Math.atan2(p3.y - base.y, p3.x - base.x)
    poli.push(petalo(base, ang, lung * 0.9, lung * 0.22, 1.1, u0 + 0.04, u0 + 0.16, cStelo, 0.7))
  }

  // petali: due giri, quello interno più corto e ruotato
  const N = dna.petali
  for (let giro = 0; giro < 2; giro++) {
    for (let i = 0; i < N; i++) {
      const ang = -Math.PI / 2 + ((i + giro * 0.5) / N) * Math.PI * 2
      const L = R * (giro ? 0.62 : 1) * (0.9 + r() * 0.25)
      const Wd = R * 0.5 * dna.apertura * (giro ? 0.8 : 1)
      const u0 = 0.32 + (giro * 0.18 + (i / N) * 0.3)
      poli.push(petalo(d, ang, L, Wd, dna.punta, u0, u0 + 0.16, cPetalo, giro ? 0.75 : 1, true))
    }
  }

  // filamenti: raggi sottili con un nodo in punta
  for (let j = 0; j < dna.filamenti; j++) {
    const ang = r() * Math.PI * 2
    const len = R * (0.22 + 0.5 * r())
    const mid = { x: d.x + Math.cos(ang + 0.3) * len * 0.55, y: d.y + Math.sin(ang + 0.3) * len * 0.55 }
    const end = { x: d.x + Math.cos(ang) * len, y: d.y + Math.sin(ang) * len }
    const u0 = 0.62 + (j / dna.filamenti) * 0.25
    poli.push({ pts: Array.from({ length: 10 }, (_, q) => bez(d, mid, mid, end, q / 9)), u0, u1: u0 + 0.12, col: cFil, linea: true, nodo: true, alpha: 0.8 })
  }

  // anelli di puntini attorno al centro
  for (let g = 0; g < 2; g++) {
    const rr = R * (0.1 + g * 0.1), nn = 22 + g * 10
    poli.push({ pts: Array.from({ length: nn }, (_, i) => ({ x: d.x + Math.cos((i / nn) * 6.2832) * rr, y: d.y + Math.sin((i / nn) * 6.2832) * rr })), u0: 0.6 + g * 0.1, u1: 0.78 + g * 0.1, col: cFil, linea: false, alpha: 1 })
  }

  // punti di arrivo per i granelli, in ordine di crescita
  const punti = []
  for (const po of poli) {
    po.pts.forEach((p, i) => {
      const u = po.u0 + (po.u1 - po.u0) * (i / Math.max(1, po.pts.length - 1))
      punti.push({ x: p.x, y: p.y, u, c: po.col.split(',').map(Number) })
    })
  }
  punti.sort((p, q) => p.u - q.u)

  return { poli, punti, yBase, yCima, H, centro: d }
}

// Contorno di un petalo (o foglia) con tre nervature interne
function petalo(origine, ang, L, Wd, esponente, u0, u1, colore, alpha, nervature = false) {
  const ca = Math.cos(ang), sa = Math.sin(ang)
  const pt = (s, lato) => {
    const w = Wd * Math.pow(Math.sin(Math.PI * Math.min(s, 0.999)), esponente) * lato
    return { x: origine.x + ca * L * s - sa * w, y: origine.y + sa * L * s + ca * w }
  }
  const N = 14
  const pts = []
  for (let i = 0; i <= N; i++) pts.push(pt(i / N, 1))
  for (let i = N - 1; i >= 0; i--) pts.push(pt(i / N, -1))
  const po = { pts, u0, u1, col: colore, linea: true, chiusa: true, alpha }
  if (nervature) po.nervature = [-0.5, 0, 0.5].map((f) => Array.from({ length: 8 }, (_, i) => {
    const s = 0.08 + (i / 7) * 0.8
    const w = Wd * Math.pow(Math.sin(Math.PI * s), esponente) * f
    return { x: origine.x + ca * L * s - sa * w, y: origine.y + sa * L * s + ca * w }
  }))
  return po
}

// g = quanto è cresciuto (0..1), t = secondi, per il vento
export function disegnaFiore(ctx, fiore, g, t, par) {
  const sw = (p) => ({ x: p.x + onda(p.x, p.y, t, fiore, par), y: p.y })
  ctx.lineJoin = 'round'
  for (const po of fiore.poli) {
    const f = clamp((g - po.u0) / (po.u1 - po.u0), 0, 1)
    if (f <= 0) continue
    const n = Math.floor(f * (po.pts.length - 1)) + 1
    const rgb = po.col
    if (po.linea) {
      ctx.strokeStyle = `rgba(${rgb},${0.7 * po.alpha})`
      ctx.lineWidth = par.spessore
      ctx.beginPath()
      for (let i = 0; i < n; i++) {
        const p = sw(po.pts[i])
        i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)
      }
      if (po.chiusa && f >= 1) {
        ctx.closePath()
        ctx.fillStyle = `rgba(${rgb},0.07)`
        ctx.fill()
      }
      ctx.stroke()
      if (po.nervature && f >= 1) {
        ctx.strokeStyle = `rgba(${rgb},${0.3 * po.alpha})`
        ctx.lineWidth = Math.max(0.5, par.spessore * 0.6)
        for (const ner of po.nervature) {
          ctx.beginPath()
          ner.forEach((q, i) => { const p = sw(q); i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y) })
          ctx.stroke()
        }
      }
    }
    // puntini lungo la linea
    ctx.fillStyle = `rgba(${rgb},${0.9 * po.alpha})`
    const salto = po.linea ? 3 : 1
    for (let i = 0; i < n; i += salto) {
      const p = sw(po.pts[i])
      ctx.fillRect(p.x - 1, p.y - 1, 2, 2)
    }
    // nodo luminoso in punta
    if (po.nodo && f >= 1) {
      const p = sw(po.pts[po.pts.length - 1])
      ctx.fillStyle = `rgba(${rgb},0.25)`
      ctx.beginPath(); ctx.arc(p.x, p.y, 6, 0, 6.2832); ctx.fill()
      ctx.fillStyle = 'rgba(235,245,250,0.95)'
      ctx.beginPath(); ctx.arc(p.x, p.y, 2, 0, 6.2832); ctx.fill()
    }
  }
}
