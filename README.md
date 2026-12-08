# Dati di Lastcorner.net: telemetria e statistiche

Dati della sezione [Telemetria](https://lastcorner.net/telemetria), serviti da
GitHub Pages (`https://cizz-29.github.io/lastcorner-telemetria/...`):

- `index.json`: elenco di weekend e sessioni elaborati;
- `<anno>/<round>/track.json`: disegno della pista con le curve;
- `<anno>/<round>/<sessione>/laps.json` e `pace.json`: giri e passo;
- `<anno>/<round>/<sessione>/tel/<numero>.json`: telemetria dei singoli giri.

Il sito li legge da qui: l'indice e i giri della qualifica (per la frase sulla
pole) dal server, ogni mezz'ora; tutto il resto lo scarica il browser.

Storia:
- fino al 4 novembre 2026 tutto stava in `public/telemetria-data/` del
  repository lastcorner-web: ogni deploy di Vercel si portava dietro 191 MB
  di giri e lo spazio dei deploy arrivava al limite del piano gratuito. Da
  allora i file `tel/` vivono qui;
- dal 7 dicembre 2026 qui c'e' tutto: ogni sessione elaborata faceva un
  commit nel repository del sito, quindi un deploy, e ogni deploy svuotava la
  cache della CDN di Vercel (letture ISR e traffico vicini ai limiti).

Li scrive e pubblica in automatico lo script della telemetria sul PC di
Francesco (`scripts/telemetry/` nel repository del sito, cartella accanto:
`lastcorner-v2/lastcorner-telemetria`). Non modificarli a mano.

## Statistiche F1 (dal 7 dicembre 2026)

`statistiche/f1/` contiene i dati della sezione statistiche e dei widget del
sito: un file per pilota, team, stagione, gara, circuito, Gran Premio, record e
giorno dell'anno (vedi `statistiche/f1/LEGGIMI.md`). Fonte: [F1DB](https://github.com/f1db/f1db),
licenza CC BY 4.0.

Li ricalcola `motore-statistiche/` (Python, nessuna libreria esterna) con la
GitHub Action `.github/workflows/statistiche-f1.yml`: ogni tre ore controlla se
F1DB ha pubblicato una versione nuova (di solito la sera della gara); se si',
rifa' i file, li pubblica e avvisa il sito, che rifa' solo le pagine cambiate.
Prova in locale: `F1DB_ZIP=f1db-json-single.zip F1DB_VERSIONE=prova python3 motore-statistiche/aggiorna.py`.

`statistiche/circuiti-svg/` contiene le mappe dei tracciati (una per versione,
nome = id della versione in F1DB, es. `bahrain-1.svg`), copiate da
`src/assets/circuits/white` di F1DB (licenza CC BY 4.0), con due ritocchi: viewBox per farle scalare e tratto 12 invece di 20, come nel disegno approvato. Le usa il widget
"Prossimo GP" del sito. Un tracciato nuovo: copiare il suo SVG da F1DB.
