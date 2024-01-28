# Allgemeine Sachen
    - Feasible Lösung speichern und anzeigen lassen
    - Shadow-free rule

# Model
    - Quadratic Assignment Problem
    - single or multifloor seetlement problem
    - Slacing Layout
    - Slicing Trees
    - Floorplanning
    - two-dimensional bin packing problem 
    - the two-stage two-dimensional cutting stock problem

# Flexible Bay
    - Annahme: Platz wird vollständig gefüllt -> Keine Leerflächen
    - Richtung der Streifen horizontal oder vertikal
    - Standgröße kann variieren 
    - Lässt sich durch einen Slicing Tree darstellen

# Slicing Tree (ST)
    - Folge von horizontalen und vertikalen Schnitten
    - Gibt die relative Anordnung von Ständen zueinander an -> welche nebeneinander oder übereinander angeordnet sind (kann man sich zu nutze machen)
    - Exakte Position wird nicht ausgegeben
    - Flächenbedarf eines Standes kann das Flächenangebot seines Stellplatzes unterschreiten

# Two-dimensional bin packing

# Modelannahmen 
    - Vorgegebens rechteckiges mit fixer breite und länge

# Modelrestriktion 
    - Stände dürfen nicht überlappen
    - 
    - Leerflächen vorgeben (Sperrflächen)
    - Mindestbreite der Gänge berücksichtigen (Später einbauen, in welchen Bereichen größere Gänge benötigt werden)


# Eigenschaften des Pfads/Gangs 

    - Pfade vorher oder nacher festlegen?

    (Urban Regions)
    1. The walking path network must connect all Fairs and cer- tain predefined boundaries of the site.

    2. The routes should be as straight as possible. This is equivalent to minimizing the number of the routes’ turns on a regular grid. This geometric property is beyond the scope of graph theory.

# Cover Network

    - Für diese komischen Versorgungskabel (die gehen so quer durch den Plan)

# Ideen
    - Distanz zum Personenflow verringern
    - Ungleichmäßiges Rechteck (Non SLicing Layout) -> kann zu vielen optimalen Lösungen führen, die   schlecht sind
    - alpha Penalty
    - drei dimensional
    - Route network optimieren