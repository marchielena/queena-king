import { FaceLandmarker, FilesetResolver } from '@mediapipe/tasks-vision'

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
