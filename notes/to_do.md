# Algorithmus

- Die großen Stände zuerst anordnen
- Teil der Anordnung vorgeben
- Mehrere Optimale Lösungen zurückgeben

## Gänge

- Hauptgänge
- Sperrflächen
- Offenen Seiten mit Gänge verknüpfen

## Model

- Restriktion für Gänge
- Anordnung verknüpfen mit Größe (Große zusammen anordnen)
- Flex Bay für Distanzminimierung (Beziehungsmatrix)
- Gefundene Lösung abspeichern
- Objective function anpassen
- Sperrflächen einfügen

## Aufsplitten

- 2D Bin Packing um mögliche Lösungen zu suchen
    -> Flex Bay Layout bewerten

- Zusammen machen

- Kleine Bewertung in Bin Packing
- Große Bewertung in Flex Bay Layout

## Probieren

-kleine rausnhemen, mehrere Lösungen von Gurobi rausnehmen
