#!/usr/bin/env python3
"""Aggiorna le statistiche F1 quando esce una nuova versione di F1DB.

Lo lancia la GitHub Action .github/workflows/statistiche-f1.yml:
1. chiede a GitHub qual e' l'ultima release di F1DB; se e' quella gia'
   pubblicata in statistiche/f1/indice.json si ferma (e' il caso normale);
2. scarica il file JSON della release e rilancia il motore (motore.py);
3. fa il commit dei file cambiati e lo spinge: GitHub Pages li pubblica;
4. aspetta che GitHub Pages serva la versione nuova, poi altri 10 minuti
   (la CDN di Pages tiene i file in cache per 600 secondi);
5. avvisa il sito (webhook /api/revalidate), che rifa' solo le pagine
   dei file cambiati: i piloti e i team della gara, la stagione, i record...

Variabili d'ambiente:
  REVALIDATE_URL, REVALIDATE_SECRET  webhook del sito (senza, salta il punto 5)
  GITHUB_TOKEN                       per l'API di GitHub (facoltativo)
  FORZA=1                            rifa' tutto anche se la versione e' la stessa
  F1DB_ZIP, F1DB_VERSIONE            usa un file locale (prove), niente rete ne' git
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.dirname(QUI)
USCITA = os.path.join(RADICE, 'statistiche', 'f1')
PAGES = 'https://cizz-29.github.io/lastcorner-telemetria/statistiche/f1'
AGENTE = 'Lastcorner-statistiche/1.0 (+https://lastcorner.net)'

sys.path.insert(0, QUI)
import motore  # noqa: E402


def richiesta(url, accetta='application/json'):
    intestazioni = {'User-Agent': AGENTE, 'Accept': accetta}
    if os.environ.get('GITHUB_TOKEN') and 'api.github.com' in url:
        intestazioni['Authorization'] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    return urllib.request.Request(url, headers=intestazioni)


def ultima_release():
    with urllib.request.urlopen(richiesta('https://api.github.com/repos/f1db/f1db/releases/latest'), timeout=30) as r:
        rel = json.load(r)
    zip_url = next(a['browser_download_url'] for a in rel['assets'] if a['name'] == 'f1db-json-single.zip')
    return rel['tag_name'], zip_url


def versione_pubblicata():
    try:
        return json.load(open(os.path.join(USCITA, 'indice.json')))['f1db']
    except (OSError, ValueError, KeyError):
        return None


def git(*args):
    return subprocess.run(['git', '-C', RADICE, *args], check=True, capture_output=True, text=True).stdout


def solo_classifiche(f):
    """Vero se in una scheda di pilota o team e' cambiata solo la posizione nei record.

    Dopo ogni gara chi fa punti scavalca piloti del passato e sposta di un posto
    le loro posizioni: sono centinaia di file. Rifare subito quelle pagine
    costerebbe scritture in cache per un dettaglio; si aggiornano al prossimo
    deploy."""
    try:
        vecchio = json.loads(git('show', f'HEAD:{f}'))
        nuovo = json.load(open(os.path.join(RADICE, f)))
    except (subprocess.CalledProcessError, OSError, ValueError):
        return False
    for d in (vecchio, nuovo):
        d.pop('classifiche', None)
        d.pop('nomi', None)
    return vecchio == nuovo


def percorsi_del_sito(cambiati):
    """Dai file cambiati agli indirizzi delle pagine del sito da rifare."""
    out = set()
    for f in cambiati:
        parti = f.split('/')[2:]  # statistiche/f1/<tipo>/...
        if not parti or not parti[-1].endswith('.json'):
            continue
        tipo, nome = parti[0], parti[-1][:-5]
        if tipo in ('piloti', 'team') and solo_classifiche(f):
            continue
        if tipo == 'piloti':
            out.add(f'/formula-1/piloti/{nome}')
        elif tipo == 'team':
            out.add(f'/formula-1/team/{nome}')
        elif tipo == 'stagioni':
            out.add(f'/formula-1/statistiche/stagioni/{nome}')
        elif tipo == 'gare' and len(parti) == 3:
            try:
                gara = json.load(open(os.path.join(RADICE, f)))
                out.add(f"/formula-1/statistiche/stagioni/{gara['anno']}/{gara['gp']}")
            except (OSError, ValueError, KeyError):
                pass
        elif tipo == 'circuiti':
            out.add(f'/formula-1/statistiche/circuiti/{nome}')
        elif tipo == 'gran-premi':
            out.add(f'/formula-1/statistiche/gran-premi/{nome}')
        elif tipo == 'record':
            out.add(f'/formula-1/statistiche/record/{nome}')
    if out:
        out |= {'/formula-1/statistiche', '/formula-1/statistiche/piloti', '/formula-1/statistiche/team'}
    return sorted(out)


def aspetta_pages(versione, minuti=20):
    fine = time.time() + minuti * 60
    while time.time() < fine:
        try:
            url = f'{PAGES}/indice.json?v={int(time.time())}'
            with urllib.request.urlopen(richiesta(url), timeout=30) as r:
                if json.load(r).get('f1db') == versione:
                    return True
        except Exception:
            pass
        time.sleep(30)
    return False


def avvisa_sito(percorsi):
    url, segreto = os.environ.get('REVALIDATE_URL'), os.environ.get('REVALIDATE_SECRET')
    if not url or not segreto:
        print('Webhook non configurato: le pagine si aggiorneranno alla prossima rigenerazione.')
        return
    # A lotti: il sito accetta al massimo 200 percorsi per chiamata.
    for i in range(0, len(percorsi), 200):
        corpo = json.dumps({'_type': 'statistiche', 'percorsi': percorsi[i:i + 200]}).encode()
        req = urllib.request.Request(url, data=corpo, method='POST', headers={
            'Content-Type': 'application/json', 'x-lastcorner-secret': segreto, 'User-Agent': AGENTE})
        with urllib.request.urlopen(req, timeout=60) as r:
            print('Sito avvisato:', r.status, r.read()[:300].decode(errors='replace'))


def main():
    locale = os.environ.get('F1DB_ZIP')
    if locale:
        versione, dati_zip = os.environ.get('F1DB_VERSIONE', 'locale'), open(locale, 'rb').read()
    else:
        versione, zip_url = ultima_release()
        if versione == versione_pubblicata() and not os.environ.get('FORZA'):
            print(f'Nessuna novita\': F1DB {versione} e\' gia\' pubblicata.')
            return
        with urllib.request.urlopen(richiesta(zip_url, 'application/octet-stream'), timeout=120) as r:
            dati_zip = r.read()
    print(f'F1DB {versione}: calcolo delle statistiche')

    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(io.BytesIO(dati_zip)) as z:
            z.extract('f1db.json', tmp)
        nuova = os.path.join(tmp, 'uscita')
        motore.main(os.path.join(tmp, 'f1db.json'), nuova, versione, os.path.join(QUI, 'mappa-id.json'))
        shutil.copy(os.path.join(QUI, 'LEGGIMI-DATI.md'), os.path.join(nuova, 'LEGGIMI.md'))
        if os.path.exists(USCITA):
            shutil.rmtree(USCITA)
        shutil.copytree(nuova, USCITA)

    if locale:
        print('Prova locale: niente commit, niente webhook.')
        return
    git('add', '-A', 'statistiche/f1', 'motore-statistiche/mappa-id.json')
    cambiati = file_cambiati_staged()
    if not cambiati and not git('diff', '--cached', '--name-only'):
        print('Nessun file cambiato.')
        return
    percorsi = percorsi_del_sito(cambiati)
    print(f'{len(cambiati)} file cambiati, {len(percorsi)} pagine del sito da rifare')
    git('-c', 'user.name=statistiche-bot', '-c', 'user.email=statistiche-bot@users.noreply.github.com',
        'commit', '-q', '-m', f'Statistiche F1: F1DB {versione}')
    for tentativo in range(3):
        try:
            git('pull', '--rebase', '-q', 'origin', 'main')
            git('push', '-q', 'origin', 'HEAD:main')
            break
        except subprocess.CalledProcessError:
            if tentativo == 2:
                raise
            time.sleep(10)
    if not percorsi:
        return
    if aspetta_pages(versione):
        print('GitHub Pages aggiornato; attesa della cache (10 minuti)')
        time.sleep(600)
        avvisa_sito(percorsi)
    else:
        print('GitHub Pages non ha pubblicato in tempo: sito non avvisato.')
        sys.exit(1)


def file_cambiati_staged():
    righe = git('diff', '--cached', '--name-only', '--', 'statistiche/f1').splitlines()
    return [r.strip() for r in righe]


if __name__ == '__main__':
    main()
