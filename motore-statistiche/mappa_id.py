"""Collega gli ID di F1DB a quelli di Jolpica.

Il sito usa gli ID di Jolpica negli indirizzi (/formula-1/piloti/leclerc) e nei
tag degli articoli in Sanity: le statistiche devono parlare la stessa lingua.
F1DB usa ID diversi (charles-leclerc). Il collegamento si fa una volta e si
salva in mappa-id.json; a ogni giro si cercano solo gli ID nuovi (esordienti,
team nuovi), interrogando Jolpica solo se serve.
"""
import json, math, os, re, time, unicodedata, urllib.request

JOLPICA = 'https://api.jolpi.ca/ergast/f1'
AGENTE = 'Lastcorner-statistiche/1.0 (+https://lastcorner.net)'

# Casi che il confronto automatico non risolve (nomi scritti in modo diverso).
PILOTI_A_MANO = {
    'asdrubal-fontes-bayardo': 'fontes',
    'jj-lehto': 'lehto',
    'yves-giraud-cabantous': 'cabantous',
}
# Team: Jolpica unisce alcune gestioni che F1DB tiene separate (Sauber e Kick
# Sauber, RB e Racing Bulls). Il sito segue Jolpica: stessa pagina.
TEAM_A_MANO = {
    'alpine': 'alpine', 'cadillac': 'cadillac', 'haas': 'haas',
    'sauber': 'sauber', 'kick-sauber': 'sauber', 'racing-bulls': 'rb', 'rb': 'rb',
    'manor': 'manor', 'midland': 'mf1', 'hill': 'hill',
    'derrington-francis': 'derrington', 'simca-gordini': 'simca',
    'lotus-f1': 'lotus_f1', 'lotus': 'team_lotus', 'lotus-racing': 'lotus_racing',
    'spyker-mf1': 'spyker_mf1',
}
CIRCUITI_A_MANO = {'jeddah': 'jeddah', 'las-vegas': 'las_vegas'}


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z]', '', s)


def scarica_jolpica(tipo, tabella, elenco, cache=None):
    """Elenco completo di piloti, team o circuiti da Jolpica (100 per richiesta)."""
    if cache and os.path.exists(cache):
        out = []
        for riga in open(cache):
            if riga.strip():
                out += json.loads(riga)['MRData'][tabella][elenco]
        return out
    out, offset, totale = [], 0, 1
    while offset < totale:
        req = urllib.request.Request(f'{JOLPICA}/{tipo}/?limit=100&offset={offset}', headers={'User-Agent': AGENTE})
        for tentativo in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    dati = json.load(r)['MRData']
                break
            except Exception:
                if tentativo == 2:
                    raise
                time.sleep(5)
        totale = int(dati['total'])
        out += dati[tabella][elenco]
        offset += 100
        time.sleep(0.5)  # Jolpica: massimo 4 richieste al secondo
    return out


def _id_di_riserva(f1db_id, usati):
    """ID per chi non c'e' in Jolpica: quello di F1DB con i trattini bassi, come fa Jolpica."""
    base = f1db_id.replace('-', '_')
    out, n = base, 2
    while out in usati:
        out, n = f'{base}_{n}', n + 1
    return out


def aggiorna_mappa(f1db, mappa, cartella_cache=None):
    """Completa la mappa con gli ID F1DB che mancano. Restituisce (mappa, nuovi)."""
    mappa = {k: dict(mappa.get(k, {})) for k in ('piloti', 'team', 'circuiti')}
    cache = lambda nome: os.path.join(cartella_cache, f'jolpica-{nome}.jsonl') if cartella_cache else None
    nuovi = []

    mancano = [d for d in f1db['drivers'] if d['id'] not in mappa['piloti']]
    if mancano:
        piloti_j = scarica_jolpica('drivers', 'DriverTable', 'Drivers', cache('drivers'))
        usati = set(mappa['piloti'].values())
        per_dob = {}
        for p in piloti_j:
            per_dob.setdefault(p.get('dateOfBirth'), []).append(p)
        for d in mancano:
            jid = PILOTI_A_MANO.get(d['id'])
            if not jid:
                cands = [p for p in per_dob.get(d['dateOfBirth'], []) if p['driverId'] not in usati]
                for regola in (
                    lambda p: norm(p['familyName']) == norm(d['lastName']),
                    lambda p: norm(p['givenName']) == norm(d['firstName']),
                    lambda p: True,  # unico nato quel giorno ancora libero
                ):
                    m = [p for p in cands if regola(p)]
                    if len(m) == 1:
                        jid = m[0]['driverId']
                        break
            if not jid or jid in usati:
                jid = _id_di_riserva(d['id'], usati)
            mappa['piloti'][d['id']] = jid
            usati.add(jid)
            nuovi.append(('pilota', d['id'], jid))

    mancano = [c for c in f1db['constructors'] if c['id'] not in mappa['team']]
    if mancano:
        team_j = scarica_jolpica('constructors', 'ConstructorTable', 'Constructors', cache('constructors'))
        per_nome = {}
        for t in team_j:
            per_nome.setdefault(norm(t['name']), []).append(t)
        usati = set(mappa['team'].values())
        for c in mancano:
            tid = TEAM_A_MANO.get(c['id'])
            if not tid:
                m = per_nome.get(norm(c['name']), [])
                tid = m[0]['constructorId'] if len(m) == 1 else None
                if not tid or tid in usati:  # stesso nome ma team diverso (ATS 1963 e ATS 1977)
                    tid = _id_di_riserva(c['id'], usati)
            mappa['team'][c['id']] = tid
            usati.add(tid)
            nuovi.append(('team', c['id'], tid))

    mancano = [c for c in f1db['circuits'] if c['id'] not in mappa['circuiti']]
    if mancano:
        circ_j = scarica_jolpica('circuits', 'CircuitTable', 'Circuits', cache('circuits'))
        for c in mancano:
            cid = CIRCUITI_A_MANO.get(c['id'])
            if not cid:
                migliore = None
                for j in circ_j:
                    la, lo = float(j['Location']['lat']), float(j['Location']['long'])
                    dist = math.hypot((la - c['latitude']) * 111,
                                      (lo - c['longitude']) * 111 * math.cos(math.radians(la)))
                    if migliore is None or dist < migliore[0]:
                        migliore = (dist, j['circuitId'])
                cid = migliore[1] if migliore and migliore[0] < 3 else None
            mappa['circuiti'][c['id']] = cid
            nuovi.append(('circuito', c['id'], cid))
    return mappa, nuovi
