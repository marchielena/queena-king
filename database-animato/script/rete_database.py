# =====================================================================
# DATABASE ANIMATO  (Script TOP "rete")
# Ogni PALLINA e' una scheda del database (i fiori di database-fiori/fiori.json).
# - dove sta: i fiori dello stesso gruppo stanno vicini (un grappolo per gruppo, i grappoli sono su una spirale);
#   dentro il grappolo la posizione dipende dalle misure del fiore (petali, grandezza, prospettiva).
# - i FILI collegano ogni scheda alle 3 schede piu' simili (le piu' vicine).
# - ogni tanto una scheda si "sveglia": un impulso di luce corre lungo i fili e le schede toccate
#   mostrano un PANNELLO con i loro dati (nome, gruppo, misure).
# - sotto, un VENTAGLIO di linee che converge in un punto, con piccoli pacchetti di luce che scorrono (flusso dei dati).
# COSA CAMBIARE: le manopole sono nella pagina 'Database' del contenitore (velocita', collegamenti, pannelli, luce...).
# In cima a questo file: colori (BIANCO, FILO, VENTAGLIO, SFONDO_ALTO/BASSO) e FOCALE (quanto e' "vicina" la camera).
# =====================================================================
import json
import math
import os
import random

import cv2
import numpy as np

W, H = 1280, 720
BIANCO = (255, 255, 255)            # colore delle sfere (R, G, B)
FILO = (215, 228, 255)              # colore dei fili
VENTAGLIO = (95, 140, 215)          # colore delle linee del ventaglio
SFONDO_ALTO = (0, 2, 8)             # sfondo: blu notte, in alto
SFONDO_BASSO = (6, 18, 44)          # sfondo: piu' chiaro in basso
FOCALE = 570.0                      # ingrandimento della prospettiva
DISTANZA = 3.4                      # distanza della camera dal centro
S = {}                              # stato che resta fra un fotogramma e l'altro


def _par(nome, default):
    try:
        return float(parent().par[nome].eval())
    except Exception:
        return default


def _carica():
    base = project.folder
    fiori = os.path.normpath(os.path.join(base, '..', 'database-fiori', 'fiori.json'))
    misure = os.path.normpath(os.path.join(base, '..', '0002_10_12_2026', 'fiori-caratteristiche.json'))
    try:
        with open(fiori, encoding='utf-8') as f:
            db = json.load(f)
    except Exception:
        db = [{'specie': 'Scheda %03d' % i, 'gruppo': 'gruppo %d' % (i % 8)} for i in range(160)]
    try:
        with open(misure, encoding='utf-8') as f:
            ms = json.load(f)
    except Exception:
        ms = {}
    rng = np.random.default_rng(7)
    n = len(db)
    chiavi = ('petali', 'foglie', 'grandezza', 'prospettiva')
    val = np.array([[ms.get(d['specie'], {}).get(k, np.nan) for k in chiavi] for d in db], float)
    rango = np.zeros_like(val)
    for j in range(4):
        col = val[:, j]
        ok = ~np.isnan(col)
        r = np.full(n, 0.5)
        if ok.sum() > 2:
            r[ok] = np.argsort(np.argsort(col[ok])) / max(1, ok.sum() - 1)
        r[~ok] = rng.random((~ok).sum())
        rango[:, j] = r
    gruppi = sorted({d['gruppo'] for d in db})
    gi = np.array([gruppi.index(d['gruppo']) for d in db])
    # i grappoli stanno su una spirale verticale
    k = len(gruppi)
    ang = np.arange(k) * 2.4
    centri = np.stack([1.15 * np.cos(ang), (np.arange(k) / max(1, k - 1) - 0.5) * 2.4, 1.15 * np.sin(ang)], 1)
    pos = centri[gi] + (rango[:, [0, 2, 3]] - 0.5) * 1.15 + (rng.random((n, 3)) - 0.5) * 0.25
    # ogni scheda e' collegata alle 4 piu' simili (poi se ne usano 'Collegamenti')
    d2 = ((pos[:, None, :] - pos[None, :, :]) ** 2).sum(2)
    np.fill_diagonal(d2, 1e9)
    vicini = np.argsort(d2, 1)[:, :4]
    S.update(db=db, n=n, pos=pos, rango=rango, val=val, vicini=vicini, fase=rng.random((n, 3)) * 6.28,
             dim=0.7 + 0.9 * rango[:, 2], energia=np.zeros(n), eventi=[], pannelli={}, ultimo=0.0, prossimo=0.5,
             t_prec=absTime.seconds, rng=random.Random(11))
    # ventaglio: curve che convergono in un punto
    m = 90
    S['vent'] = dict(x=np.linspace(-0.1, 1.1, m) * W + np.random.default_rng(3).normal(0, 12, m),
                     y=H * (0.52 + 0.1 * np.random.default_rng(4).random(m)),
                     v=0.05 + 0.12 * np.random.default_rng(5).random(m), f=np.random.default_rng(6).random(m))
    # sfondo sfumato
    t = np.linspace(0, 1, H)[:, None, None]
    alto, basso = np.array(SFONDO_ALTO[::-1]), np.array(SFONDO_BASSO[::-1])            # BGR, come tutto il resto
    S['sfondo'] = (alto[None, None, :] * (1 - t) + basso[None, None, :] * t) * np.ones((1, W, 1))
    S['sfondo'] = S['sfondo'].astype(np.uint8)
    S['rgba'] = np.ones((H, W, 4), np.float32)           # buffer riusato a ogni fotogramma


def _impulsi(t, dt):
    # energia = quanto una scheda e' "sveglia" (1 = appena toccata, poi svanisce)
    e = S['energia']
    e *= math.exp(-dt * 1.4)
    if t > S['prossimo']:
        S['prossimo'] = t + 0.9 / max(0.2, _par('Velocita', 1.0))
        sorgente = S['rng'].randrange(S['n'])
        S['eventi'].append((t, sorgente, 1.0, 0, True))
    restanti = []
    for (quando, nodo, en, salti, sorgente) in S['eventi']:
        if quando > t:
            restanti.append((quando, nodo, en, salti, sorgente))
            continue
        e[nodo] = max(e[nodo], en)
        if salti == 0 or (salti == 2 and S['rng'].random() < 0.6):
            S['pannelli'][nodo] = t
        if salti < 4:
            for nb in S['vicini'][nodo][:int(_par('Collegamenti', 3))]:
                if e[nb] < en * 0.8:
                    restanti.append((t + 0.24 / max(0.2, _par('Velocita', 1.0)), int(nb), en * 0.82, salti + 1, False))
    S['eventi'] = restanti
    # pannelli: durano 3.5 secondi, al massimo 'Pannelli' alla volta
    for k in [k for k, t0 in S['pannelli'].items() if t - t0 > 3.5]:
        del S['pannelli'][k]
    massimo = int(_par('Pannelli', 6))
    while len(S['pannelli']) > massimo:
        del S['pannelli'][min(S['pannelli'], key=S['pannelli'].get)]


def _proietta(t):
    p = S['pos'] + 0.07 * np.sin(t * 0.45 + S['fase'])           # le schede "respirano" piano
    a = t * 0.09 * _par('Rotazione', 1.0)
    c, s = math.cos(a), math.sin(a)
    x = p[:, 0] * c + p[:, 2] * s
    z = -p[:, 0] * s + p[:, 2] * c
    y = p[:, 1] * 0.95 + z * 0.18                                   # leggera inclinazione
    prof = DISTANZA - z
    sc = FOCALE / prof
    return W / 2 + x * sc, H / 2 - y * sc, sc, z


def _ventaglio(layer, t):
    v = S['vent']
    fx, fy = W * 0.5, H * 0.80                                       # punto in cui convergono
    u = np.linspace(0, 1, 36)[None, :]
    x0, y0 = v['x'][:, None], v['y'][:, None]
    cx = x0 + (fx - x0) * 0.55
    cy = y0 + (fy - y0) * 0.18 + 22 * np.sin(t * 0.6 + v['f'][:, None] * 6)
    bx = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u ** 2 * fx
    by = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u ** 2 * fy
    curve = np.stack([bx, by], 2).astype(np.int32)
    cv2.polylines(layer, list(curve), False, tuple(int(c * 0.55) for c in VENTAGLIO[::-1]), 1, cv2.LINE_AA)
    # pacchetti di luce che scorrono verso il punto
    for i in range(0, len(curve), 2):
        k = int(((t * v['v'][i] + v['f'][i]) % 1.0) * 35)
        cv2.circle(layer, tuple(curve[i, k]), 2, (255, 245, 230), -1, cv2.LINE_AA)


def onCook(scriptOp):
    if not S:
        _carica()
    t = absTime.seconds
    dt = max(0.0, min(0.1, t - S['t_prec']))
    S['t_prec'] = t
    _impulsi(t, dt)
    x, y, sc, z = _proietta(t)
    nitido = np.zeros((H, W, 3), np.uint8)       # parte a fuoco (BGR)
    morbido = np.zeros((H, W, 3), np.uint8)      # parte fuori fuoco (sfocata dopo)
    fan = np.zeros((H, W, 3), np.uint8)
    _ventaglio(fan, t)
    e = S['energia']
    nk = int(_par('Collegamenti', 3))
    fuoco = z > -0.35                            # le schede lontane vanno fuori fuoco
    # fili
    for i in range(S['n']):
        for j in S['vicini'][i][:nk]:
            if j < i and i in S['vicini'][j][:nk]:
                continue                          # filo gia' disegnato dall'altro capo
            lum = 0.16 + 0.84 * max(e[i], e[j])
            prof = 0.45 + 0.55 * (z[i] + z[j] + 3) / 6                # i fili lontani sono piu' deboli
            col = tuple(int(c * lum * prof) for c in FILO[::-1])
            dest = nitido if (fuoco[i] and fuoco[j]) else morbido
            cv2.line(dest, (int(x[i]), int(y[i])), (int(x[j]), int(y[j])), col, 1, cv2.LINE_AA)
    # sfere (da dietro a davanti), lucide: corpo + riflesso
    for i in np.argsort(z):
        r = max(1.5, 5.2 * S['dim'][i] * sc[i] / 150)
        lum = 0.62 + 0.38 * e[i]
        dest = nitido if fuoco[i] else morbido
        c = (int(x[i]), int(y[i]))
        cv2.circle(dest, c, int(round(r)), tuple(int(v * lum * 0.78) for v in BIANCO[::-1]), -1, cv2.LINE_AA)
        if r > 2.5:
            cv2.circle(dest, (c[0] - int(r * 0.3), c[1] - int(r * 0.3)), max(1, int(r * 0.45)), tuple(int(v * lum) for v in BIANCO[::-1]), -1, cv2.LINE_AA)
        if e[i] > 0.15:
            cv2.circle(dest, c, int(r + 3 + 7 * e[i]), (255, 235, 200), 1, cv2.LINE_AA)
    # pannelli con i dati della scheda (testo a meta' risoluzione e ingrandito: aspetto "pixel")
    testo = np.zeros((H // 2, W // 2, 3), np.uint8)
    occupati = []                                                  # pannelli gia' disegnati: non si sovrappongono
    for nodo, t0 in sorted(S['pannelli'].items(), key=lambda kv: kv[1]):
        vita = t - t0
        a = min(1.0, vita / 0.35) * min(1.0, (3.5 - vita) / 0.6)
        if a <= 0 or not (0 < x[nodo] < W and 0 < y[nodo] < H):
            continue
        d = S['db'][nodo]
        v = S['val'][nodo]
        lato = 1 if x[nodo] < W * 0.65 else -1
        px, py = int(x[nodo]) + lato * 26, int(y[nodo]) - 44
        w, h = 236, 52
        x0 = px if lato > 0 else px - w
        if any(abs(x0 - a) < w and abs(py - b) < h + 8 for a, b in occupati):
            continue
        occupati.append((x0, py))
        col = tuple(int(255 * a) for _ in range(3))
        cv2.line(nitido, (int(x[nodo]), int(y[nodo])), (px, py + h // 2), col, 1, cv2.LINE_AA)
        sub = nitido[py:py + h, x0:x0 + w]
        if sub.shape[0] == h and sub.shape[1] == w:
            sub[:] = (sub * 0.25).astype(np.uint8)            # fondo scuro semitrasparente
        cv2.rectangle(nitido, (x0, py), (x0 + w, py + h), col, 1, cv2.LINE_AA)
        nome = d['specie'][:22].upper()
        gr = d['gruppo'][:24].upper()
        mis = 'PET %s FOG %s GR %s' % tuple('-' if np.isnan(q) else ('%d' % q if i < 2 else '%.2f' % q) for i, q in enumerate(v[:3]))
        for riga, s in enumerate((nome, gr, mis)):
            cv2.putText(testo, s, ((x0 + 8) // 2, (py + 15 + riga * 15) // 2), cv2.FONT_HERSHEY_PLAIN, 0.62,tuple(int(255 * a) for _ in range(3)), 1)
    testo = cv2.resize(testo, (W, H), interpolation=cv2.INTER_NEAREST)
    # composizione: sfondo + ventaglio + fuori fuoco sfocato + a fuoco + testo + alone
    piccolo = lambda im: cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA)         # sfocature a bassa risoluzione: molto piu' veloci
    grande = lambda im: cv2.resize(im, (W, H), interpolation=cv2.INTER_LINEAR)
    sfocato = grande(cv2.GaussianBlur(piccolo(morbido), (0, 0), 1.2))
    luce = cv2.add(cv2.add(fan, nitido), sfocato)
    alone = cv2.convertScaleAbs(grande(cv2.GaussianBlur(piccolo(luce), (0, 0), 3.5)), alpha=_par('Luce', 0.7) * 1.6)
    out = cv2.add(cv2.add(cv2.add(S['sfondo'], luce), alone), testo)
    rgba = S['rgba']
    rgba[..., :3] = out[::-1, :, ::-1] * (1.0 / 255.0)      # da BGR a RGB, origine in basso a sinistra
    scriptOp.copyNumpyArray(rgba)
    return
