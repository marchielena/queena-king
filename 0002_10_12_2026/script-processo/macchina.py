﻿# Ogni fotogramma chiama passo() del nodo identita (la logica e' tutta li', commentata).
# Poi costringo il blob tracking a ricalcolare: da solo si fermava quando nessuno guardava il suo nodo.
# Tengo spenti i disegni di debug di MediaPipe (riquadri viola, maglia del volto): si riaccendono quando il componente si ricarica.
def onFrameStart(frame):
    op("/project1/scansione/identita").module.passo()
    for nome in ("macchie_chiare", "macchie_scure"):
        op("/project1/scansione/" + nome).cook(force=True)
    mp = op("/project1/mediapipe")
    if mp.par.Showoverlays.eval():
        mp.par.Showoverlays = False
    return

