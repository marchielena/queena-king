<script setup>
import { onBeforeUnmount, reactive, ref } from 'vue'
import { creaFaceLandmarker } from './lib/face'
import { faceBox, faceColors, faceMeasures } from './lib/measures'

const stato = ref('start') // start | caricamento | attesa | scansione | errore
const errore = ref('')
const canvas = ref(null)
const video = document.createElement('video')
video.playsInline = true
video.muted = true

// numeri letti dal volto (addolciti nel tempo per non tremare)
const misure = reactive({})
const colori = reactive({ pelle: [0, 0, 0], capelli: [0, 0, 0], vestiti: [0, 0, 0] })

const etichette = {
  distanzaOcchi: 'distanza occhi',
  lunghezzaVolto: 'lunghezza volto',
  larghezzaMascella: 'larghezza mascella',
  larghezzaOcchio: 'larghezza occhio',
  altezzaOcchio: 'altezza occhio',
  larghezzaBocca: 'larghezza bocca',
  altezzaBocca: 'altezza bocca',
  larghezzaNaso: 'larghezza naso',
  lunghezzaNaso: 'lunghezza naso',
}

let landmarker = null
let raf = 0
let stream = null
let ultimoTempo = -1
let facciaPersa = 0
const letture = document.createElement('canvas') // copia non specchiata, solo per leggere i colori
const lettureCtx = letture.getContext('2d', { willReadFrequently: true })

const liscia = (vecchio, nuovo, k = 0.15) => (vecchio === undefined ? nuovo : vecchio + (nuovo - vecchio) * k)

async function avvia() {
  try {
    stato.value = 'caricamento'
    landmarker = await creaFaceLandmarker()
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' },
      audio: false,
    })
    video.srcObject = stream
    await video.play()
    letture.width = video.videoWidth
    letture.height = video.videoHeight
    stato.value = 'attesa'
    ciclo()
  } catch (e) {
    errore.value = e?.name === 'NotAllowedError'
      ? 'Il permesso per la videocamera è stato negato. Consentilo dalle impostazioni del browser e ricarica la pagina.'
      : `Qualcosa non ha funzionato: ${e?.message || e}`
    stato.value = 'errore'
  }
}

function ciclo() {
  raf = requestAnimationFrame(ciclo)
  const c = canvas.value
  if (!c || video.readyState < 2) return
  const W = (c.width = window.innerWidth)
  const H = (c.height = window.innerHeight)
  const ctx = c.getContext('2d')
  const vw = video.videoWidth, vh = video.videoHeight
  const s = Math.max(W / vw, H / vh)
  const ox = (W - vw * s) / 2, oy = (H - vh * s) / 2

  // specchio: il video si disegna capovolto in orizzontale e un po' spento
  ctx.fillStyle = '#000'
  ctx.fillRect(0, 0, W, H)
  ctx.save()
  ctx.translate(W, 0)
  ctx.scale(-1, 1)
  ctx.filter = 'grayscale(1) contrast(1.15) brightness(0.75)'
  ctx.drawImage(video, ox, oy, vw * s, vh * s)
  ctx.restore()
  // da coordinate del video (0..1) a coordinate dello schermo, tenendo conto dello specchio
  const sx = (x) => W - (x * vw * s + ox)
  const sy = (y) => y * vh * s + oy

  if (video.currentTime !== ultimoTempo) {
    ultimoTempo = video.currentTime
    const r = landmarker.detectForVideo(video, performance.now())
    const p = r.faceLandmarks?.[0]
    if (p) {
      facciaPersa = 0
      lettureCtx.drawImage(video, 0, 0, vw, vh)
      const m = faceMeasures(p, vw / vh)
      for (const k in m) misure[k] = liscia(misure[k], m[k])
      const col = faceColors(lettureCtx, vw, vh, p)
      for (const k in col) colori[k] = col[k].map((v, i) => Math.round(liscia(colori[k][i] || v, v, 0.2)))
      ultimaFaccia = { p, box: faceBox(p) }
      stato.value = 'scansione'
    } else if (++facciaPersa > 20) {
      ultimaFaccia = null
      stato.value = 'attesa'
    }
  }

  if (ultimaFaccia) disegnaFaccia(ctx, ultimaFaccia, sx, sy)
}

let ultimaFaccia = null

function disegnaFaccia(ctx, { p, box }, sx, sy) {
  const x0 = sx(box.x1), x1 = sx(box.x0) // specchio: i lati si scambiano
  const y0 = sy(box.y0), y1 = sy(box.y1)
  const l = Math.min(x1 - x0, y1 - y0) * 0.18
  ctx.strokeStyle = 'rgba(215, 221, 228, 0.9)'
  ctx.lineWidth = 1.5
  // angoli del riquadro
  for (const [cx, cy, dx, dy] of [[x0, y0, 1, 1], [x1, y0, -1, 1], [x0, y1, 1, -1], [x1, y1, -1, -1]]) {
    ctx.beginPath()
    ctx.moveTo(cx + dx * l, cy)
    ctx.lineTo(cx, cy)
    ctx.lineTo(cx, cy + dy * l)
    ctx.stroke()
  }
  // punti sui tratti letti: occhi, naso, bocca, mascella
  ctx.fillStyle = 'rgba(215, 221, 228, 0.95)'
  for (const i of [33, 133, 362, 263, 159, 145, 386, 374, 129, 358, 6, 1, 61, 291, 13, 14, 172, 397, 234, 454, 10, 152]) {
    ctx.fillRect(sx(p[i].x) - 2, sy(p[i].y) - 2, 4, 4)
  }
}

onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  stream?.getTracks().forEach((t) => t.stop())
  landmarker?.close()
})

const num = (v) => (v === undefined ? '—' : v.toFixed(3))
const rgb = (c) => `rgb(${c[0]}, ${c[1]}, ${c[2]})`
</script>

<template>
  <canvas ref="canvas" class="schermo"></canvas>

  <section v-if="stato === 'start'" class="centro">
    <h1>Giardino delle presenze</h1>
    <p>Metti la testa e metà busto davanti alla videocamera.<br />Le immagini non lasciano questo computer e non vengono salvate: vengono letti solo dei numeri.</p>
    <button @click="avvia">Avvia la videocamera</button>
  </section>

  <section v-else-if="stato === 'caricamento'" class="centro"><p>Preparo la scansione…</p></section>

  <section v-else-if="stato === 'errore'" class="centro">
    <p>{{ errore }}</p>
    <button @click="avvia">Riprova</button>
  </section>

  <section v-else-if="stato === 'attesa'" class="centro"><p class="attesa">in attesa di una presenza…</p></section>

  <aside v-if="stato === 'scansione'" class="pannello">
    <h2>scansione · tratti estetici</h2>
    <dl>
      <template v-for="(nome, chiave) in etichette" :key="chiave">
        <dt>{{ nome }}</dt>
        <dd>{{ num(misure[chiave]) }}</dd>
      </template>
    </dl>
    <h2>colore</h2>
    <ul class="colori">
      <li v-for="(c, nome) in colori" :key="nome">
        <span class="campione" :style="{ background: rgb(c) }"></span>{{ nome }}
        <small>{{ c.join(' ') }}</small>
      </li>
    </ul>
  </aside>
</template>

<style scoped>
.schermo { position: fixed; inset: 0; width: 100%; height: 100%; display: block; }
.centro { position: fixed; inset: 0; display: grid; place-content: center; justify-items: center; text-align: center; gap: 1.2rem; padding: 2rem; }
h1 { font-weight: 400; letter-spacing: 0.18em; text-transform: uppercase; font-size: 1.1rem; margin: 0; }
p { max-width: 36rem; line-height: 1.6; margin: 0; color: #aab2bb; }
.attesa { letter-spacing: 0.2em; text-transform: uppercase; font-size: 0.8rem; animation: respiro 2.4s ease-in-out infinite; }
@keyframes respiro { 50% { opacity: 0.3; } }
button { font: inherit; letter-spacing: 0.15em; text-transform: uppercase; font-size: 0.8rem; color: #d7dde4; background: transparent; border: 1px solid #d7dde4; padding: 0.8rem 1.4rem; cursor: pointer; }
button:hover { background: #d7dde4; color: #000; }
.pannello { position: fixed; left: 1.5rem; top: 1.5rem; width: 16rem; font-size: 0.72rem; line-height: 1.5; background: rgba(0, 0, 0, 0.55); border: 1px solid rgba(215, 221, 228, 0.35); padding: 0.9rem 1rem; }
h2 { font-weight: 400; font-size: 0.68rem; letter-spacing: 0.16em; text-transform: uppercase; color: #8d97a2; margin: 0 0 0.5rem; }
h2:not(:first-child) { margin-top: 0.9rem; }
dl { display: grid; grid-template-columns: 1fr auto; margin: 0; }
dt { color: #aab2bb; }
dd { margin: 0; text-align: right; font-variant-numeric: tabular-nums; }
.colori { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.35rem; }
.colori li { display: flex; align-items: center; gap: 0.6rem; }
.colori small { margin-left: auto; color: #8d97a2; }
.campione { width: 0.9rem; height: 0.9rem; border: 1px solid rgba(215, 221, 228, 0.5); }
</style>
