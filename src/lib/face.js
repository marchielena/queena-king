import { FaceLandmarker, FilesetResolver, ImageSegmenter } from '@mediapipe/tasks-vision'

// Carica il riconoscimento del volto: gira nel browser, nessuna immagine esce dal computer.
export async function creaFaceLandmarker() {
  const base = import.meta.env.BASE_URL
  const fileset = await FilesetResolver.forVisionTasks(`${base}mediapipe/wasm`)
  return FaceLandmarker.createFromOptions(fileset, {
    baseOptions: { modelAssetPath: `${base}models/face_landmarker.task`, delegate: 'GPU' },
    runningMode: 'VIDEO',
    numFaces: 1,
  })
}

// Separa la sagoma della persona dallo sfondo (serve per far sbriciolare solo la persona).
export async function creaSegmentatore() {
  const base = import.meta.env.BASE_URL
  const fileset = await FilesetResolver.forVisionTasks(`${base}mediapipe/wasm`)
  const seg = await ImageSegmenter.createFromOptions(fileset, {
    baseOptions: { modelAssetPath: `${base}models/selfie_segmenter.tflite`, delegate: 'GPU' },
    runningMode: 'IMAGE',
    outputCategoryMask: true,
    outputConfidenceMasks: false,
  })
  // la prima lettura è lenta (qualche secondo): la faccio subito su un'immagine vuota
  const vuota = document.createElement('canvas')
  vuota.width = vuota.height = 64
  const r = seg.segment(vuota)
  r.categoryMask?.close?.()
  return seg
}
