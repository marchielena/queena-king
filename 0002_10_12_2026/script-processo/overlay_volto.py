# =====================================================================
# OVERLAY DELLA SCANSIONE  (Script TOP "overlay_volto")
# Disegna sopra la camera l'analisi del volto:
#   - un riquadro verde attorno al volto
#   - quadratini verdi sui punti di misura (occhi, naso, bocca, mascella...)
#   - linee verdi sulle distanze misurate
#   - scritte BIANCHE a sinistra e a destra, ognuna collegata con una linea al punto che misura
# Le scritte compaiono una dopo l'altra durante la scansione (cosi' la scansione "lavora").
# Le misure sono divise per la larghezza del viso, cosi' non dipendono da quanto sei vicino alla camera.
# COSA CAMBIARE: VERDE/BIANCO = colori (R, G, B 0-255); PUNTI = dove metto i quadratini;
#                MISURE = quali distanze mostro (nome, punto A, punto B, lato, punto a cui attaccare la linea).
# Gli indici sono i punti del volto di MediaPipe (0-477); 468 e 473 sono il centro delle iridi.
# =====================================================================
import numpy as np
import cv2

W, H = 1280, 720
VERDE = (50, 255, 90, 255)
BIANCO = (255, 255, 255, 255)
PIXEL = 2                      # le scritte sono disegnate a meta' risoluzione e ingrandite: aspetto "pixel"
PUNTI = [10, 152, 168, 1, 2, 129, 358, 33, 133, 159, 145, 263, 362, 386, 374, 468, 473, 61, 291, 13, 14, 172, 397]
# (nome, punto A, punto B, lato 'S' o 'D', punto a cui si attacca la linea)
MISURE = [
    ('ALT OCCHIO', 159, 145, 'S', 159),
    ('DIST OCCHI', 468, 473, 'S', 468),
    ('NASO LUNG', 168, 2, 'S', 168),
    ('VOLTO LUNG', 10, 152, 'S', 152),
    ('MASCELLA', 172, 397, 'S', 172),
    ('LARG OCCHIO', 263, 362, 'D', 263),
    ('NASO LARG', 129, 358, 'D', 358),
    ('BOCCA LARG', 61, 291, 'D', 291),
    ('BOCCA ALT', 13, 14, 'D', 14),
]


def _punti():
    c = op('/project1/scansione/punti_volto')
    if c.numChans < 2 or c.numSamples < 478:
        return None
    return np.stack([np.array(c['x'].vals), np.array(c['y'].vals)], 1)     # 478 x 2 (0-1)


def _stato():
    t = op('/project1/scansione/stato_scansione')
    stato = t['stato', 1].val if t.numRows else 'attesa'
    prog = float(t['progresso', 1].val) if t.numRows > 1 else 0.0
    return stato, prog


def onCook(scriptOp):
    linee = np.zeros((H, W, 4), np.uint8)
    testo = np.zeros((H // PIXEL, W // PIXEL, 4), np.uint8)
    stato, prog = _stato()
    p = _punti()
    if p is not None and stato in ('scansione', 'trasformazione'):
        # y di MediaPipe: 0 = alto. Il punto viene smussato nel tempo per non tremare.
        pix = np.stack([p[:, 0] * W, (1 - p[:, 1]) * H], 1) if scriptOp.fetch('inverti', False) else np.stack([p[:, 0] * W, p[:, 1] * H], 1)
        prec = scriptOp.fetch('prec', None)
        pix = pix if prec is None or prec.shape != pix.shape else prec * 0.6 + pix * 0.4
        scriptOp.store('prec', pix)
        fw = max(1.0, float(np.linalg.norm(pix[234] - pix[454])))
        P = lambda i: tuple(int(round(v)) for v in pix[i])
        # riquadro attorno al volto
        x0, y0 = pix[:, :2].min(0) - [fw * 0.05, fw * 0.12]
        x1, y1 = pix[:, :2].max(0) + [fw * 0.05, fw * 0.05]
        cv2.rectangle(linee, (int(x0), int(y0)), (int(x1), int(y1)), VERDE, 1, cv2.LINE_AA)
        # linee delle distanze e quadratini sui punti
        for _, a, b, _, _ in MISURE:
            cv2.line(linee, P(a), P(b), VERDE, 1, cv2.LINE_AA)
        for i in PUNTI:
            x, y = P(i)
            cv2.rectangle(linee, (x - 5, y - 5), (x + 5, y + 5), VERDE, 1, cv2.LINE_AA)
        # scritte: compaiono una dopo l'altra
        visibili = int(len(MISURE) * min(1.0, prog / 0.8)) if stato == 'scansione' else len(MISURE)
        colonne = {'S': x0 - 30, 'D': x1 + 30}
        for lato in ('S', 'D'):
            voci = [m for m in MISURE[:visibili] if m[3] == lato]
            voci.sort(key=lambda m: pix[m[4], 1])
            ultimo_y = -1e9
            for nome, a, b, _, att in voci:
                valore = float(np.linalg.norm(pix[a] - pix[b])) / fw
                testo_riga = '%s %.3f' % (nome, valore)
                y = max(pix[att, 1], ultimo_y + 30)
                ultimo_y = y
                (tw, th), _ = cv2.getTextSize(testo_riga, cv2.FONT_HERSHEY_PLAIN, 1.0, 1)
                xc = colonne[lato]
                xt = xc - tw * PIXEL if lato == 'S' else xc
                cv2.putText(testo, testo_riga, (int(xt / PIXEL), int((y + 5) / PIXEL)), cv2.FONT_HERSHEY_PLAIN, 1.0, BIANCO, 1, cv2.LINE_8)
                cv2.line(linee, (int(xc), int(y)), P(att), VERDE, 1, cv2.LINE_AA)
        # le scritte sono "pixel": ingrandite senza smussare, poi sovrapposte alle linee
        grande = cv2.resize(testo, (W, H), interpolation=cv2.INTER_NEAREST)
        m = grande[..., 3] > 0
        linee[m] = grande[m]
    # TouchDesigner vuole l'origine in basso a sinistra
    scriptOp.copyNumpyArray((linee[::-1].astype(np.float32)) / 255.0)
    return

