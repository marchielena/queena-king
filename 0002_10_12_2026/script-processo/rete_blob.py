# RETE DEL BLOB TRACKING: ogni macchia si collega alle VICINE (non a tutte), cosi' le linee
# restano sul volto e lo percorrono. COSA CAMBIARE: VICINE = a quante macchie vicine si collega.
VICINE = 2

def onCook(scriptOp):
    scriptOp.clear()
    pts = [(p.x, p.y, p.z) for p in op('/project1/scansione/linee/punti_blob').points]
    fatte = set()
    for i, a in enumerate(pts):
        ordine = sorted(range(len(pts)), key=lambda j: (pts[j][0]-a[0])**2 + (pts[j][1]-a[1])**2)
        for j in ordine[1:VICINE+1]:
            chiave = (min(i, j), max(i, j))
            if chiave in fatte:
                continue
            fatte.add(chiave)
            ps = [scriptOp.appendPoint(), scriptOp.appendPoint()]
            ps[0].P = pts[i]; ps[1].P = pts[j]
            scriptOp.appendPoly(2, closed=False, addPoints=False) if False else None
            poly = scriptOp.appendPoly(2, closed=False, addPoints=False)
            poly[0].point = ps[0]; poly[1].point = ps[1]
    return

