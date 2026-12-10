# =====================================================================
# IDENTITA' -> FIORE  +  REGIA DEL PROCESSO
# Il processo ha 4 stati, uno dopo l'altro (i passaggi si sovrappongono, niente stacchi):
# 1. ATTESA: aspetta un volto (per almeno 1 secondo). Si vede la camera.
# 2. SCANSIONE (SCAN secondi): blob tracking sul volto. Intanto misuro 4 numeri del volto
#    (vedi "DAL VOLTO AL FIORE" sotto). Nell'ULTIMO secondo la persona inizia gia' ad apparire fatta di pixel.
# 3. TRASFORMAZIONE (TRASF secondi): i pixel si spezzano in particelle e si ricompongono nel fiore.
# 4. FIORE: resta il fiore dell'identita'. E' un fiore PROCEDURALE (disegnato da fiore_procedurale.py con i\n#    4 numeri ricavati dal volto); dalla foto del database scelta prende solo i colori, il nome e i crediti.
# Il tasto 1 chiama ricomincia() e riparte dall'attesa.
#
# DAL VOLTO AL FIORE  (solo numeri e distanze, mai colori)
# Misuro 4 rapporti sul volto e 4 caratteristiche geometriche su ogni foto del database
# (le foto sono misurate da analizza_fiori.py e salvate in fiori-caratteristiche.json).
# Ogni rapporto del volto e' collegato a UNA caratteristica del fiore, per somiglianza di significato:
#   distanza fra gli occhi / larghezza viso  ->  NUMERO DI PETALI       (piu' spazio fra gli occhi = fiore piu' "aperto", piu' petali)
#   larghezza del naso / larghezza viso      ->  NUMERO DI FOGLIE       (il naso e' il "centro" del volto, le foglie sono il fusto)
#   larghezza viso / altezza viso            ->  GRANDEZZA DEI PETALI   (viso largo = petali grandi e tondi, viso lungo = petali piccoli e stretti)
#   quanto la testa e' di fronte             ->  PROSPETTIVA            (di fronte = fiore visto dall'alto, girata = fiore visto di lato)
# Ogni numero del volto diventa una POSIZIONE da 0 a 1 dentro il suo intervallo normale (RANGHI);
# ogni foto ha la stessa posizione 0-1 rispetto a tutti gli altri fiori (rango). La persona riceve il fiore
# la cui combinazione di 4 posizioni e' la piu' vicina alla sua, saltando i fiori gia' dati ad altri.
#
# COSA CAMBIARE (qui sotto):
#  SCAN, TRASF = durate in secondi.   ANTICIPO = secondi prima della fine della scansione in cui parte la dissolvenza.
#  RANGHI = intervallo "normale" di ogni misura del volto (min, max).
#  TOLLERANZA = quanto possono differire le proporzioni per riconoscere la STESSA persona (piu' basso = piu' severo).
#  FRONTALE = quanto puo' essere girata la testa per contare un fotogramma "di fronte".
#  PICCO_CAOS = quanto si spezzano i pixel al massimo (0-1).
# =====================================================================
import math, json, os
from bisect import bisect_left, bisect_right

SCAN = 4.0          # secondi di scansione
TRASF = 7.0         # secondi di trasformazione persona -> fiore
ANTICIPO = 1.2      # la dissolvenza verso i pixel parte questi secondi prima della fine della scansione
TOLLERANZA = 0.035
FRONTALE = 0.12
PICCO_CAOS = 1.0
CHIAVI = ('petali', 'foglie', 'grandezza', 'prospettiva')         # caratteristiche del fiore
# intervallo normale di ogni misura del volto: (minimo, massimo)
RANGHI = {'occhi': (0.58, 0.76), 'naso': (0.22, 0.36), 'forma': (0.62, 0.92), 'giro': (0.0, 0.5)}
_s = {'note': [], 'stato': 'attesa', 't0': 0.0, 't1': 0.0, 'visto_da': None, 'campioni': [],
      'tutti': [], 'firma': None, 'misure': None, 'fiore': None, 'mostra': 0.0, 'ultimo': 0.0}
_f = {'dati': None}


# ---------------------------------------------------------------- misure del volto
def _viso():
    # Le coordinate dei 478 punti del volto (MediaPipe). Se non c'e' un volto, restituisce None.
    c = op('/project1/scansione/punti_volto')
    if c.numChans < 2 or c.numSamples < 400:
        return None
    return c['x'], c['y']


def _giro(x, y):
    # 0 = testa di fronte (il naso sta a meta' fra le guance), cresce quando la testa gira.
    sx, dx = x[1] - x[234], x[454] - x[1]
    return abs(sx - dx) / (sx + dx)


def _firma(x, y):
    # distanza fra due punti (la x e' allargata 16/9 perche' l'immagine e' piu' larga che alta)
    d = lambda a, b: math.hypot((x[a] - x[b]) * 16 / 9, y[a] - y[b])
    larghezza = d(234, 454)             # da guancia a guancia
    altezza = d(10, 152)                # da fronte a mento
    return (larghezza / altezza,        # forma del viso
            d(33, 263) / larghezza,     # distanza fra gli occhi
            d(129, 358) / larghezza,    # larghezza del naso (non cambia con l'espressione)
            _giro(x, y))                # quanto la testa e' girata


def _media(lista, n=None):
    lista = lista[-n:] if n else lista
    return tuple(sum(c[i] for c in lista) / len(lista) for i in range(4))


# ---------------------------------------------------------------- misure dei fiori
def _fiori():
    # Carica le misure dei fiori e calcola, per ognuna, il "rango" 0-1 fra tutti i fiori.
    if _f['dati'] is None:
        percorso = os.path.join(project.folder, 'fiori-caratteristiche.json')
        with open(percorso, encoding='utf-8') as fh:
            dati = json.load(fh)
        ordinati = {k: sorted(v[k] for v in dati.values()) for k in CHIAVI}
        rango = {}
        for specie, v in dati.items():
            rango[specie] = tuple((bisect_left(ordinati[k], v[k]) + bisect_right(ordinati[k], v[k])) / 2 / len(ordinati[k])
                                  for k in CHIAVI)
        _f['dati'] = (dati, ordinati, rango)
    return _f['dati']


def _posizioni(m):
    # I 4 numeri del volto -> 4 posizioni 0-1, nell'ordine di CHIAVI (petali, foglie, grandezza, prospettiva).
    def u(valore, nome):
        lo, hi = RANGHI[nome]
        return max(0.0, min(1.0, (valore - lo) / (hi - lo)))
    forma, occhi, naso, giro = m
    return (u(occhi, 'occhi'), u(naso, 'naso'), u(forma, 'forma'), 1.0 - u(giro, 'giro'))


def _obiettivo(pos):
    # Il fiore "ideale" per quelle posizioni: il valore che sta a quella posizione fra tutti i fiori misurati.
    _, ordinati, _ = _fiori()
    # uso solo la parte centrale (10%-90%): cosi' i fiori non diventano mai troppo piccoli o troppo schiacciati
    return [ordinati[k][int(round((0.1 + 0.8 * p) * (len(ordinati[k]) - 1)))] for k, p in zip(CHIAVI, pos)]


def _riga_scansione():
    # Testo mostrato durante la scansione: il numero misurato sul volto e il valore del fiore che ne risulta.
    m = _media(_s['tutti'], 30)
    ob = _obiettivo(_posizioni(m))
    return ('OCCHI %.2f  >  PETALI %d\nNASO %.2f  >  FOGLIE %d\nFORMA VISO %.2f  >  GRANDEZZA PETALI %.2f\nROTAZIONE %.2f  >  PROSPETTIVA %.2f'
            % (m[1], ob[0], m[2], ob[1], m[0], ob[2], m[3], ob[3]))


def etichetta():
    # Scritta in basso nel render finale: fase del processo e, a fiore pronto, le misure collegate.
    st = _s['stato']
    base = {'attesa': '0 / 3  IN ATTESA', 'scansione': '1 / 3  SCANSIONE VOLTO',
            'trasformazione': '2 / 3  PIXEL'}.get(st)
    if base:
        return base
    if st == 'fiore' and _s['fiore']:
        d = _s.get('forma') or _fiori()[0].get(_s['fiore'])
        if d:
            return '3 / 3  FIORE\npetali %d  foglie %d  grandezza %.2f  prospettiva %.2f' % (d['petali'], d['foglie'], d['grandezza'], d['prospettiva'])
    return '3 / 3  FIORE'


# ---------------------------------------------------------------- regia
def _regia(mostra_obiettivo, fase, caos, diretta=False):
    # Scrive i valori che comandano il render. 'mostra' = dissolvenza fra le due viste (0 = scansione, 1 = fiore).
    # Se diretta=True, mostra_obiettivo e' gia' il valore finale (rampa continua); altrimenti sale/scende piano.
    ora = absTime.seconds
    dt = max(0.0, min(0.1, ora - _s['ultimo']))
    _s['ultimo'] = ora
    if diretta:
        _s['mostra'] = mostra_obiettivo
    elif _s['mostra'] < mostra_obiettivo:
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


def _dolce(x):
    # 0 -> 1 con partenza e arrivo morbidi
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ricomincia():
    # Chiamata dal tasto 1: azzera tutto e torna in attesa.
    _s.update(stato='attesa', visto_da=None, campioni=[], tutti=[], firma=None, misure=None, fiore=None)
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
        # negli ultimi secondi la vista scansione sfuma nella persona fatta di pixel (fase 0, nessun caos)
        _regia(_dolce((ora - (_s['t0'] + SCAN - ANTICIPO)) / ANTICIPO), 0, 0, diretta=True)
        if v is None:
            _s.update(stato='attesa', visto_da=None)          # il volto e' sparito: ricomincio
        else:
            f = _firma(*v)
            _s['tutti'].append(f)
            if f[3] < FRONTALE:
                _s['campioni'].append(f)
            _testo('SCANSIONE  %.1f / %d s\n%s' % (min(SCAN, ora - _s['t0']), SCAN, _riga_scansione()))
            if ora - _s['t0'] >= SCAN and len(_s['tutti']) >= 10:
                # uso i fotogrammi di fronte; se sono pochi (testa sempre girata) uso tutti quelli raccolti
                usati = _s['campioni'] if len(_s['campioni']) >= 20 else _s['tutti']
                _s['firma'] = _media(usati)[:3]                # firma dell'identita' (3 rapporti)
                _s['misure'] = _media(usati)[:3] + (_media(_s['tutti'])[3],)   # la rotazione la misuro su tutti i fotogrammi
                scegli()
                _s.update(stato='trasformazione', t1=ora)
    elif stato == 'trasformazione':
        t = min(1.0, (ora - _s['t1']) / TRASF)                 # 0 -> 1 durante la trasformazione
        # mostra continua a salire fino a 1 (nessuno scatto), la persona di pixel resta un attimo, poi:
        # fase: dalla persona al fiore fra il 35% e il 75% (dissolvenza lunga)
        fase = _dolce((t - 0.35) / 0.4)
        # caos: sale dal 15%, picco al 50%, torna a zero al 100%
        caos = math.sin(math.pi * _dolce((t - 0.15) / 0.85)) ** 1.2
        _regia(1, fase, caos)
        _testo('')
        if t >= 1.0:
            _s['stato'] = 'fiore'
    elif stato == 'fiore':
        _regia(1, 1, 0)
        _testo('')
    _scrivi()


# ---------------------------------------------------------------- scelta del fiore
def scegli():
    # 1) Riconosco la persona: se le sue proporzioni sono vicine (TOLLERANZA) a quelle di
    #    qualcuno gia' scansionato, riuso il suo fiore. La memoria dura finche' TouchDesigner e' aperto.
    # 2) Altrimenti e' una persona nuova: la sua combinazione di 4 posizioni (petali, foglie, grandezza,
    #    prospettiva) viene confrontata con quella di ogni fiore; vince il piu' vicino fra quelli non ancora assegnati.
    cf = op('/project1/fiore_dataart/cambia_fiore').module
    for firma, specie, forma in _s['note']:
        if math.dist(firma, _s['firma']) < TOLLERANZA:
            _s['fiore'] = specie
            cf.nuovo(specie, forma)
            return
    pos = _posizioni(_s['misure'])
    rango = _fiori()[2]
    usati = [n[1] for n in _s['note']]
    candidati = [s for s in rango if s not in usati] or list(rango)
    scelto = min(candidati, key=lambda s: sum((a - b) ** 2 for a, b in zip(pos, rango[s])))
    # FORMA del fiore disegnato: i 4 valori ideali per le posizioni del volto (petali, foglie, grandezza, prospettiva)
    forma = dict(zip(CHIAVI, _obiettivo(pos)))
    _s['note'].append((_s['firma'], scelto, forma))
    _s['fiore'] = scelto
    _s['forma'] = forma
    cf.nuovo(scelto, forma)




