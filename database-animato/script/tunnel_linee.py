# =====================================================================
# TUNNEL DI LINEE  (Script TOP "tunnel") - replica del pin Pinterest 360991726391989913
# Volo dentro uno spazio nero: tante linee sottili bianche che escono dal centro,
# frammenti "da circuito" (trattini orizzontali e verticali), linee fatte di puntini
# e due file di sfere che crescono mentre si allontanano dal centro.
# Solo bianco e nero, 720x720 (quadrato come l'originale).
# COSA CAMBIARE (manopole nella pagina 'Database' del contenitore):
#   Velocita = quanto veloce si vola; Luce = alone; Densita = quante linee (0.2 - 1).
# In cima al file: SFERE (quante file di sfere) e colori (tutto bianco per ora).
# =====================================================================
import cv2
import numpy as np

W = H = 720
F = 520.0                  # prospettiva
ZMAX = 14.0                # profondita' dello spazio
S = {}


def _par(nome, default):
    try:
        return float(parent().par[nome].eval())
    except Exception:
        return default


def _init():
    r = np.random.default_rng(21)
    # strisce radiali (le linee che escono dal centro)
    n = 750
    ang = r.random(n) * 6.2832
    rad = 0.04 + 3.2 * r.random(n) ** 1.8
    S['str'] = dict(x=rad * np.cos(ang), y=rad * np.sin(ang), z=r.random(n) * ZMAX,
                    l=0.15 + 1.4 * r.random(n) ** 2.5, b=0.25 + 0.6 * r.random(n))
    # trattini da circuito: orizzontali o verticali, fermi nello spazio
    m = 1500
    S['seg'] = dict(x=(r.random(m) - 0.5) * 7, y=(r.random(m) - 0.5) * 7, z=r.random(m) * ZMAX,
                    l=0.05 + 0.45 * r.random(m) ** 2, o=r.random(m) < 0.5, b=0.3 + 0.7 * r.random(m),
                    f=r.random(m) * 6.28)
    # linee di puntini (griglia tratteggiata) a profondita' diverse
    k = 140
    S['dot'] = dict(c=(r.random(k) - 0.5) * 7, z=r.random(k) * ZMAX, o=r.random(k) < 0.5, b=0.25 + 0.5 * r.random(k))
    S['grano'] = r.random((H, W)).astype(np.float32)


def _p(x, y, z, sh):
    return F * x / z + W / 2 + sh[0], F * y / z + H / 2 + sh[1]


def onCook(scriptOp):
    if not S:
        _init()
    t = absTime.seconds
    v = _par('Velocita', 1.0)
    dens = max(0.1, min(1.0, _par('Densita', 1.0)))
    img = np.zeros((H, W), np.uint8)
    sh = (2.0 * np.sin(t * 0.9), 2.0 * np.cos(t * 0.7))                  # piccolo tremolio di camera

    # 1) strisce radiali
    s = S['str']
    n = int(len(s['x']) * dens)
    z = (s['z'][:n] - t * 2.2 * v) % ZMAX + 0.12
    z2 = z + s['l'][:n]
    x1, y1 = _p(s['x'][:n], s['y'][:n], z, sh)
    x2, y2 = _p(s['x'][:n], s['y'][:n], z2, sh)
    lum = (255 * s['b'][:n] * np.clip(1.25 - z / ZMAX, 0, 1)).astype(int)
    for a, b, c, d, l in zip(x1, y1, x2, y2, lum):
        if abs(a) < 4000 and abs(b) < 4000 and l > 14:
            cv2.line(img, (int(a), int(b)), (int(c), int(d)), int(l), 1, cv2.LINE_AA)

    # 2) trattini orizzontali/verticali (frammenti di circuito), che lampeggiano
    g = S['seg']
    n = int(len(g['x']) * dens)
    z = (g['z'][:n] - t * 2.2 * v) % ZMAX + 0.3
    xa, ya = _p(g['x'][:n], g['y'][:n], z, sh)
    ln = g['l'][:n] * F / z
    hor = g['o'][:n]
    xb = np.where(hor, xa + ln, xa)
    yb = np.where(hor, ya, ya + ln)
    fl = 0.55 + 0.45 * np.sin(t * 7 + g['f'][:n])
    lum = (255 * g['b'][:n] * fl * np.clip(1.2 - z / ZMAX, 0, 1)).astype(int)
    for a, b, c, d, l in zip(xa, ya, xb, yb, lum):
        if 0 < a < W and 0 < b < H and l > 12:
            cv2.line(img, (int(a), int(b)), (int(c), int(d)), int(l), 1)

    # 3) linee di puntini (tratteggio fine)
    d = S['dot']
    for i in range(int(len(d['c']) * dens)):
        zz = (d['z'][i] - t * 2.2 * v) % ZMAX + 0.4
        u = np.arange(-4.0, 4.0, 0.11)
        if d['o'][i]:
            xs, ys = _p(u, np.full_like(u, d['c'][i]), zz, sh)
        else:
            xs, ys = _p(np.full_like(u, d['c'][i]), u, zz, sh)
        ok = (xs > 0) & (xs < W - 1) & (ys > 0) & (ys < H - 1)
        l = int(255 * d['b'][i] * max(0, 1.15 - zz / ZMAX) * 1.0)
        img[ys[ok].astype(int), xs[ok].astype(int)] = np.maximum(img[ys[ok].astype(int), xs[ok].astype(int)], l)

    # 4) due file di sfere che crescono uscendo dal centro
    cx, cy = W * 0.5 + sh[0], H * 0.46 + sh[1]
    for ang, vel in ((-0.2, 0.22), (3.06, 0.2)):
        dx, dy = np.cos(ang), np.sin(ang)
        for k in range(16):
            u = (k / 16.0 + t * vel * v) % 1.0
            r = 30 + u * 480
            raggio = 1 + 7.5 * u ** 1.3
            lum = int(255 * min(1.0, (1 - u) * 3))
            cv2.circle(img, (int(cx + dx * r), int(cy + dy * r)), max(1, int(raggio)), lum, -1, cv2.LINE_AA)
        # filo sottile lungo la fila
        cv2.line(img, (int(cx + dx * 30), int(cy + dy * 30)), (int(cx + dx * 510), int(cy + dy * 510)), 70, 1, cv2.LINE_AA)

    # 5) alone leggero, grana, simbolo in basso a sinistra
    pic = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    alone = cv2.resize(cv2.GaussianBlur(pic, (0, 0), 2.0), (W, H))
    out = cv2.add(img, cv2.convertScaleAbs(alone, alpha=_par('Luce', 0.8) * 1.2))
    out = cv2.add(out, (np.roll(S['grano'], int(t * 30) % H, 0) * 5).astype(np.uint8))
    cv2.line(out, (20, H - 14), (28, H - 30), 150, 1, cv2.LINE_AA)
    cv2.line(out, (28, H - 30), (36, H - 14), 150, 1, cv2.LINE_AA)
    cv2.line(out, (20, H - 14), (36, H - 14), 150, 1, cv2.LINE_AA)
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = out[::-1] * (1.0 / 255.0)
    scriptOp.copyNumpyArray(rgba)
    return
