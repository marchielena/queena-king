# =====================================================================
# CAMBIA FIORE  (si attiva col tasto 1 della tastiera)
# 1. legge l'elenco fiori.json dal repository GitHub (database-fiori)
# 2. sceglie un fiore a caso (diverso da quello attuale)
# 3. scarica la foto (la prima volta; poi la prende dalla cartella fiori-cache,
#    accanto al file di TouchDesigner) e la mette in immagine_fiore
# 4. sceglie da solo il tipo di maschera e scrive i crediti dell'autore
# =====================================================================
import json, os, random, math, subprocess, urllib.parse

P = op('/project1/fiore_dataart')
# Indirizzo delle foto nel repository. COSA CAMBIARE: se sposti la cartella o il ramo, cambia qui.
BASE = 'https://raw.githubusercontent.com/marchielena/queena-king/main/database-fiori/'
# Database locale: la cartella database-fiori del repository (accanto a questa cartella). Se c'e', uso le foto da li' e non serve internet.
DATABASE = os.path.normpath(os.path.join(project.folder, '..', 'database-fiori'))
CARTELLA = os.path.join(project.folder, 'fiori-cache')     # foto gia' scaricate
_stato = {'elenco': None, 'attuale': None}


def _scarica(file_remoto, file_locale):
    locale_db = os.path.join(DATABASE, file_remoto)
    if os.path.exists(locale_db):
        return locale_db                                   # gia' nel database locale: niente download
    # Scarica solo se il file non c'e' gia' in cache. Se vuoi riscaricare, cancella la cartella fiori-cache.
    # Uso 'curl' (programma del sistema) perche' il Python di TouchDesigner non conosce i certificati di GitHub.
    if not os.path.exists(file_locale):
        os.makedirs(os.path.dirname(file_locale), exist_ok=True)
        url = BASE + urllib.parse.quote(file_remoto)
        temporaneo = file_locale + '.parziale'
        risultato = subprocess.run(['curl', '-fsSL', '--max-time', '25', '-o', temporaneo, url],
                                   capture_output=True, text=True)
        if risultato.returncode != 0:
            if os.path.exists(temporaneo):
                os.remove(temporaneo)
            raise RuntimeError('download fallito (%s)' % (risultato.stderr.strip() or risultato.returncode))
        os.replace(temporaneo, file_locale)       # il file compare solo se il download e' completo
    return file_locale


def elenco():
    if _stato['elenco'] is None:
        percorso = _scarica('fiori.json', os.path.join(CARTELLA, 'fiori.json'))
        with open(percorso, encoding='utf-8') as f:
            _stato['elenco'] = json.load(f)
    return _stato['elenco']


def nuovo(specie=None, forma=None):
    # Cambia il fiore. Senza argomento: a caso. Con nuovo('Ophrys apifera'): quello indicato.
    os.makedirs(CARTELLA, exist_ok=True)
    try:
        tutti = elenco()
        if specie:
            candidati = [x for x in tutti if x['specie'] == specie]
        else:
            candidati = [x for x in tutti if x['file'] != (_stato['attuale'] or {}).get('file')]
        scelto = random.choice(candidati)
        locale = _scarica(scelto['file'], os.path.join(CARTELLA, os.path.basename(scelto['file'])))
    except Exception as errore:
        op('/project1/fiore_dataart/crediti').par.text = 'Errore di rete: %s' % errore
        debug('Cambia fiore: errore', errore)
        return None
    foto = locale
    if forma:
        # Fiore PROCEDURALE: disegnato dai numeri del volto; dalla foto scelta prende solo i colori.
        _stato['n'] = 1 - _stato.get('n', 0)       # due nomi alternati, cosi' TouchDesigner ricarica l'immagine
        locale = op('/project1/fiore_dataart/fiore_procedurale').module.genera(
            foto, scelto.get('gruppo'), forma, os.path.join(CARTELLA, 'procedurale%d.png' % _stato['n']))
    _stato['attuale'] = scelto
    op('/project1/fiore_dataart/immagine_fiore').par.file = locale
    nome = scelto['specie'] + (' (%s)' % scelto['nomeComune'] if scelto.get('nomeComune') else '')
    # Crediti: le licenze delle foto chiedono di citare autore e licenza.
    if forma:
        op('/project1/fiore_dataart/crediti').par.text = 'Fiore generato dal volto  |  colori da %s  |  foto: %s, %s' % (nome, scelto['autore'], scelto['licenza'])
    else:
        op('/project1/fiore_dataart/crediti').par.text = '%s  |  %s  |  %s' % (nome, scelto['autore'], scelto['licenza'])
    op('/project1/fiore_dataart/logica_dati').module._cache.clear()      # le scritte scelgono pixel nuovi
    if forma:
        # il fiore procedurale ha sfondo nero: basta la luminosita' con soglia bassa
        P.par.Maschera = 'lumin'
        P.par.Soglia = 0.06
    else:
        run('op("/project1/fiore_dataart/cambia_fiore").module.scegli_maschera()', delayFrames=6)   # aspetta che la foto sia caricata
    return nome


def _misura(top):
    # Quanto la maschera e' piu' chiara al CENTRO della foto che ai BORDI. Piu' e' alto, meglio separa il fiore dallo sfondo.
    centro, bordo = [], []
    for a in range(14):
        for b in range(14):
            u, v = (a + 0.5) / 14, (b + 0.5) / 14
            valore = top.sample(u=u, v=v)[0]
            lontano = max(abs(u - 0.5), abs(v - 0.5))
            if lontano < 0.2:
                centro.append(valore)
            elif lontano > 0.35:
                bordo.append(valore)
    mc, mb = sum(centro) / len(centro), sum(bordo) / len(bordo)
    return mc - mb, (mc + mb) / 2


def scegli_maschera():
    # Prova le tre maschere (tinta rossa, saturazione, luminosita') e tiene quella che separa meglio
    # il centro della foto (di solito il fiore) dai bordi (lo sfondo). La soglia del nero e' a meta'
    # tra la luminosita' media del centro e quella dei bordi.
    # Puoi sempre cambiare tutto a mano nel pannello Fiore ('Come separo il fiore dal fondo', 'Soglia del fondo nero').
    prove = [('tinta', 'maschera_fiore'), ('satur', 'maschera_satur'), ('lumin', 'maschera_lumin')]
    risultati = []
    for nome, nodo in prove:
        contrasto, meta = _misura(op('/project1/fiore_dataart/' + nodo))
        risultati.append((contrasto, nome, meta))
    contrasto, nome, meta = max(risultati)
    P.par.Maschera = nome
    P.par.Soglia = max(0.1, min(0.6, meta))       # COSA CAMBIARE: i limiti 0.1 e 0.6
    debug('Maschera scelta:', nome, 'soglia', round(P.par.Soglia.eval(), 2), [(n, round(cc, 2)) for cc, n, _ in risultati])

