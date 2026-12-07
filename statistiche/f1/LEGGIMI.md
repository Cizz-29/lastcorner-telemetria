# Statistiche F1 di Lastcorner.net

File JSON letti dalla sezione statistiche di [Lastcorner.net](https://lastcorner.net)
e dai suoi widget. Li scrive `motore-statistiche/` a ogni nuova versione di F1DB:
non modificarli a mano.

## Fonte e licenza

I dati sono rielaborati da [F1DB](https://github.com/f1db/f1db), archivio aperto
della Formula 1 dal 1950, distribuito con licenza
[Creative Commons Attribuzione 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.it).
Le rielaborazioni di Lastcorner.net (calcolo di record, posizioni, serie, eta',
nomi italiani dei Gran Premi, collegamento agli identificativi di Jolpica) sono
distribuite con la stessa licenza: si possono riutilizzare citando F1DB e
Lastcorner.net.

## Contenuto

- `indice.json`: elenchi di piloti, team, circuiti e Gran Premi, versione di F1DB;
- `piloti/<id>.json`, `team/<id>.json`: numeri di carriera, stagione per stagione,
  posizione nei record, prime e ultime volte;
- `stagioni/<anno>.json`: campioni, classifiche finali, vincitore e pole di ogni gara;
- `gare/<anno>/<round>.json`: arrivo, qualifiche, giro veloce, sprint;
- `circuiti/<id>.json`: versioni del tracciato, vincitori, record della pista;
- `gran-premi/<id>.json`: albo d'oro di ogni Gran Premio;
- `record/<tipo>.json`: classifiche di tutti i tempi (prime 100 posizioni);
- `accadde-oggi/<MM-GG>.json`: vittorie, titoli e compleanni di quel giorno.

Gli identificativi di piloti e team sono quelli di Jolpica, usati dal sito.
Ogni file (tranne l'indice) contiene in `nomi` i nomi dei piloti e dei team che cita.
I paesi sono codici ISO 3166 a due lettere. Le eta' sono in giorni.
