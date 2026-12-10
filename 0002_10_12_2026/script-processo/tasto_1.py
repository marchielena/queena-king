# TASTO 1 -> ricomincia da capo: torna all'attesa del volto, nuova scansione e nuovo fiore.
# (La logica e' nel nodo "identita" dentro "scansione".) Funziona con la finestra di TouchDesigner attiva.
def onOffToOn(channel, sampleIndex, val, prev):
    op('/project1/scansione/identita').module.ricomincia()
    return
