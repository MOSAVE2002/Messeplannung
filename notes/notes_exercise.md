# Notizen für Modellformulierung Layoutplanung

## Parameter

### Grundstruktur Halle

- Gegeben durch Grundriss von Halle 2 / Halle 4
- Halle näherungsweise rechteckig
- Feste Körper im Raum: Rettungstunnel

### Stände

- Stände rechteckig
- Mindestgröße für Stand 9m² (3m \* 3m)
- Standhöhenbegrenzung: Standardhöhe 3.5m; Höhen gegeben in Skizzen
  - Mögliche Ausreißer, wo auf Höhe geachtet werden muss
- Standgrößen: kleineren Anbieter 9-50 m², große Aussteller > 50 m², Siemens zum Beispiel 500
- Standpreis: 293 EUR pro Quadratmeter

### Gänge

- Mindestgangbreite 3 m
- Abweichungen nach oben möglich
- Hauptgänge 4.50 m
- (Möglichst) Geradlinig

## Realisierung

- Mehrstufige Modellierung
- Erst große Flächen platzieren, dann kleinere (Ordnung nach Standgröße)

### Algorithmus

1. Optimierung aller Stände > N m² (mit zum Beispiel N = 100 oder N abhängig von den vorhandenen Standinstanzen); fixieren dieser Stände im Weiteren
2. Nutzung der optimalen Ergenisse aus 1. um dann alle anderen Stände optimal zu platzieren; möglicherweise sinnvoll nach Priorität aufzuteilen und dann nach Prioritätsgruppen zu optimieren (also erstmal A*, dann A, dann B, dann C), sodass diese dann objektiv bessere Plätze bekommen

### Implementierung Modell

- Flex Bay Layout (nach VL 7 S. 41ff)
- Slicing Layout
- Halle in Sektoren gliedern
- Erstellung von Schnittmustern -> mithilfe von Knapsack -> Dann Hauptproblem lösen
- Anwendung von Fix-and-Optimize Heuristik?

#### Für Objective Function

- Was soll maximiert oder minimiert werden (Zufriedenheit der Aussteller, Umsatz, Nachbarschaftsbeziehungen (Abstand))
- Maximale Flächenanzahl vermieten -> Unkritisch
- Für jeden Aussteller möglichst gute Fläche finden -> Platz unkritisch, alle passen rein
- Für vermeintlich kleine Anbieter gut neben renommierten Anbietern zu stehen

### Faustregeln - Beachtung bei Optimierung

- First come first served bei Platzvergabe
- 9 m² meistens nur Reihe
- 20 m² Eckstein möglich
- Ein Aussteller kann in mehreren getrennten Blöcke sein: Bsp. Indonesien 3000 m² mit einzelnen Flächen
- Kulanzregelung bei Abweichung von gewollter Flächenstruktur
- Kundenwünsche -> z.B. Nachbarschaftsbeziehungen, Traffic, Toilette
Gangführung beachten für Anordnung der Gänge
- Säulen eher bei größeren Ständen wenn möglich
- Jeder Stand auf Versorgungsschacht wenn möglich, nicht immer umsetzbar
- Hohlräume erlaubt, aber tendenziell unerwünscht
- Es sollte beachtet werden, dass ähnlich breite Stände übereinander stehen, um Platz zu sparen
- Fluchtwege bzw. Sicherheitsmaßnahmen sollten eingehalten werden

### Kundensegmentierung

- Rangliste in Wichtigkeit der Aussteller: Präferenzen von großen Ausstellern und Fachbeiräten wichtiger als von anderen Firmen (können auch kleine Flächen haben, trotzdem wichtig), Kundensegmentierung nach Bewertung (A*, A (> 100 m²), B (> 30 m²), C)
- Bevorzugung von deutschen und europäischen Ständen, Benachteiligung bsp. chinesischer Stände

## Zusätzliche Anmerkungen

- Rechnen in diskreten 0.5-Schritten (4m, 4.5m, 5m ...)
- Definition Offene Seite: Seite, die zum Gang geöffnet ist
- Hubtor = Eingang
- Halle 4, im Westen mehr Traffic
- So viele Meets wie möglich
- Schritte Aussteller
  - Standgröße (in Quadratmeter, pro Quadratmeter irgendwas mit 200)
  - Standform, wie viele freie Seiten
  - Standort (Halle oder Freigelände)
