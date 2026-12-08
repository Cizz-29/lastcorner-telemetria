#!/usr/bin/env python3
"""Motore delle statistiche F1 di Lastcorner.

Legge l'archivio F1DB (f1db.json della release "json-single", licenza CC BY 4.0)
e scrive i file che il sito e i widget leggono da GitHub Pages:

  indice.json                    elenchi di piloti, team, circuiti e Gran Premi
  piloti/<id>.json               numeri di ogni pilota
  team/<id>.json                 numeri di ogni team
  stagioni/<anno>.json           classifiche e gare di una stagione
  gare/<anno>/<round>.json       una gara: arrivo, griglia, qualifiche, giro veloce
  circuiti/<id>.json             un circuito: versioni, vincitori, record della pista
  gran-premi/<indirizzo>.json    albo d'oro di un Gran Premio
  record/<tipo>.json             classifiche di tutti i tempi
  accadde-oggi/<MM-GG>.json      vittorie, titoli e compleanni di quel giorno

Gli ID di piloti e team sono quelli di Jolpica, usati dal sito (vedi mappa_id.py).
I paesi sono codici ISO a due lettere: il sito li traduce in italiano.

Uso: python3 motore.py <f1db.json> <cartella di uscita> [versione F1DB] [mappa-id.json]
"""
import collections
import datetime
import json
import os
import shutil
import sys

from mappa_id import aggiorna_mappa
from nomi import gp_it

NON_PARTITO = {'DNQ', 'DNPQ', 'DNP', 'DNS'}
NOMI_TEAM = {'sauber': 'Sauber', 'rb': 'Racing Bulls'}  # team che uniscono due voci F1DB
QUANTI_NEI_RECORD = 100


# Nomi e paesi di piloti e team, copiati in ogni file per gli id che cita:
# piloti = nome completo, brevi = "L. Hamilton" (tabelle), paesi = nazionalita'
# del pilota, paesiTeam = paese del team (codici ISO a due lettere).
NOMI = {'piloti': {}, 'team': {}, 'brevi': {}, 'paesi': {}, 'paesiTeam': {}}
RECORD = []  # [tipo, titolo] di ogni classifica scritta, per l'indice


def _stringhe(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _stringhe(v)
    elif isinstance(x, list):
        for v in x:
            yield from _stringhe(v)


def scrivi(base, percorso, dati):
    """Scrive un file JSON compatto. Tranne l'indice, ogni file porta con se' i nomi
    dei piloti e dei team che cita ("nomi"), cosi' un widget non deve scaricare altro."""
    if percorso.startswith('record/'):
        RECORD.append([dati.get('tipo'), dati.get('titolo')])
    if percorso != 'indice.json':
        visti = set(_stringhe(dati))
        dati['nomi'] = {k: {i: n for i, n in NOMI[k].items() if i in visti} for k in NOMI}
    pieno = os.path.join(base, percorso)
    os.makedirs(os.path.dirname(pieno), exist_ok=True)
    with open(pieno, 'w', encoding='utf-8') as f:
        json.dump(dati, f, ensure_ascii=False, separators=(',', ':'))


def giorni(da, a):
    return (datetime.date.fromisoformat(a) - datetime.date.fromisoformat(da)).days


def eta(nascita, giorno):
    """Eta' esatta come si dice: [anni compiuti, giorni dall'ultimo compleanno]."""
    n, g = datetime.date.fromisoformat(nascita), datetime.date.fromisoformat(giorno)
    anni = g.year - n.year - ((g.month, g.day) < (n.month, n.day))
    try:
        compleanno = n.replace(year=n.year + anni)
    except ValueError:  # nato il 29 febbraio
        compleanno = datetime.date(n.year + anni, 3, 1)
    return [anni, (g - compleanno).days]


def posti(valori):
    """Classifica con i pari merito: [(id, valore)] ordinati -> {id: posizione}."""
    out, prec, pos = {}, None, 0
    for i, (k, v) in enumerate(valori):
        if v != prec:
            pos, prec = i + 1, v
        out[k] = pos
    return out


def partito(r):
    return r['positionText'] not in NON_PARTITO and not (r['positionText'] == 'EX' and not r.get('laps'))


def main(file_f1db, uscita, versione='', file_mappa='mappa-id.json'):
    f1db = json.load(open(file_f1db, encoding='utf-8'))
    for g in f1db['races']:  # F1DB mette null dove una sessione non c'e'
        for k in ('raceResults', 'startingGridPositions', 'fastestLaps', 'pitStops', 'qualifyingResults',
                  'sprintRaceResults', 'driverOfTheDayResults', 'driverStandings', 'constructorStandings'):
            g[k] = g.get(k) or []
    for s in f1db['seasons']:
        for k in ('drivers', 'constructors', 'driverStandings', 'constructorStandings'):
            s[k] = s.get(k) or []
    mappa_vecchia = json.load(open(file_mappa)) if os.path.exists(file_mappa) else {}
    mappa, nuovi = aggiorna_mappa(f1db, mappa_vecchia, os.environ.get('CACHE_JOLPICA'))
    if nuovi:
        with open(file_mappa, 'w') as f:
            json.dump(mappa, f, ensure_ascii=False, indent=1, sort_keys=True)
        for n in nuovi:
            print('ID nuovo:', *n)
    P, T, C = mappa['piloti'], mappa['team'], mappa['circuiti']

    paese = {c['id']: c['alpha2Code'] or c['id'] for c in f1db['countries']}
    piloti = {d['id']: d for d in f1db['drivers']}
    costruttori = {c['id']: c for c in f1db['constructors']}
    circuiti = {c['id']: c for c in f1db['circuits']}
    gare = sorted((r for r in f1db['races'] if r['raceResults']), key=lambda r: (r['year'], r['round']))
    stagioni = {s['year']: s for s in f1db['seasons']}
    ultimo_anno = gare[-1]['year']

    def rif(g):
        """Riferimento a una gara: [anno, round, indirizzo del GP, nome del GP, data]."""
        slug, _, completo = gp_it(g['grandPrixId'])
        return [g['year'], g['round'], slug, completo, g['date']]

    # --- Un giro su tutte le gare: prime e ultime volte, team per stagione, eta', serie
    prime = collections.defaultdict(dict)
    ultime = collections.defaultdict(dict)
    team_anno = collections.defaultdict(lambda: collections.defaultdict(list))   # pilota -> anno -> team
    piloti_team_anno = collections.defaultdict(lambda: collections.defaultdict(list))  # team -> anno -> piloti
    prime_team, ultime_team = collections.defaultdict(dict), collections.defaultdict(dict)
    vittorie_eta = []      # (giorni, pilota, gara)
    esordi_eta = []
    serie = collections.defaultdict(lambda: [0, None])  # pilota -> [lunghezza, inizio]
    serie_migliori = {}    # pilota -> (lunghezza, inizio, fine)
    giorno_vittorie = collections.defaultdict(list)
    giorno_titoli = collections.defaultdict(list)
    vittorie_gp = collections.defaultdict(lambda: collections.Counter())  # gp -> pilota -> n
    vittorie_gp_team = collections.defaultdict(lambda: collections.Counter())
    vittorie_circ = collections.defaultdict(lambda: collections.Counter())
    vittorie_circ_team = collections.defaultdict(lambda: collections.Counter())
    edizioni_gp = collections.defaultdict(list)
    edizioni_circ = collections.defaultdict(list)
    giri_record = {}  # versione del tracciato -> (millisecondi, tempo, pilota, anno)

    def segna(diz, chi, cosa, g, prima=True):
        if prima:
            diz[chi].setdefault(cosa, rif(g))
        else:
            diz[chi][cosa] = rif(g)

    for g in gare:
        vincitore = vincitore_team = pole = None
        visti = set()
        for r in g['raceResults']:
            d, c = r['driverId'], r['constructorId']
            if T[c] not in team_anno[d][g['year']]:
                team_anno[d][g['year']].append(T[c])
            if d not in piloti_team_anno[T[c]][g['year']]:
                piloti_team_anno[T[c]][g['year']].append(d)
            if not partito(r):
                continue
            if 'gp' not in prime[d] and piloti[d].get('dateOfBirth'):
                esordi_eta.append((giorni(piloti[d]['dateOfBirth'], g['date']), d, g))
            segna(prime, d, 'gp', g)
            segna(ultime, d, 'gp', g, False)
            pos = r['positionNumber']
            if pos and pos <= 3:
                segna(prime, d, 'podio', g)
                segna(ultime, d, 'podio', g, False)
            if r.get('polePosition'):
                segna(prime, d, 'pole', g)
                segna(ultime, d, 'pole', g, False)
                pole = d
            if pos == 1:
                segna(prime, d, 'vittoria', g)
                segna(ultime, d, 'vittoria', g, False)
                segna(prime_team, T[c], 'vittoria', g)
                segna(ultime_team, T[c], 'vittoria', g, False)
                if piloti[d].get('dateOfBirth'):
                    vittorie_eta.append((giorni(piloti[d]['dateOfBirth'], g['date']), d, g))
                if not vincitore:
                    vincitore, vincitore_team = d, T[c]
            # serie di vittorie consecutive fra le gare disputate (la 500 Miglia non conta)
            if g['grandPrixId'] != 'indianapolis' and d not in visti:
                visti.add(d)
                s = serie[d]
                if pos == 1:
                    s[0] += 1
                    s[1] = s[1] or rif(g)
                    if s[0] > serie_migliori.get(d, (0,))[0]:
                        serie_migliori[d] = (s[0], s[1], rif(g))
                else:
                    serie[d] = [0, None]
            segna(prime_team, T[c], 'gp', g)
            segna(ultime_team, T[c], 'gp', g, False)
        mmgg = g['date'][5:]
        slug = gp_it(g['grandPrixId'])[0]
        if vincitore:
            giorno_vittorie[mmgg].append([g['year'], slug, gp_it(g['grandPrixId'])[2], P[vincitore], vincitore_team])
            vittorie_gp[slug][vincitore] += 1
            vittorie_gp_team[slug][vincitore_team] += 1
            vittorie_circ[g['circuitId']][vincitore] += 1
            vittorie_circ_team[g['circuitId']][vincitore_team] += 1
        pole = pole or next((x['driverId'] for x in g['startingGridPositions'] if x['positionNumber'] == 1), None)
        edizioni_gp[slug].append([g['year'], g['round'], g['circuitId'], P.get(vincitore), vincitore_team])
        edizioni_circ[g['circuitId']].append([g['year'], g['round'], slug, P.get(vincitore), vincitore_team, P.get(pole)])
        veloce = next((x for x in g['fastestLaps'] if x['positionNumber'] == 1), None)
        if veloce and veloce.get('timeMillis'):
            att = giri_record.get(g['circuitLayoutId'])
            if not att or veloce['timeMillis'] < att[0]:
                giri_record[g['circuitLayoutId']] = (veloce['timeMillis'], veloce['time'], P[veloce['driverId']], g['year'])
        if g.get('driversChampionshipDecider'):
            campione = next((x['driverId'] for x in stagioni[g['year']]['driverStandings'] if x.get('championshipWon')), None)
            if campione:
                giorno_titoli[mmgg].append([g['year'], P[campione]])

    # --- Titoli e numeri per stagione
    titoli = collections.defaultdict(list)
    titoli_team = collections.defaultdict(list)
    titoli_piloti_team = collections.defaultdict(list)  # team -> anni in cui un suo pilota e' campione
    for anno, s in sorted(stagioni.items()):
        for x in s['driverStandings']:
            if x.get('championshipWon'):
                titoli[x['driverId']].append(anno)
                squadre = team_anno[x['driverId']][anno]
                if squadre:
                    titoli_piloti_team[squadre[-1]].append(anno)
        for x in s['constructorStandings']:
            if x.get('championshipWon'):
                titoli_team[T[x['constructorId']]].append(anno)

    attivi = {d for d, anni in team_anno.items() if ultimo_anno in anni}

    # Nomi da mostrare. Team: per due voci F1DB unite vale il nome piu' recente, salvo eccezioni.
    anni_voce = collections.defaultdict(set)  # voce F1DB -> anni in cui ha corso
    for anno, s in stagioni.items():
        for x in s['constructors']:
            if x['totalRaceEntries']:
                anni_voce[x['constructorId']].add(anno)
    per_team = collections.defaultdict(list)
    for c in costruttori.values():
        per_team[T[c['id']]].append(c)
    for tid in per_team:
        per_team[tid].sort(key=lambda c: max(anni_voce[c['id']], default=0))
    for d in piloti.values():
        jid = P[d['id']]
        NOMI['piloti'][jid] = f"{d['firstName']} {d['lastName']}"
        iniziali = ' '.join(f'{x[0]}.' for x in d['firstName'].replace('-', ' ').split() if x)
        NOMI['brevi'][jid] = f"{iniziali} {d['lastName']}".strip()
        NOMI['paesi'][jid] = paese.get(d['nationalityCountryId'])
    for tid, voci in per_team.items():
        NOMI['team'][tid] = NOMI_TEAM.get(tid, voci[-1]['name'])
        NOMI['paesiTeam'][tid] = paese.get(voci[-1]['countryId'])

    # --- Piloti
    carriera = {}
    for d in piloti.values():
        if not team_anno.get(d['id']):
            continue
        carriera[d['id']] = {
            'iscrizioni': d['totalRaceEntries'], 'partenze': d['totalRaceStarts'],
            'vittorie': d['totalRaceWins'], 'podi': d['totalPodiums'], 'pole': d['totalPolePositions'],
            'giriVeloci': d['totalFastestLaps'], 'punti': d['totalChampionshipPoints'],
            'titoli': titoli.get(d['id'], []), 'grandChelem': d['totalGrandSlams'],
            'pilotaDelGiorno': d['totalDriverOfTheDay'], 'sprintPartenze': d['totalSprintRaceStarts'],
            'sprintVittorie': d['totalSprintRaceWins'], 'giri': d['totalRaceLaps'],
            'migliorRisultato': d['bestRaceResult'], 'migliorPartenza': d['bestStartingGridPosition'],
            'migliorMondiale': d['bestChampionshipPosition'],
        }
    misure = {'vittorie': 'vittorie', 'pole': 'pole', 'podi': 'podi', 'punti': 'punti',
              'partenze': 'partenze', 'giriVeloci': 'giriVeloci', 'grandChelem': 'grandChelem'}
    posizioni = {}
    for nome, campo in misure.items():
        ordinati = sorted(((k, v[campo]) for k, v in carriera.items() if v[campo]), key=lambda x: -x[1])
        posizioni[nome] = posti(ordinati)
    ordinati = sorted(((k, len(v['titoli'])) for k, v in carriera.items() if v['titoli']), key=lambda x: -x[1])
    posizioni['titoli'] = posti(ordinati)

    righe_stagione = collections.defaultdict(list)
    for anno, s in sorted(stagioni.items()):
        punti_mondiale = {x['driverId']: x['points'] for x in s['driverStandings']}
        for x in s['drivers']:
            if not x['totalRaceEntries']:  # solo prove libere del venerdi'
                continue
            righe_stagione[x['driverId']].append([
                anno, team_anno[x['driverId']].get(anno, []), x['positionText'],
                punti_mondiale.get(x['driverId'], x['totalPoints']), x['totalRaceStarts'], x['totalRaceWins'],
                x['totalPodiums'], x['totalPolePositions'], x['totalFastestLaps'],
            ])

    indice_piloti = []
    for fid, car in carriera.items():
        d = piloti[fid]
        jid = P[fid]
        anni = sorted(team_anno[fid])
        scrivi(uscita, f'piloti/{jid}.json', {
            'id': jid, 'f1db': fid, 'nome': d['firstName'], 'cognome': d['lastName'],
            'nomeCompleto': d['fullName'], 'sigla': d['abbreviation'], 'numero': d['permanentNumber'],
            'nascita': d['dateOfBirth'], 'morte': d['dateOfDeath'], 'luogoNascita': d['placeOfBirth'],
            'paeseNascita': paese.get(d['countryOfBirthCountryId']),
            'nazionalita': paese.get(d['nationalityCountryId']),
            'secondaNazionalita': paese.get(d['secondNationalityCountryId']),
            'attivo': fid in attivi, 'carriera': car,
            'classifiche': {k: v[fid] for k, v in posizioni.items() if fid in v},
            'stagioni': [r for r in righe_stagione[fid]],
            'prime': prime.get(fid, {}), 'ultime': ultime.get(fid, {}),
        })
        indice_piloti.append([jid, d['firstName'], d['lastName'], paese.get(d['nationalityCountryId']),
                              anni[0], anni[-1], car['partenze'], car['vittorie'], len(car['titoli'])])

    # --- Team (Jolpica a volte unisce due voci di F1DB: si sommano)
    righe_team = collections.defaultdict(dict)
    for anno, s in sorted(stagioni.items()):
        punti_mondiale = {T[x['constructorId']]: x['points'] for x in s['constructorStandings']}
        for x in s['constructors']:
            if not x['totalRaceEntries']:
                continue
            tid = T[x['constructorId']]
            r = righe_team[tid].get(anno)
            if r is None:
                righe_team[tid][anno] = [anno, x['positionText'], punti_mondiale.get(tid, x['totalPoints']),
                                         x['totalRaceStarts'], x['totalRaceWins'], x['totalPodiums'],
                                         x['totalPolePositions'], x['total1And2Finishes'],
                                         [P[p] for p in piloti_team_anno[tid].get(anno, [])]]
            else:  # due voci F1DB nello stesso anno: si sommano i conteggi
                for i in (3, 4, 5, 6, 7):
                    r[i] += x[[None, None, None, 'totalRaceStarts', 'totalRaceWins', 'totalPodiums',
                               'totalPolePositions', 'total1And2Finishes'][i]]
    numeri_team = {}
    for tid, voci in per_team.items():
        if not righe_team.get(tid):
            continue
        somma = lambda campo: sum(c[campo] or 0 for c in voci)
        numeri_team[tid] = {
            'iscrizioni': somma('totalRaceEntries'), 'partenze': somma('totalRaceStarts'),
            'vittorie': somma('totalRaceWins'), 'podi': somma('totalPodiums'),
            'pole': somma('totalPolePositions'), 'giriVeloci': somma('totalFastestLaps'),
            'doppiette': somma('total1And2Finishes'), 'punti': somma('totalChampionshipPoints'),
            'titoli': titoli_team.get(tid, []), 'titoliPiloti': titoli_piloti_team.get(tid, []),
        }
    pos_team = {}
    for campo in ('vittorie', 'pole', 'podi', 'partenze', 'doppiette', 'punti'):
        pos_team[campo] = posti(sorted(((k, v[campo]) for k, v in numeri_team.items() if v[campo]), key=lambda x: -x[1]))
    pos_team['titoli'] = posti(sorted(((k, len(v['titoli'])) for k, v in numeri_team.items() if v['titoli']), key=lambda x: -x[1]))

    indice_team = []
    for tid, num in numeri_team.items():
        voci = per_team[tid]
        anni = sorted(righe_team[tid])
        nome = NOMI['team'][tid]
        scrivi(uscita, f'team/{tid}.json', {
            'id': tid, 'f1db': [c['id'] for c in voci], 'nome': nome, 'nomeCompleto': voci[-1]['fullName'],
            'paese': paese.get(voci[-1]['countryId']), 'attivo': ultimo_anno in righe_team[tid],
            'carriera': num, 'classifiche': {k: v[tid] for k, v in pos_team.items() if tid in v},
            'stagioni': [righe_team[tid][a] for a in anni],
            'prime': prime_team.get(tid, {}), 'ultime': ultime_team.get(tid, {}),
        })
        indice_team.append([tid, nome, paese.get(voci[-1]['countryId']), anni[0], anni[-1],
                            num['partenze'], num['vittorie'], len(num['titoli'])])

    # --- Stagioni e gare
    paese_gp = {g['id']: paese.get(g['countryId']) for g in f1db['grandsPrix']}
    indice_stagioni = []
    for anno, s in sorted(stagioni.items()):
        righe = []
        team_pilota = {}  # ultimo team con cui ha corso in quella stagione (colore della banda)
        for g in (x for x in gare if x['year'] == anno):
            for r in g['raceResults']:
                team_pilota[r['driverId']] = T[r['constructorId']]
            slug, breve, _ = gp_it(g['grandPrixId'])
            vinc = next((r for r in g['raceResults'] if r['positionNumber'] == 1), None)
            pole = next((r['driverId'] for r in g['raceResults'] if r.get('polePosition')), None)
            veloce = next((x['driverId'] for x in g['fastestLaps'] if x['positionNumber'] == 1), None)
            righe.append([g['round'], slug, breve, g['circuitId'], g['date'],
                          P[vinc['driverId']] if vinc else None, T[vinc['constructorId']] if vinc else None,
                          P.get(pole), P.get(veloce), paese_gp.get(g['grandPrixId'])])
            scrivi(uscita, f"gare/{anno}/{g['round']}.json", scheda_gara(g, P, T))
        campione = next((P[x['driverId']] for x in s['driverStandings'] if x.get('championshipWon')), None)
        campione_team = next((T[x['constructorId']] for x in s['constructorStandings'] if x.get('championshipWon')), None)
        vittorie = {x['driverId']: x['totalRaceWins'] for x in s['drivers']}
        scrivi(uscita, f'stagioni/{anno}.json', {
            'anno': anno, 'campione': campione, 'campioneTeam': campione_team, 'gare': righe,
            'piloti': [[x['positionText'], P[x['driverId']], x['points'], vittorie.get(x['driverId'], 0),
                        team_pilota.get(x['driverId'])]
                       for x in s['driverStandings']],
            'team': [[x['positionText'], T[x['constructorId']], x['points']] for x in s['constructorStandings']],
        })
        if righe:
            campione_f1db = next((x['driverId'] for x in s['driverStandings'] if x.get('championshipWon')), None)
            indice_stagioni.append([anno, campione, team_pilota.get(campione_f1db), campione_team, len(righe)])

    # --- Circuiti
    indice_circuiti = []
    for cid, c in circuiti.items():
        edizioni = edizioni_circ.get(cid, [])
        if not edizioni:
            continue
        anni_versione = collections.defaultdict(list)
        for g in gare:
            if g['circuitId'] == cid:
                anni_versione[g['circuitLayoutId']].append(g['year'])
        attuale = next(g['circuitLayoutId'] for g in reversed(gare) if g['circuitId'] == cid)
        rec = giri_record.get(attuale)
        scrivi(uscita, f'circuiti/{cid}.json', {
            'id': cid, 'jolpica': C.get(cid), 'nome': c['name'], 'nomeCompleto': c['fullName'],
            'luogo': c['placeName'], 'paese': paese.get(c['countryId']), 'tipo': c['type'],
            'direzione': c['direction'], 'lunghezza': c['length'], 'curve': c['turns'],
            'lat': c['latitude'], 'lon': c['longitude'],
            'versioni': [{'id': l['id'], 'lunghezza': l['length'], 'curve': l['turns'],
                          'anni': sorted(set(anni_versione.get(l['id'], [])))} for l in c['layouts']],
            'versioneAttuale': attuale, 'gare': edizioni,
            'piuVittorie': {'piloti': [[P[k], n] for k, n in vittorie_circ[cid].most_common(5)],
                            'team': [[k, n] for k, n in vittorie_circ_team[cid].most_common(5)]},
            'recordGiro': {'tempo': rec[1], 'pilota': rec[2], 'anno': rec[3]} if rec else None,
        })
        indice_circuiti.append([cid, c['name'], c['placeName'], paese.get(c['countryId']), len(edizioni), C.get(cid)])

    # --- Gran Premi (albo d'oro)
    indice_gp = []
    per_slug = {gp_it(g['id'])[0]: g for g in f1db['grandsPrix']}
    for slug, edizioni in edizioni_gp.items():
        g = per_slug[slug]
        _, breve, completo = gp_it(g['id'])
        scrivi(uscita, f'gran-premi/{slug}.json', {
            'id': slug, 'f1db': g['id'], 'nome': completo, 'nomeBreve': breve, 'edizioni': edizioni,
            'piuVittorie': {'piloti': [[P[k], n] for k, n in vittorie_gp[slug].most_common(5)],
                            'team': [[k, n] for k, n in vittorie_gp_team[slug].most_common(5)]},
        })
        indice_gp.append([slug, completo, len(edizioni), g['id']])

    # --- Record di tutti i tempi
    def record_piloti(nome, titolo, valori):
        ordinati = sorted(valori, key=lambda x: -x[1])[:QUANTI_NEI_RECORD]
        pos = posti(ordinati)
        scrivi(uscita, f'record/{nome}.json', {'tipo': nome, 'titolo': titolo,
               'righe': [[pos[k], P[k], v, k in attivi] for k, v in ordinati]})

    for campo, nome, titolo in (
        ('vittorie', 'vittorie', 'Vittorie'), ('pole', 'pole', 'Pole position'), ('podi', 'podi', 'Podi'),
        ('punti', 'punti', 'Punti nel mondiale'), ('partenze', 'gp-disputati', 'GP disputati'),
        ('giriVeloci', 'giri-veloci', 'Giri veloci'), ('grandChelem', 'grand-chelem', 'Grand Chelem'),
    ):
        record_piloti(nome, titolo, [(k, v[campo]) for k, v in carriera.items() if v[campo]])
    record_piloti('titoli', 'Titoli mondiali', [(k, len(v['titoli'])) for k, v in carriera.items() if v['titoli']])

    serie_ord = sorted(serie_migliori.items(), key=lambda x: -x[1][0])
    serie_ord = [x for x in serie_ord if x[1][0] >= 2][:QUANTI_NEI_RECORD]
    pos = posti([(k, v[0]) for k, v in serie_ord])
    scrivi(uscita, 'record/vittorie-consecutive.json', {'tipo': 'vittorie-consecutive', 'titolo': 'Vittorie consecutive',
           'righe': [[pos[k], P[k], v[0], k in attivi, v[1], v[2]] for k, v in serie_ord]})

    def record_eta(nome, titolo, elenco, piu_giovani):
        migliore = {}
        for gg, d, g in elenco:
            if d not in migliore or (gg < migliore[d][0] if piu_giovani else gg > migliore[d][0]):
                migliore[d] = (gg, g)
        ordinati = sorted(migliore.items(), key=lambda x: x[1][0] if piu_giovani else -x[1][0])[:QUANTI_NEI_RECORD]
        scrivi(uscita, f'record/{nome}.json', {'tipo': nome, 'titolo': titolo, 'unita': 'giorni',
               'righe': [[i + 1, P[k], v[0], k in attivi, rif(v[1]), eta(piloti[k]['dateOfBirth'], v[1]['date'])]
                         for i, (k, v) in enumerate(ordinati)]})

    record_eta('piu-giovani-vincitori', 'I vincitori più giovani', vittorie_eta, True)
    record_eta('piu-anziani-vincitori', 'I vincitori più anziani', vittorie_eta, False)
    record_eta('piu-giovani-esordienti', 'Gli esordienti più giovani', esordi_eta, True)

    attivi_team = {t for t, r in righe_team.items() if ultimo_anno in r}
    for campo, nome, titolo in (
        ('vittorie', 'team-vittorie', 'Vittorie dei team'), ('pole', 'team-pole', 'Pole position dei team'),
        ('doppiette', 'team-doppiette', 'Doppiette dei team'), ('partenze', 'team-gp', 'GP disputati dai team'),
    ):
        ordinati = sorted(((k, v[campo]) for k, v in numeri_team.items() if v[campo]), key=lambda x: -x[1])[:QUANTI_NEI_RECORD]
        pos = posti(ordinati)
        scrivi(uscita, f'record/{nome}.json', {'tipo': nome, 'titolo': titolo,
               'righe': [[pos[k], k, v, k in attivi_team] for k, v in ordinati]})
    ordinati = sorted(((k, len(v['titoli'])) for k, v in numeri_team.items() if v['titoli']), key=lambda x: -x[1])
    pos = posti(ordinati)
    scrivi(uscita, 'record/team-titoli.json', {'tipo': 'team-titoli', 'titolo': 'Titoli costruttori',
           'righe': [[pos[k], k, v, k in attivi_team] for k, v in ordinati]})

    # --- Accadde oggi
    nati = collections.defaultdict(list)
    for fid, car in carriera.items():
        dob = piloti[fid]['dateOfBirth']
        if car['partenze'] and dob:
            nati[dob[5:]].append([int(dob[:4]), P[fid]])
    for giorno in sorted(set(giorno_vittorie) | set(giorno_titoli) | set(nati)):
        scrivi(uscita, f'accadde-oggi/{giorno}.json', {
            'vittorie': sorted(giorno_vittorie.get(giorno, []), reverse=True),
            'titoli': sorted(giorno_titoli.get(giorno, []), reverse=True),
            'nati': sorted(nati.get(giorno, []), reverse=True),
        })

    ultima = gare[-1]
    scrivi(uscita, 'indice.json', {
        'aggiornato': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'f1db': versione, 'fonte': 'F1DB (github.com/f1db/f1db), licenza CC BY 4.0',
        'ultimaGara': [ultima['year'], ultima['round'], gp_it(ultima['grandPrixId'])[0]],
        'piloti': sorted(indice_piloti, key=lambda x: (x[2], x[1])),
        'team': sorted(indice_team, key=lambda x: x[1]),
        'circuiti': sorted(indice_circuiti, key=lambda x: x[1]),
        'granPremi': sorted(indice_gp, key=lambda x: x[1]),
        # [anno, campione piloti, il suo team, campione costruttori, gare], dal piu' recente
        'stagioni': sorted(indice_stagioni, reverse=True),
        'record': sorted(RECORD, key=lambda x: x[0]),
    })
    return mappa


def scheda_gara(g, P, T):
    slug, breve, completo = gp_it(g['grandPrixId'])

    def distacco(r):
        if r['positionNumber'] == 1:
            return r['time']
        if r.get('gap'):
            return r['gap']
        if r.get('gapLaps'):
            return f"+{r['gapLaps']} {'giro' if r['gapLaps'] == 1 else 'giri'}"
        return None

    def migliore(q):
        return q.get('time') or q.get('q3') or q.get('q2') or q.get('q1')

    veloce = next((x for x in g['fastestLaps'] if x['positionNumber'] == 1), None)
    soste = collections.Counter(x['driverId'] for x in g['pitStops'])
    return {
        'anno': g['year'], 'round': g['round'], 'gp': slug, 'nome': completo, 'nomeBreve': breve,
        'ufficiale': g['officialName'], 'data': g['date'], 'circuito': g['circuitId'],
        'versione': g['circuitLayoutId'], 'giri': g['laps'], 'distanza': g['distance'],
        'arrivo': [[r['positionText'], r['driverNumber'], P[r['driverId']], T[r['constructorId']], r['laps'],
                    distacco(r), r['points'], r['gridPositionText'], r['reasonRetired'],
                    soste.get(r['driverId']) or None] for r in g['raceResults']],
        'pole': next((P[r['driverId']] for r in g['raceResults'] if r.get('polePosition')), None),
        'giroVeloce': [P[veloce['driverId']], veloce['lap'], veloce['time']] if veloce else None,
        'pilotaDelGiorno': next((P[x['driverId']] for x in g['driverOfTheDayResults'] if x['positionNumber'] == 1), None),
        'qualifiche': [[q['positionText'], P[q['driverId']], T[q['constructorId']], migliore(q)]
                       for q in g['qualifyingResults']],
        'sprint': [[r['positionText'], P[r['driverId']], T[r['constructorId']], r.get('points')]
                   for r in g['sprintRaceResults']] or None,
        'decisivaPiloti': g.get('driversChampionshipDecider') or False,
    }


if __name__ == '__main__':
    file_f1db, uscita = sys.argv[1], sys.argv[2]
    versione = sys.argv[3] if len(sys.argv) > 3 else ''
    file_mappa = sys.argv[4] if len(sys.argv) > 4 else 'mappa-id.json'
    if os.path.exists(uscita):
        shutil.rmtree(uscita)
    main(file_f1db, uscita, versione, file_mappa)
