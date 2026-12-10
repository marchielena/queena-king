<script setup>
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { Pane } from 'tweakpane'
import { creaFaceLandmarker, creaSegmentatore } from './lib/face'
import { creaScomposizione, disegnaVideoGlitch } from './lib/particelle'
import { par, intervalli } from './lib/parametri'
import { dnaDaMisure } from './lib/dna'
import { disegnaFiore, generaFiore } from './lib/fiore'
import { faceColors, faceMeasures } from './lib/measures'
import { azzeraBlob, trovaBlob } from './lib/blobs'
import { disegnaHud, zonaPersona } from './lib/hud'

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
let ultimaFaccia = null
let inizioPresenza = 0
let idPresenza = 0
let blobs = []
let zona = null
let segmentatore = null
let scomposizione = null
let inizioScomposizione = 0
const frammenti = ref(0)
const fase = ref('') // scritta in basso durante la scena
let fiore = null
const letture = document.createElement('canvas') // copia non specchiata, solo per leggere i colori
const lettureCtx = letture.getContext('2d', { willReadFrequently: true })

const liscia = (vecchio, nuovo, k = 0.15) => (vecchio === undefined ? nuovo : vecchio + (nuovo - vecchio) * k)

async function avvia() {
  try {
    stato.value = 'caricamento'
    landmarker = await creaFaceLandmarker()
    try {
      segmentatore = await creaSegmentatore()
    } catch (e) {
      console.warn('Sagoma non disponibile, la scomposizione userà un ovale:', e)
    }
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

  // scomposizione in corso: il video si disfa a strisce e la sagoma si sbriciola in granelli
  if (scomposizione) {
    const t = (performance.now() - inizioScomposizione) / 1000
    ctx.fillStyle = '#000'
    ctx.fillRect(0, 0, W, H)
    disegnaVideoGlitch(ctx, video, { W, H, s, ox, oy }, t)
    scomposizione.disegna(ctx, t)
    disegnaFiore(ctx, fiore, scomposizione.crescita(t), t, par)
    fase.value = t < 1.2 ? `scomposizione in frammenti · ${frammenti.value.toLocaleString('it-IT')}` : t < 6.3 ? 'generazione del fiore' : 'fiore generato'
    if (t > scomposizione.durata) {
      scomposizione = null
      fiore = null
      ultimaFaccia = null
      blobs = []
      stato.value = 'attesa'
    }
    return
  }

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
      if (!ultimaFaccia) {
        inizioPresenza = performance.now()
        idPresenza = String(Math.floor(Math.random() * 9000) + 1000)
        azzeraBlob()
      }
      lettureCtx.drawImage(video, 0, 0, vw, vh)
      const m = faceMeasures(p, vw / vh)
      for (const k in m) misure[k] = liscia(misure[k], m[k])
      const col = faceColors(lettureCtx, vw, vh, p)
      for (const k in col) colori[k] = col[k].map((v, i) => Math.round(liscia(colori[k][i] || v, v, 0.2)))
      zona = zonaPersona(p, vw / vh)
      blobs = trovaBlob(video, vw, vh, zona.reg)
      ultimaFaccia = { p }
      stato.value = 'scansione'
    } else if (++facciaPersa > 20) {
      ultimaFaccia = null
      blobs = []
      stato.value = 'attesa'
    }
  }

  if (ultimaFaccia && zona) {
    const t = performance.now()
    disegnaHud(ctx, W, H, { sx, sy }, {
      p: ultimaFaccia.p, blobs, reg: zona.reg, busto: zona.busto, misure,
      progresso: Math.min(1, (t - inizioPresenza) / 4000), idPresenza, t,
    })
    // letti tutti i tratti, e passato un attimo: la persona si scompone
    if (t - inizioPresenza > 4800) {
      // il DNA del fiore nasce dalle misure e dai colori: poi la foto non serve più
      const dna = dnaDaMisure({ ...misure }, { pelle: [...colori.pelle], capelli: [...colori.capelli], vestiti: [...colori.vestiti] }, par)
      fiore = generaFiore(dna, W, H, par)
      scomposizione = creaScomposizione({ sorgente: video, segmentatore, reg: zona.reg, map: { W, H, s, ox, oy }, fiore, par })
      inizioScomposizione = performance.now()
      frammenti.value = scomposizione.n
      stato.value = 'scomposizione'
    }
  }
}

// ---- pannello Tweakpane (tasto T) e modalità di prova senza videocamera (?lab) ----
const lab = new URLSearchParams(location.search).has('lab')
const pannelloEl = ref(null)
const media = (k) => (intervalli[k][0] + intervalli[k][1]) / 2
const prova = reactive({
  ...Object.fromEntries(Object.keys(intervalli).map((k) => [k, media(k)])),
  pelle: '#d9a98c', capelli: '#5a4636', vestiti: '#3a55b8',
})
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))
let pane = null
let fioreProva = null
let inizioProva = 0

function rigeneraProva() {
  const c = canvas.value
  const W = window.innerWidth, H = window.innerHeight
  const m = Object.fromEntries(Object.keys(intervalli).map((k) => [k, prova[k]]))
  const dna = dnaDaMisure(m, { pelle: hex(prova.pelle), capelli: hex(prova.capelli), vestiti: hex(prova.vestiti) }, par)
  fioreProva = generaFiore(dna, W, H, par)
  inizioProva = performance.now()
  return c
}

function cicloProva() {
  raf = requestAnimationFrame(cicloProva)
  const c = canvas.value
  if (!c || !fioreProva) return
  const W = (c.width = window.innerWidth)
  const H = (c.height = window.innerHeight)
  const ctx = c.getContext('2d')
  ctx.fillStyle = '#000'
  ctx.fillRect(0, 0, W, H)
  const t = (performance.now() - inizioProva) / 1000
  disegnaFiore(ctx, fioreProva, Math.min(1, t / 6), t, par)
}

onMounted(() => {
  pane = new Pane({ title: 'Parametri', container: pannelloEl.value })
  const f = pane.addFolder({ title: 'Fiore' })
  f.addBinding(par, 'scala', { min: 0.5, max: 1.4, label: 'grandezza' })
  f.addBinding(par, 'spessore', { min: 0.5, max: 3, label: 'linee' })
  f.addBinding(par, 'sway', { min: 0, max: 3, label: 'vento' })
  f.addBinding(par, 'vivacita', { min: 0, max: 1.5, label: 'vivacità colori' })
  f.addBinding(par, 'durataFiore', { min: 5, max: 60, step: 1, label: 'secondi visibile' })
  if (lab) {
    const d = pane.addFolder({ title: 'Volto di prova' })
    for (const [k, [a, b]] of Object.entries(intervalli)) d.addBinding(prova, k, { min: a, max: b, step: 0.001 })
    for (const k of ['pelle', 'capelli', 'vestiti']) d.addBinding(prova, k, { view: 'color' })
    pane.addButton({ title: 'Fai ricrescere il fiore' }).on('click', rigeneraProva)
    pane.on('change', rigeneraProva)
    stato.value = 'lab'
    rigeneraProva()
    cicloProva()
  } else {
    pane.hidden = true // si mostra con il tasto T
  }
  window.addEventListener('keydown', tastiera)
})

function tastiera(e) {
  if (e.key === 't' || e.key === 'T') pane.hidden = !pane.hidden
}

onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  window.removeEventListener('keydown', tastiera)
  pane?.dispose()
  stream?.getTracks().forEach((t) => t.stop())
  landmarker?.close()
})

const num = (v) => (v === undefined ? '—' : v.toFixed(3))
const rgb = (c) => `rgb(${c[0]}, ${c[1]}, ${c[2]})`
</script>

<template>
  <canvas ref="canvas" class="schermo"></canvas>
  <div ref="pannelloEl" class="pannello-tp"></div>

  <section v-if="stato === 'start'" class="centro">
    <h1>Giardino delle presenze</h1>
    <p>Metti la testa e metà busto davanti alla videocamera.<br />La tua immagine non viene conservata. Ne vengono ricavati dei numeri, le misure e i colori del tuo volto, che restano nell’archivio come nutriente.</p>
    <button @click="avvia">Avvia la videocamera</button>
  </section>

  <section v-else-if="stato === 'caricamento'" class="centro"><p>Preparo la scansione…</p></section>

  <section v-else-if="stato === 'errore'" class="centro">
    <p>{{ errore }}</p>
    <button @click="avvia">Riprova</button>
  </section>

  <section v-else-if="stato === 'attesa'" class="centro"><p class="attesa">in attesa di una presenza…</p></section>

  <p v-if="stato === 'scomposizione'" class="scritta">{{ fase }}</p>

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
.pannello-tp { position: fixed; top: 1rem; right: 1rem; width: 18rem; z-index: 10; max-height: 94vh; overflow: auto; }
.scritta { position: fixed; left: 1.5rem; bottom: 1.4rem; font-size: 0.72rem; letter-spacing: 0.14em; text-transform: uppercase; color: #8fd9d0; }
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
