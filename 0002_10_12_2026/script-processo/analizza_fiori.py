# =====================================================================
# MISURA I FIORI DEL DATABASE  (si lancia una volta sola, o quando il database cambia)
# Le foto del database sono ritagli con sfondo trasparente: so gia' dov'e' la pianta. Per ogni foto
# misuro 4 numeri, SOLO geometria (il colore serve solo a separare petali e parti verdi):
#   petali      quante punte ha il contorno del fiore (conta i "picchi" del raggio)
#   foglie      quante macchie verdi separate ci sono FUORI dal fiore
#   grandezza   quanto e' grande un petalo rispetto alla foto  (radice di area / petali)
#   prospettiva quanto il fiore e' visto "di fronte": 1 = cerchio, 0 = molto schiacciato
# Scrive 0002_10_12_2026/fiori-caratteristiche.json, che TouchDesigner legge.
# Si lancia con il Python di TouchDesigner (ha gia' numpy e opencv):
#   "C:\Program Files\Derivative\TouchDesigner\bin\python.exe" analizza_fiori.py
# COSA CAMBIARE: SOGLIA_PICCO (piu' alta = meno petali contati), AREA_FOGLIA (piu' bassa = piu' foglie).
# =====================================================================
import json, os
import cv2
import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.normpath(os.path.join(QUI, '..', '..', 'database-fiori'))
USCITA = os.path.normpath(os.path.join(QUI, '..', 'fiori-caratteristiche.json'))
LATO = 320            # le foto vengono ridotte a questa larghezza massima
SOGLIA_PICCO = 0.04   # un picco conta se supera il raggio medio di almeno il 4%
AREA_FOGLIA = 0.004   # una macchia verde conta se occupa almeno lo 0,4% della foto


def maschera_fiore(bgr):
    # Il fiore e' cio' che si discosta dal colore dei bordi della foto (lo sfondo).
    lab = cv2.cvtColor(cv2.GaussianBlur(bgr, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    h, w = lab.shape[:2]
    m = int(min(h, w) * 0.12)
    bordo = np.concatenate([lab[:m].reshape(-1, 3), lab[-m:].reshape(-1, 3),
                            lab[:, :m].reshape(-1, 3), lab[:, -m:].reshape(-1, 3)])
    medio = np.median(bordo, axis=0)
    dist = np.linalg.norm(lab - medio, axis=2)
    dist8 = np.clip(dist / max(dist.max(), 1) * 255, 0, 255).astype(np.uint8)
    _, mask = cv2.threshold(dist8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    n, lab_cc, stat, cent = cv2.connectedComponentsWithStats(mask)
    if n <= 1:
        return None
    # tengo la macchia piu' grande che e' vicina al centro
    centro = np.array([w / 2, h / 2])
    punteggio = [stat[i, cv2.CC_STAT_AREA] / (1 + np.linalg.norm(cent[i] - centro) / w) for i in range(1, n)]
    scelto = 1 + int(np.argmax(punteggio))
    return (lab_cc == scelto).astype(np.uint8) * 255


def conta_petali(mask):
    cont, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cont, key=cv2.contourArea).reshape(-1, 2).astype(np.float32)
    M = cv2.moments(mask, True)
    cx, cy = M['m10'] / M['m00'], M['m01'] / M['m00']
    ang = np.arctan2(c[:, 1] - cy, c[:, 0] - cx)
    r = np.hypot(c[:, 0] - cx, c[:, 1] - cy)
    bins = 180
    prof = np.zeros(bins)
    idx = ((ang + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    for b in range(bins):
        sel = r[idx == b]
        prof[b] = sel.max() if len(sel) else np.nan
    if np.isnan(prof).any():
        ok = ~np.isnan(prof)
        prof = np.interp(np.arange(bins), np.arange(bins)[ok], prof[ok], period=bins)
    k = np.ones(5) / 5
    prof = np.convolve(np.r_[prof[-2:], prof, prof[:2]], k, 'valid')
    media = prof.mean()
    picchi = 0
    for i in range(bins):
        a, b, c2 = prof[i - 1], prof[i], prof[(i + 1) % bins]
        if b > a and b >= c2 and b > media * (1 + SOGLIA_PICCO):
            picchi += 1
    # picchi attaccati (a meno di 3 gradi) contano una volta sola
    return max(3, min(16, picchi))


def conta_foglie(verde, forma):
    # ogni macchia verde separata e abbastanza grande e' una foglia (il gambo e' sottile e viene scartato)
    verde = cv2.morphologyEx(verde, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, _, stat, _ = cv2.connectedComponentsWithStats(verde)
    tot = forma[0] * forma[1]
    return int(min(8, sum(1 for i in range(1, n) if stat[i, cv2.CC_STAT_AREA] / tot > AREA_FOGLIA)))


def parti(bgra):
    # Dalla pianta ritagliata ricavo: petali (non verde) e verde (foglie, gambo, boccioli).
    alfa = bgra[..., 3] > 128
    hsv = cv2.cvtColor(bgra[..., :3], cv2.COLOR_BGR2HSV)
    verde = (cv2.inRange(hsv, (28, 50, 30), (95, 255, 255)) > 0) & alfa
    petali = alfa & ~verde
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    petali = cv2.morphologyEx(petali.astype(np.uint8) * 255, cv2.MORPH_OPEN, k)
    verde = cv2.morphologyEx(verde.astype(np.uint8) * 255, cv2.MORPH_OPEN, k)
    return petali, verde


def misura(percorso):
    bgra = cv2.imdecode(np.fromfile(percorso, np.uint8), cv2.IMREAD_UNCHANGED)
    if bgra is None or bgra.ndim < 3 or bgra.shape[2] < 4:
        return None
    s = LATO / max(bgra.shape[:2])
    bgra = cv2.resize(bgra, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    bgr = bgra[..., :3]
    mask, verde = parti(bgra)
    n, cc, stat, _ = cv2.connectedComponentsWithStats(mask)
    if n <= 1 or stat[1:, cv2.CC_STAT_AREA].max() < 300:
        # fiore quasi tutto verdastio: uso tutta la sagoma e niente foglie
        mask, verde = (bgra[..., 3] > 128).astype(np.uint8) * 255, np.zeros_like(mask)
        n, cc, stat, _ = cv2.connectedComponentsWithStats(mask)
        if n <= 1 or stat[1:, cv2.CC_STAT_AREA].max() < 300:
            return None
    mask = (cc == 1 + int(np.argmax(stat[1:, cv2.CC_STAT_AREA]))).astype(np.uint8) * 255   # il fiore piu' grande
    area =float(mask.sum() / 255) / (bgr.shape[0] * bgr.shape[1])
    petali = conta_petali(mask)
    cont, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cont, key=cv2.contourArea)
    (_, (e1, e2), _) = cv2.fitEllipse(c) if len(c) >= 5 else (0, (1, 1), 0)
    return {'petali': petali,
            'foglie': conta_foglie(verde, mask.shape),
            'grandezza': round(float(np.sqrt(area / petali)), 4),
            'prospettiva': round(float(min(e1, e2) / max(e1, e2, 1e-6)), 3),
            'riempimento': round(area, 3)}


def main():
    with open(os.path.join(DB, 'fiori.json'), encoding='utf-8') as f:
        elenco = json.load(f)
    out = {}
    for x in elenco:
        r = misura(os.path.join(DB, x['file']))
        if r is None:
            print('non misurato:', x['specie'])
            continue
        out[x['specie']] = r
    with open(USCITA, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for chiave in ('petali', 'foglie', 'grandezza', 'prospettiva'):
        v = np.array([r[chiave] for r in out.values()])
        print(chiave, 'min %.3f  25%% %.3f  mediana %.3f  75%% %.3f  max %.3f' % (v.min(), *np.percentile(v, [25, 50, 75]), v.max()))
    print('fiori misurati:', len(out), 'su', len(elenco))


main()


