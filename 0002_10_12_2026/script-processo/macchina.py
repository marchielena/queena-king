# Ogni fotogramma chiama passo() del nodo identita (la logica e' tutta li', commentata).
# Poi costringo il blob tracking a ricalcolare: da solo si fermava quando nessuno guardava il suo nodo.
def onFrameStart(frame):
    op("/project1/scansione/identita").module.passo()
    for nome in ("macchie_chiare", "macchie_scure"):
        op("/project1/scansione/" + nome).cook(force=True)
    return

