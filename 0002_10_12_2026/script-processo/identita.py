# =====================================================================
# IDENTITA' -> FIORE  +  REGIA DEL PROCESSO
# Il processo ha 4 stati, uno dopo l'altro:
# 1. ATTESA: aspetta un volto (per almeno 1 secondo). Si vede la camera.
# 2. SCANSIONE (SCAN secondi): si vede la camera con il blob tracking; intanto misura
#    le PROPORZIONI del volto (3 rapporti: forma del viso, distanza fra gli occhi,
#    larghezza del naso) e ne ricava il fiore dell'identita'.
# 3. TRASFORMAZIONE (TRASF secondi): la persona appare fatta di pixel, i pixel si
#    spezzano (caos) e si ricompongono nel fiore.
# 4. FIORE: resta il fiore dell'identita', con i crediti della foto.
# Il tasto 1 chiama ricomincia() e riparte dall'attesa.
#
# COSA CAMBIARE (qui sotto):
#  SCAN, TRASF = durate in secondi.
#  FASCIA = larghezza delle fasce usate per scegliere il fiore di una persona NUOVA.
#  TOLLERANZA = quanto possono differire le proporzioni per riconoscere la STESSA persona
#               (piu' basso = piu' severo).
#  FRONTALE = quanto puo' essere girata la testa durante la scansione.
#  PICCO_CAOS = quanto si spezzano i pixel al massimo (0-1).
# =====================================================================
import math

SCAN = 6.0          # secondi di scansione
TRASF = 7.0         # secondi di trasformazione persona -> fiore
FASCIA = 0.06
TOLLERANZA = 0.035
FRONTALE = 0.12
PICCO_CAOS = 1.0
_s = {'note': [], 'stato': 'attesa', 't0': 0.0, 't1': 0.0, 'visto_da': None, 'campioni': [],
      'tutti': [], 'firma': None, 'fiore': None, 'mostra': 0.0, 'ultimo': 0.0}


def _viso():
    # Le coordinate dei 478 punti del volto (MediaPipe). Se non c'e' un volto, restituisce None.
    c = op('/project1/scansione/punti_volto')
    if c.numChans < 2 or c.numSamples < 400:
        return None
    return c['x'], c['y']


def _di_fronte(x, y):
    # Il naso deve stare a meta' fra le due guance: se la testa e' girata le proporzioni cambiano e salto quel fotogramma.
    sx, dx = x[1] - x[234], x[454] - x[1]
    return abs(sx - dx) / (sx + dx) < FRONTALE


def _firma(x, y):
    # distanza fra due punti (la x e' allargata 16/9 perche' l'immagine e' piu' larga che alta)
    d = lambda a, b: math.hypot((x[a] - x[b]) * 16 / 9, y[a] - y[b])
    larghezza = d(234, 454)             # da guancia a guancia
    altezza = d(10, 152)                # da fronte a mento
    return (larghezza / altezza,        # 1) forma del viso
            d(33, 263) / larghezza,     # 2) distanza fra gli occhi
            d(129, 358) / larghezza)    # 3) larghezza del naso (non cambia con l'espressione)


def _regia(mostra_obiettivo, fase, caos):
    # Scrive i valori che comandano il render. 'mostra' sale/scende piano (dissolvenza da una vista all'altra).
    ora = absTime.seconds
    dt = max(0.0, min(0.1, ora - _s['ultimo']))
    _s['ultimo'] = ora
    if _s['mostra'] < mostra_obiettivo:
        _s['mostra'] = min(mostra_obiettivo, _s['mostra'] + dt / 0.8)
    else:
        _s['mostra'] = max(mostra_obiettivo, _s['mostra'] - dt / 0.5)
    op('/project1/scansione').par.Mostrapatch = _s['mostra']      # 0 = camera/scansione, 1 = fiore
    p = op('/project1/fiore_dataart')
    p.par.Fase = fase                                              # 0 = persona, 1 = fiore
    p.par.Caos = caos * PICCO_CAOS                                 # pixel che si spezzano


def _testo(riga):
    op('/project1/scansione/testo_stato').par.text = riga


def _scrivi():
    t = op('/project1/scansione/stato_scansione'); t.clear()
    t.appendRow(['stato', _s['stato']])
    t.appendRow(['progresso', round(min(1.0, (absTime.seconds - _s['t0']) / SCAN), 2) if _s['stato'] == 'scansione' else (1 if _s['stato'] in ('trasformazione', 'fiore') else 0)])
    t.appendRow(['firma', ' '.join('%.3f' % v for v in _s['firma']) if _s['firma'] else ''])
    t.appendRow(['fiore', _s['fiore'] or ''])


def ricomincia():
    # Chiamata dal tasto 1: azzera tutto e torna in attesa.
    _s.update(stato='attesa', visto_da=None, campioni=[], firma=None, fiore=None)
    _scrivi()


def passo():
    # Chiamata a ogni fotogramma dal nodo 'macchina'.
    v = _viso()
    ora = absTime.seconds
    stato = _s['stato']
    if stato == 'attesa':
        _regia(0, 0, 0)
        _testo('IN ATTESA DEL VOLTO' if v is None else 'VOLTO RILEVATO')
        if v is None:
            _s['visto_da'] = None
        else:
            _s['visto_da'] = _s['visto_da'] or ora
            if ora - _s['visto_da'] > 1.0:
                _s.update(stato='scansione', t0=ora, campioni=[], tutti=[])
    elif stato == 'scansione':
        _regia(0, 0, 0)
        _testo('SCANSIONE  %d / %d s' % (min(SCAN, ora - _s['t0']), SCAN))
        if v is None:
            _s.update(stato='attesa', visto_da=None)          # il volto e' sparito: ricomincio
        else:
            f = _firma(*v)
            _s['tutti'].append(f)
            if _di_fronte(*v):
                _s['campioni'].append(f)
            if ora - _s['t0'] >= SCAN and len(_s['tutti']) >= 10:
                # uso i fotogrammi di fronte; se sono pochi (testa sempre girata) uso tutti quelli raccolti
                usati = _s['campioni'] if len(_s['campioni']) >= 20 else _s['tutti']
                n = len(usati)
                _s['firma'] = tuple(sum(c[i] for c in usati) / n for i in range(3))
                scegli()
                _s.update(stato='trasformazione', t1=ora)
    elif stato == 'trasformazione':
        t = min(1.0, (ora - _s['t1']) / TRASF)                 # 0 -> 1 durante la trasformazione
        # fase: persona fino al 40%, poi passa al fiore fra il 40% e il 60%
        fase = max(0.0, min(1.0, (t - 0.4) / 0.2))
        # caos: sale dal 10% al 50% (picco), poi scende fino al 100%
        caos = math.sin(math.pi * max(0.0, min(1.0, (t - 0.25) / 0.7))) ** 1.5
        _regia(1, fase, caos)
        _testo('')
        if t >= 1.0:
            _s['stato'] = 'fiore'
    elif stato == 'fiore':
        _regia(1, 1, 0)
        _testo('')
    _scrivi()


def scegli():
    # 1) Riconosco la persona: se le sue proporzioni sono vicine (TOLLERANZA) a quelle di
    #    qualcuno gia' scansionato, riuso il suo fiore. La memoria dura finche' TouchDesigner e' aperto.
    # 2) Altrimenti e' una persona nuova: dalle proporzioni ricavo un numero che sceglie un fiore
    #    del database, saltando i fiori gia' assegnati ad altri.
    cf = op('/project1/fiore_dataart/cambia_fiore').module
    for firma, specie in _s['note']:
        if math.dist(firma, _s['firma']) < TOLLERANZA:
            _s['fiore'] = specie
            cf.nuovo(specie)
            return
    fasce = [int(f / FASCIA) for f in _s['firma']]
    numero = fasce[0] * 7919 + fasce[1] * 104729 + fasce[2] * 1299709       # numeri primi: mescolano bene
    tutti = sorted(cf.elenco(), key=lambda x: x['specie'])
    usati = [s for _, s in _s['note']]
    for passo_ in range(len(tutti)):
        scelto = tutti[(numero + passo_) % len(tutti)]
        if scelto['specie'] not in usati:
            break
    _s['note'].append((_s['firma'], scelto['specie']))
    _s['fiore'] = scelto['specie']
    cf.nuovo(scelto['specie'])
