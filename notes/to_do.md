# To-do

## General

- 2D Bin Packing um mögliche Lösungen zu suchen
    -> Flex Bay Layout bewerten (Flex Bay für Distanzminimierung (Beziehungsmatrix))
    -> oder zusammen in 2d Bin Packing
    -> Alternativ: Kleine Bewertung in Bin Packing; darauf folgende Bewertung in Flex Bay
- Standhöhe beachten

## Moritz

- Restriktionen für Sperrflächen überlegen (für (Haupt-)Gänge, allgemeine Nutzfkächen)
- Methode zur Einbindung von nicht Hauptgängen überlegen
    -> Offenen Seiten mit Gänge verknüpfen (?)

## Robert

- Die großen Stände zuerst anordnen -> Teil der Anordnung vorgeben (in anderer Iteration bestimmen und dann festsetzen)
- Anordnung verknüpfen mit Größe (Große zusammen anordnen)
- Objective function anpassen
    -> Weiterhin benutzen, ob alle Stände draufpassen, aber kombinieren mit anderen Faktoren
    -> Sehr hoher penalty, wenn nicht alle Stände draufpassen, damit, falls es eine Möglichkeit gibt alle Stände draufzubekommen diese Möglichkeit auch definitiv gewählt wird
