# Notizen für Modellformulierung Layoutplanung

## Parameter

### Grundstruktur Halle

- Gegeben durch Grundriss von Halle 2 / Halle 4
- Halle näherungsweise rechteckig
- Feste Körper im Raum: Rettungstunnel

### Stände

- Stände rechteckig
- Mindestgröße für Stand 9qm (3m \* 3m)
- Standhöhenbegrenzung: Standardhöhe 3.5m; Höhen gegeben in Skizzen
  - Mögliche Ausreißer, wo auf Höhe geachtet werden muss
- Standgrößen: kleineren Anbieter 9-50 qm, große Aussteller > 50 qm, Siemens zum Beispiel 500
- Standpreis: 293 EUR pro Quadratmeter

### Gänge

- Mindestgangbreite 3 m
- Abweichungen nach oben möglich
- Hauptgänge 4.50 m
- (Möglichst) Geradlinig

## Realisierungsideen

- Mehrstufige Modellierung
- Erst große Flächen platzieren, dann kleinere (Ordnung nach Standgröße)

### Für Objective Function

- Maximale Flächenanzahl vermieten
- Für jeden Aussteller möglichst gute Fläche finden -> Platz unkritisch, alle passen rein

### Faustregeln - Beachtung bei Optimierung

- First come first served bei Platzvergabe
- 9 qm meistens nur Reihe
- 20 qm Eckstein möglich
- Ein Aussteller kann in mehreren getrennten Blöcke sein: Bsp. Indonesien 3000 qm mit einzelnen Flächen
- Kulanzregelung bei Abweichung von gewollter Flächenstruktur
- Kundenwünsche -> z.B. Nachbarschaftsbeziehungen, Traffic, Toilette
Gangführung beachten für Anordnung der Gänge
- Für vermeintlich kleine Anbieter gut neben renommierten Anbietern zu stehen
- Säulen eher bei größeren Ständen wenn möglich
- Jeder Stand auf Versorgungsschacht wenn möglich, nicht immer umsetzbar
- Hohlräume erlaubt, aber tendenziell unerwünscht

### Kundensegmentierung

- Rangliste in Wichtigkeit der Aussteller: Präferenzen von großen Ausstellern und Fachbeiräten wichtiger als von anderen Firmen (können auch kleine Flächen haben, trotzdem wichtig), Kundensegmentierung nach Bewertung (A*, A (> 100 qm), B (> 30 qm), C)
- Bevorzugung von deutschen und europäischen Ständen, Benachteiligung bsp. chinesischer Stände

## Zusätzliche Anmerkungen

- Rechnen in diskreten 0.5-Schritten (4m, 4.5m, 5m ...)
- Definition Offene Seite: Seite, die zum Gang geöffnet ist
- Hubtor = Eingang
- Halle 4, im Westen mehr Traffic
