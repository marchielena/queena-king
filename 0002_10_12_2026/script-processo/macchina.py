# Ogni fotogramma chiama passo() del nodo identita (la logica e' tutta li', commentata).
def onFrameStart(frame):
    op("/project1/scansione/identita").module.passo()
    return
