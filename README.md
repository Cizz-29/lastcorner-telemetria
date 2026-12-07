# Telemetria di Lastcorner.net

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
