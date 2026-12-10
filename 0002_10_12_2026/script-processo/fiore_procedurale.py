# =====================================================================
# FIORE PROCEDURALE  (disegnato dai numeri del volto)
# Disegna un fiore con 4 numeri (non e' una foto):
#   petali      = quanti petali
#   foglie      = quante foglie sul gambo
#   grandezza   = grandezza dei petali (0.05 piccoli e stretti ... 0.4 grandi e tondi)
#   prospettiva = 1 fiore visto di fronte ... 0.2 fiore visto di lato (schiacciato e inclinato)
# I colori NON vengono dal volto: li prende dal fiore del database scelto per quell'identita'
# (colore dei petali, della punta, del centro, delle foglie).
# La forma dei petali dipende dal gruppo del fiore scelto (vedi FORME).
# COSA CAMBIARE: FORME = forma dei petali per gruppo (larghezza, punta: 0 tonda ... 1 a punta),
#                LUNGHEZZA = quanto e' grande il fiore, LATO = risoluzione dell'immagine.
# Uso:  genera('percorso foto', 'gruppo', {'petali': 7, 'foglie': 2, 'grandezza': 0.16, 'prospettiva': 0.8}, 'uscita.png')
# =====================================================================
import math
import cv2
import numpy as np

W, H, SS = 900, 600, 2                         # dimensione immagine (come le foto del database) e supercampionamento
CENTRO = np.array([450.0, 235.0])                           # dove sta il centro del fiore
LUNGHEZZA = (140, 215)                         # lunghezza minima e massima del petalo (pixel)
# gruppo del database: (moltiplicatore larghezza, punta, moltiplicatore numero di raggi, disco centrale)
FORME = {
    'Composite': (0.45, 0.2, 1.6, 0.26),                    # tanti raggi stretti attorno a un disco
    'Bulbose e gigli': (0.8, 0.9, 1.0, 0.07),               # petali a punta
    'Campanule e gentiane': (1.1, 0.1, 1.0, 0.10),          # petali larghi e tondi
    'orchidee': (1.2, 0.5, 1.0, 0.08),
}
STANDARD = (1.0, 0.35, 1.0, 0.12)


def _palette(percorso):
    # Colori del fiore scelto: petali (base e punta), centro, foglie. Ordine BGR.
    a = cv2.imdecode(np.fromfile(percorso, np.uint8), cv2.IMREAD_UNCHANGED)
    if a is None or a.ndim < 3 or a.shape[2] < 4:
        return [np.array(c, float) for c in ((120, 60, 200), (190, 150, 240), (60, 20, 120), (40, 200, 240), (60, 140, 70))]
    bgr, op_ = a[..., :3], a[..., 3] > 128
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    verde = (cv2.inRange(hsv, (28, 50, 30), (95, 255, 255)) > 0) & op_
    pet = op_ & ~verde
    if pet.sum() < 200:
        pet = op_
    cols = bgr[pet].astype(float)
    lum = cols.mean(axis=1)
    base = np.median(cols, axis=0)
    punta = cols[lum >= np.percentile(lum, 80)].mean(axis=0)
    scuro = cols[lum <= np.percentile(lum, 20)].mean(axis=0)
    ys, xs = np.nonzero(pet)
    cy, cx, r = int(ys.mean()), int(xs.mean()), int(0.04 * max(a.shape[:2]))
    centro = np.median(bgr[max(0, cy - r):cy + r, max(0, cx - r):cx + r].reshape(-1, 3), axis=0).astype(float)
    gv = bgr[verde].astype(float)
    foglia = np.median(gv, axis=0) if len(gv) > 50 else np.array([60., 140., 70.])
    return [base, punta, scuro, centro, foglia]


def _petalo(L, w, punta, scala=1.0):
    # contorno di un petalo che parte dall'origine e punta verso destra
    t = np.linspace(0, 1, 28)
    prof = w * np.sin(math.pi * t ** 0.75) ** (0.65 + 0.9 * punta)
    sup = np.stack([L * t, prof], 1)
    giu = np.stack([L * t[::-1], -prof[::-1]], 1)
    return np.vstack([sup, giu]) * scala


def _prospettiva(pts, k, ang):
    # schiaccia i punti lungo un asse ruotato di 'ang' (effetto fiore visto di lato) attorno al centro
    c, s = math.cos(ang), math.sin(ang)
    R = np.array([[c, -s], [s, c]])
    Rinv = R.T
    S = np.array([[1, 0], [0, k]])
    return ((pts - CENTRO) @ R @ S @ Rinv.T) + CENTRO


def _disegna(img, pts, colore):
    cv2.fillPoly(img, [np.round(pts * SS).astype(np.int32)], tuple(float(v) for v in colore) + (255,), cv2.LINE_AA)


def genera(percorso_foto, gruppo, forma, uscita):
    # colori mai troppo scuri (almeno 60 su 255), cosi' si distinguono dal fondo nero
    base, punta, scuro, centro, foglia = [np.maximum(c, 60.0) for c in _palette(percorso_foto)]
    larg_m, tip, raggi_m, disco = FORME.get(gruppo, STANDARD)
    N = int(max(3, min(16, forma['petali'])) * raggi_m)
    F = int(max(0, min(8, forma['foglie'])))
    g = float(forma['grandezza'])
    k = max(0.3, min(1.0, float(forma['prospettiva'])))            # 1 = di fronte
    ang = (1.0 - k) * 0.9                                          # piu' e' di lato, piu' e' inclinato
    L = max(LUNGHEZZA[0], min(LUNGHEZZA[1], 150 + 420 * g))
    w = L * max(0.10, min(0.45, (2.6 / N) * (0.75 + 1.8 * g))) * larg_m
    img = np.zeros((H * SS, W * SS, 4), np.uint8)
    cx, cy = CENTRO
    # gambo e foglie (dietro al fiore)
    fondo = H - 8
    cv2.polylines(img, [np.round(np.array([[cx, cy], [cx + 6, (cy + fondo) / 2], [cx, fondo]]) * SS).astype(np.int32)],
                  False, tuple(float(v * 0.8) for v in foglia) + (255,), 9 * SS, cv2.LINE_AA)
    for i in range(F):
        y = cy + L * 0.75 + (fondo - cy - L * 0.75) * (i + 0.5) / max(1, F)
        lato = 1 if i % 2 == 0 else -1
        a = -0.65 * lato + (0 if lato > 0 else math.pi)             # in alto verso l'esterno
        lung = 90 + 18 * (F - i % 3)
        foglia_pts = _petalo(lung, lung * 0.22, 0.8)
        c, s = math.cos(a), math.sin(a)
        pts = foglia_pts @ np.array([[c, s], [-s, c]]) + np.array([cx, y])
        _disegna(img, pts, foglia)
        _disegna(img, (pts - [cx, y]) * 0.55 + [cx, y], foglia * 1.25 if foglia.max() < 200 else foglia * 0.9)
    # petali: i piu' lontani (in alto dopo la prospettiva) per primi
    petali = []
    for anello, (n, sc, off) in enumerate([(N, 1.0, 0.0)] + ([(N, 0.62, 0.5)] if N > 10 else [])):
        for i in range(n):
            a = 2 * math.pi * (i + off) / n
            c, s = math.cos(a), math.sin(a)
            pts = _petalo(L * sc, w * sc, tip) @ np.array([[c, s], [-s, c]]) + CENTRO
            petali.append((_prospettiva(pts, k, ang), sc))
    petali.sort(key=lambda p: p[0][:, 1].mean())
    for pts, sc in petali:
        _disegna(img, pts, punta)
        _disegna(img, CENTRO + (pts - CENTRO) * 0.78, base)
        _disegna(img, CENTRO + (pts - CENTRO) * 0.45, scuro)
    # centro del fiore: disco con puntini
    r = max(8, L * (disco + 0.05))
    cerchio = np.array([[CENTRO[0] + r * math.cos(t), CENTRO[1] + r * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 40)])
    _disegna(img, _prospettiva(cerchio, k, ang), centro)
    for t in np.linspace(0, 2 * math.pi, 14, endpoint=False):
        p = _prospettiva(np.array([[CENTRO[0] + r * 0.6 * math.cos(t), CENTRO[1] + r * 0.6 * math.sin(t)]]), k, ang)[0]
        cv2.circle(img, tuple(np.round(p * SS).astype(int)), SS * 2, tuple(float(v * 0.6) for v in centro) + (255,), -1, cv2.LINE_AA)
    # riduco la risoluzione senza bordi scuri (media pesata dall'alpha)
    a = img[..., 3:4].astype(np.float32) / 255
    pre = cv2.resize(img[..., :3].astype(np.float32) * a, (W, H), interpolation=cv2.INTER_AREA)
    al = cv2.resize(a[..., 0], (W, H), interpolation=cv2.INTER_AREA)
    bgr = np.where(al[..., None] > 1e-3, pre / np.maximum(al[..., None], 1e-3), 0)
    bgr = bgr * al[..., None]                                     # fuori dal fiore nero: la maschera luminosita' separa fiore e fondo
    out =np.dstack([np.clip(bgr, 0, 255), np.clip(al * 255, 0, 255)]).astype(np.uint8)
    cv2.imencode('.png', out)[1].tofile(uscita)
    return uscita






