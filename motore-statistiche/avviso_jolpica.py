"""Avvisa il sito che Jolpica ha (probabilmente) i risultati di una gara.

Gira con la GitHub Action jolpica.yml negli orari in cui Jolpica pubblica i
risultati. Se c'e' stata una gara o una sprint negli ultimi due giorni,
chiama /api/revalidate del sito con {"_type": "jolpica"}: il sito rifa' le
pagine che leggono Jolpica (classifica, calendario, schede, widget) alla
visita successiva. Senza gare recenti non fa niente, cosi' fuori stagione
non tocca la cache del sito.

Sostituisce il vecchio statistiche-bot di lastcorner-web, che dopo ogni gara
faceva un commit (cioe' un deploy intero) per lo stesso scopo.

Variabili: REVALIDATE_URL, REVALIDATE_SECRET (la chiave delle statistiche),
FORZA=1 per avvisare comunque.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

JOLPICA = "https://api.jolpi.ca/ergast/f1/current.json"
GIORNI = 2


def date_del_weekend(gara):
    date = [gara.get("date")]
    for sessione in ("Sprint", "SprintQualifying", "Qualifying"):
        if isinstance(gara.get(sessione), dict):
            date.append(gara[sessione].get("date"))
    return [dt.date.fromisoformat(d) for d in date if d]


def gara_recente(oggi):
    req = urllib.request.Request(JOLPICA, headers={"User-Agent": "lastcorner.net (+https://lastcorner.net)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        gare = json.load(r)["MRData"]["RaceTable"]["Races"]
    for gara in gare:
        if any(0 <= (oggi - d).days <= GIORNI for d in date_del_weekend(gara)):
            return gara
    return None


def avvisa():
    url, chiave = os.environ.get("REVALIDATE_URL"), os.environ.get("REVALIDATE_SECRET")
    if not url or not chiave:
        print("REVALIDATE_URL o REVALIDATE_SECRET mancanti: nessun avviso.")
        return 1
    req = urllib.request.Request(
        url,
        data=json.dumps({"_type": "jolpica"}).encode(),
        headers={"content-type": "application/json", "x-lastcorner-secret": chiave},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Sito avvisato:", r.status, r.read().decode()[:200])
    return 0


def main():
    oggi = dt.datetime.now(dt.timezone.utc).date()
    if os.environ.get("FORZA") == "1":
        print("Avviso forzato.")
        return avvisa()
    gara = gara_recente(oggi)
    if not gara:
        print("Nessuna gara negli ultimi", GIORNI, "giorni: niente da fare.")
        return 0
    print("Weekend recente:", gara.get("season"), gara.get("round"), gara.get("raceName"))
    return avvisa()


if __name__ == "__main__":
    sys.exit(main())
