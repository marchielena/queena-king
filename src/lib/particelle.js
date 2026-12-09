// Scomposizione: la sagoma della persona si trasforma in tanti granelli che si staccano e volano via.
// I granelli hanno il colore vero del punto da cui nascono. Nessuna foto viene salvata.

import { onda } from './fiore'

const clamp = (v, a, b) => Math.max(a, Math.min(b, v))
const ease = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2)
// tempi della scena (secondi): i granelli si staccano, restano sospesi e poi corrono a formare il fiore
const INIZIO_RACCOLTA = 0.9, SPAZIO_RACCOLTA = 3.2, VIAGGIO = 2.2

const rand = (a, b) => a + Math.random() * (b - a)

export function creaScomposizione({ sorgente, segmentatore, reg, map, fiore = null, par = null }) {
  const vw = sorgente.videoWidth || sorgente.width
  const vh = sorgente.videoHeight || sorgente.height
  const { W, H, s, ox, oy } = map

  // copia del fotogramma: da qui prendo i colori
  const copia = document.createElement('canvas')
  copia.width = vw
  copia.height = vh
  const cctx = copia.getContext('2d', { willReadFrequently: true })
  cctx.drawImage(sorgente, 0, 0, vw, vh)
  const pixel = cctx.getImageData(0, 0, vw, vh).data

  // sagoma: 1 dove c'è la persona
  let persona = null, mw = vw, mh = vh
  try {
    const r = segmentatore.segment(copia)
    const m = r.categoryMask
    mw = m.width
    mh = m.height
    const dati = m.getAsUint8Array()
    // il modello non dice se la persona è 0 o 1: la persona è la classe che c'è sul volto (centro della zona)
    const cxm = Math.floor(((reg.x0 + reg.x1) / 2) * mw), cym = Math.floor((reg.y0 + (reg.y1 - reg.y0) * 0.4) * mh)
    let uno = 0, tot = 0
    const rr = Math.max(2, Math.floor(mw * 0.04))
    for (let y = cym - rr; y <= cym + rr; y += 2) for (let x = cxm - rr; x <= cxm + rr; x += 2) {
      if (x < 0 || y < 0 || x >= mw || y >= mh) continue
      tot++; if (dati[y * mw + x] > 0) uno++
    }
    const valePersona = uno / Math.max(1, tot) >= 0.5 ? 1 : 0
    persona = (x, y) => (dati[Math.min(mh - 1, y) * mw + Math.min(mw - 1, x)] > 0 ? 1 : 0) === valePersona
    r.close?.()
    m.close?.()
  } catch (e) {
    console.warn('Sagoma non disponibile, uso un ovale:', e)
    const cx = (reg.x0 + reg.x1) / 2, cy = (reg.y0 + reg.y1) / 2
    const rx = (reg.x1 - reg.x0) / 2, ry = (reg.y1 - reg.y0) / 2
    persona = (x, y) => ((x / vw - cx) / rx) ** 2 + ((y / vh - cy) / ry) ** 2 < 1
  }

  // un granello ogni "passo" pixel del video, solo dentro la sagoma e nella zona
  const zx0 = Math.floor(reg.x0 * vw), zx1 = Math.floor(reg.x1 * vw)
  const zy0 = Math.floor(reg.y0 * vh), zy1 = Math.floor(reg.y1 * vh)
  let passo = Math.max(2, Math.round(3.2 / s))
  const conta = (p) => { let n = 0; for (let y = zy0; y < zy1; y += p) for (let x = zx0; x < zx1; x += p) if (persona(x, y)) n++; return n }
  while (conta(passo) > 60000) passo++

  const n = conta(passo)
  const X = new Float32Array(n), Y = new Float32Array(n)
  const R = new Uint8Array(n), G = new Uint8Array(n), B = new Uint8Array(n)
  const ritardo = new Float32Array(n), vita = new Float32Array(n), forza = new Float32Array(n), fase = new Float32Array(n)
  const sz = Math.max(2, Math.round(passo * s * 0.85))

  const cx = ((reg.x0 + reg.x1) / 2) * vw, cy = (reg.y0 + (reg.y1 - reg.y0) * 0.35) * vh
  const maxD = Math.hypot(Math.max(cx - zx0, zx1 - cx), Math.max(cy - zy0, zy1 - cy))
  let i = 0
  for (let y = zy0; y < zy1; y += passo) {
    for (let x = zx0; x < zx1; x += passo) {
      if (!persona(x, y)) continue
      X[i] = W - (x * s + ox) // specchio
      Y[i] = y * s + oy
      const k = (y * vw + x) * 4
      R[i] = pixel[k]; G[i] = pixel[k + 1]; B[i] = pixel[k + 2]
      const dn = Math.hypot(x - cx, y - cy) / maxD
      ritardo[i] = fiore ? 0.2 + 0.5 * dn + rand(0, 0.3) : 0.9 + 2.6 * dn + rand(0, 1.5) // dai bordi verso il volto
      vita[i] = rand(2.5, 5.5)
      forza[i] = rand(0.4, 1.6)
      fase[i] = rand(0, 6.28)
      i++
    }
  }

  // arrivo sul fiore: chi parte prima va verso i punti nati prima (lo stelo), chi parte dopo verso i filamenti
  const partenza = new Float32Array(n)
  const tx = new Float32Array(n), ty = new Float32Array(n)
  const tr = new Uint8Array(n), tg = new Uint8Array(n), tb = new Uint8Array(n)
  if (fiore && fiore.punti.length) {
    const ordine = Array.from({ length: n }, (_, j) => j).sort(() => Math.random() - 0.5)
    const m = fiore.punti.length
    ordine.forEach((j, rango) => {
      const q = fiore.punti[Math.min(m - 1, Math.floor((rango / n) * m))]
      partenza[j] = INIZIO_RACCOLTA + (rango / n) * SPAZIO_RACCOLTA + rand(0, 0.4)
      tx[j] = q.x; ty[j] = q.y
      tr[j] = Math.min(255, q.c[0] + 30); tg[j] = Math.min(255, q.c[1] + 30); tb[j] = Math.min(255, q.c[2] + 30)
    })
  }
  const durata = fiore ? INIZIO_RACCOLTA + SPAZIO_RACCOLTA + VIAGGIO + par.durataFiore : 10

  // livello trasparente su cui scrivo i granelli un pixel alla volta (molto più veloce che disegnarli uno a uno)
  const livello = document.createElement('canvas')
  livello.width = W
  livello.height = H
  const lctx = livello.getContext('2d')
  const img = lctx.createImageData(W, H)
  const buf = img.data

  return {
    n,
    durata,
    // quanto è cresciuto il fiore (0..1) al tempo t
    crescita: (t) => clamp((t - INIZIO_RACCOLTA - 0.6) / (SPAZIO_RACCOLTA + VIAGGIO - 0.6), 0, 1),
    // t = secondi dall'inizio della scomposizione
    disegna(ctx, t) {
      buf.fill(0)
      for (let j = 0; j < n; j++) {
        const lt = Math.min(t - ritardo[j], 2.2) // dopo un po' i granelli restano sospesi, non scappano via
        let x = X[j], y = Y[j], a = 1
        let r = R[j], g = G[j], b = B[j], tam = sz
        if (fiore) {
          // nessuna deriva: i granelli restano al loro posto (con un tremolio) finché non partono verso il fiore
          const tr0 = Math.min(1, t / 0.6) * 1.4
          x += Math.sin(fase[j] + t * 17) * tr0
          y += Math.cos(fase[j] * 1.3 + t * 15) * tr0
        } else if (lt <= 0) {
          // prima di staccarsi, un leggero tremolio
          const tr0 = Math.min(1, t / 1.5) * 1.6
          x += Math.sin(fase[j] + t * 17) * tr0
          y += Math.cos(fase[j] * 1.3 + t * 15) * tr0
        } else {
          // vento verso l'alto e a destra, con vortici: filamenti simili a radici
          const f = forza[j]
          x += (lt * lt * 38 + Math.sin(Y[j] * 0.018 + lt * 2.2 + fase[j]) * 26 * lt) * f
          y += -lt * lt * 22 * f + Math.cos(X[j] * 0.016 + lt * 1.7 + fase[j]) * 18 * lt
          if (!fiore) a = Math.max(0, 1 - Math.max(0, t - ritardo[j] - 1.2) / vita[j])
        }
        if (fiore && t >= partenza[j]) {
          const k = ease(clamp((t - partenza[j]) / VIAGGIO, 0, 1))
          const txj = tx[j] + onda(tx[j], ty[j], t, fiore, par)
          x += (txj - x) * k
          y += (ty[j] - y) * k
          r += (tr[j] - r) * k; g += (tg[j] - g) * k; b += (tb[j] - b) * k
          if (k > 0.6) tam = Math.max(2, sz - 1)
        }
        if (a <= 0.01) continue
        const px = x | 0, py = y | 0
        if (px < 0 || py < 0 || px + tam >= W || py + tam >= H) continue
        const A = (a * 255) | 0
        for (let dy = 0; dy < tam; dy++) {
          let o = ((py + dy) * W + px) * 4
          for (let dx = 0; dx < tam; dx++, o += 4) {
            buf[o] = r; buf[o + 1] = g; buf[o + 2] = b; buf[o + 3] = A
          }
        }
      }
      lctx.putImageData(img, 0, 0)
      ctx.drawImage(livello, 0, 0)
    },
  }
}

// Il video si disfa a strisce orizzontali (glitch) e poi sparisce lasciando solo i granelli
export function disegnaVideoGlitch(ctx, video, map, t) {
  const { W, H, s, ox, oy } = map
  const vw = video.videoWidth || video.width
  const vh = video.videoHeight || video.height
  const alpha = t < 0.5 ? 1 : Math.max(0, 1 - (t - 0.5) / 1.7)
  if (alpha <= 0) return
  ctx.save()
  ctx.globalAlpha = alpha
  ctx.filter = 'grayscale(1) contrast(1.15) brightness(0.75)'
  const strisce = 16
  const forzaGlitch = t < 2.2 ? Math.min(1, t / 0.6) * 60 : 0
  const seme = Math.floor(t * 11) // cambia ~11 volte al secondo
  for (let b = 0; b < strisce; b++) {
    const y0 = (b / strisce) * vh, h = vh / strisce
    const casuale = Math.sin(seme * 12.9898 + b * 78.233) * 43758.5453
    const spost = ((casuale - Math.floor(casuale)) - 0.5) * 2 * forzaGlitch
    ctx.save()
    ctx.beginPath()
    ctx.rect(0, y0 * s + oy, W, h * s + 1)
    ctx.clip()
    ctx.translate(W + spost, 0)
    ctx.scale(-1, 1)
    ctx.drawImage(video, ox, oy, vw * s, vh * s)
    ctx.restore()
  }
  ctx.restore()
}
