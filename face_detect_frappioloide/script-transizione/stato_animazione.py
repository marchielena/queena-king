# =====================================================================
# STATO DELL'ANIMAZIONE  (nodo 'stato_animazione')
# ---------------------------------------------------------------------
# E' il "regista": decide in che momento siamo e scrive i valori nel pannello
# del contenitore volto_fiore (pagina Stato). Tutto il resto della patch legge
# solo quei valori. Viene chiamato a ogni fotogramma dal nodo 'esegui_stato'.
#
# LE QUATTRO FASI (parametro Fase):
#   0 SCANSIONE     webcam in bianco e nero + finestre sulle parti del viso + dati
#                   reali. Dura finche' NON premi il TASTO 3 (non c'e' piu' un
#                   tempo fisso). Tscan conta i secondi di scansione, solo mentre
#                   il volto e' riconosciuto: serve a far aprire le finestre a cascata.
#   1 DISSOLUZIONE  la foto diventa pixel e i pixel si allontanano dalla figura.
#   2 RICOMPOSIZIONE i pixel tornano indietro e formano un fiore del database.
#   3 FIORE         il fiore resta fermo sullo schermo (si muove piano e mostra
#                   i suoi dati). Per ora ci si esce solo col tasto 2.
# TASTO 2 -> riparti(): torna alla fase 0 (webcam).
# TASTO 3 -> avvia(): dalla scansione parte la dissoluzione (fase 1).
# COSA CAMBIARE: i secondi di ogni fase sono nel pannello. Qui puoi cambiare
#   ATTESA_FIORE (dopo quanti secondi di scansione si sceglie il fiore, cosi'
#   la foto ha il tempo di scaricarsi) e DISSOLVENZA_FOTO / DISSOLVENZA_FIORE
#   (quanto durano i passaggi morbidi tra foto, pixel e fiore finale).
# =====================================================================
PANNELLO = '/project1/volto_fiore'
ATTESA_FIORE = 1.5          # secondi di scansione dopo i quali si sceglie il fiore da scaricare
DISSOLVENZA_FOTO = 0.5      # secondi per passare dalla foto scontornata ai pixel
DISSOLVENZA_FIORE = 1.2     # secondi per passare dai pixel al fiore completo con i suoi dati
TEMPO_GRANA = 1.2           # secondi in cui la foto diventa grana e righe glitch prima di sparpagliarsi
PERSO_VOLTO = 1.0           # se il volto sparisce piu' di cosi' (secondi) la scansione ricomincia

_s = {'fase': 0, 'tscan': 0.0, 'tfase': 0.0, 'prec': None, 'fiore_scelto': False, 'perso': 0.0}


def _p():
    return op(PANNELLO).par


def _dolce(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _lim(x):
    return max(0.0, min(1.0, x))


def riparti():
    """Torna alla situazione iniziale: webcam in bianco e nero + scansione del volto (tasto 2)."""
    _s.update({'fase': 0, 'tscan': 0.0, 'tfase': 0.0, 'fiore_scelto': False, 'perso': 0.0})
    p = _p()
    p.Fase = 0; p.Grana = 0; p.Caos = 0; p.Tscan = 0; p.Pdiss = 0; p.Pric = 0; p.Peso = 0
    p.Mixtaglio = 1; p.Mixfiore = 0; p.Visdati = 1
    op(PANNELLO + '/scie_memoria').par.resetpulse.pulse() if hasattr(op(PANNELLO + '/scie_memoria').par, 'resetpulse') else None


def avvia():
    """TASTO 3: dalla scansione parte la transizione (dissoluzione in pixel). Funziona solo in fase 0."""
    if _s['fase'] != 0:
        return
    p = _p()
    volto = op(PANNELLO + '/dati_volto').module
    _s['fase'] = 1; _s['tfase'] = 0.0
    cx, cy, _ = volto.mondo(1) if volto.trovato() else (0.0, 0.0, 0.0)     # i pixel partono dal naso
    p.Centrox = cx; p.Centroy = cy
    p.Fase = 1
    if not _s['fiore_scelto']:                      # se il fiore non e' ancora stato scelto, lo sceglie ora
        _s['fiore_scelto'] = True
        op('/project1/fiore_dataart/cambia_fiore').module.nuovo()


def update():
    p = _p()
    t = absTime.seconds
    dt = 0.0 if _s['prec'] is None else min(0.1, t - _s['prec'])
    _s['prec'] = t
    p.Tempo = t
    volto = op(PANNELLO + '/dati_volto').module
    fase = _s['fase']

    if fase == 0:                                   # ---- SCANSIONE ----
        if volto.trovato():
            _s['perso'] = 0.0
            _s['tscan'] += dt
        else:
            _s['perso'] += dt
            if _s['perso'] > PERSO_VOLTO:
                _s['tscan'] = 0.0                   # il volto e' sparito: si ricomincia da capo
                _s['fiore_scelto'] = False
        p.Tscan = _s['tscan']
        p.Visdati = _lim(_s['tscan'] / 0.8)         # le scritte compaiono piano
        if _s['tscan'] >= ATTESA_FIORE and not _s['fiore_scelto']:
            _s['fiore_scelto'] = True
            op('/project1/fiore_dataart/cambia_fiore').module.nuovo()      # sceglie e scarica il fiore
    elif fase == 1:                                 # ---- DISSOLUZIONE ----
        # 1) la foto diventa GRANA (puntini + righe glitch), 2) i punti si SPARPAGLIANO a caso
        _s['tfase'] += dt
        tf = _s['tfase']
        p.Grana = _dolce(tf / TEMPO_GRANA)
        p.Mixtaglio = 1 - _lim((tf - TEMPO_GRANA * 0.6) / (TEMPO_GRANA * 0.4))
        p.Visdati = 1 - _lim(tf / TEMPO_GRANA)
        p.Pdiss = _lim((tf - TEMPO_GRANA) / p.Durdiss.eval())
        if p.Pdiss.eval() >= 1:
            _s['fase'] = 2; _s['tfase'] = 0.0
    elif fase == 2:                                 # ---- RICOMPOSIZIONE ----
        _s['tfase'] += dt
        p.Pric = _lim(_s['tfase'] / p.Durric.eval())
        p.Peso = p.Pric.eval()                      # il fiore comincia a muoversi mentre si forma
        if p.Pric.eval() >= 1:
            _s['fase'] = 3; _s['tfase'] = 0.0
    else:                                           # ---- FIORE ----
        _s['tfase'] += dt
        p.Peso = 1
        p.Mixfiore = _lim(_s['tfase'] / DISSOLVENZA_FIORE)
    p.Caos = 0.0 if _s['fase'] == 0 else _lim(p.Pdiss.eval()) * (1 - _lim(p.Pric.eval()))
    p.Fase = _s['fase']
