# Allgemeine Sachen
    - Feasible Lösung speichern und anzeigen lassen

# Model
    - Quadratic Assignment Problem
    - Slacing Layout
    - Slicing Trees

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

# Modelannahmen 
    - Vorgegebens rechteckiges mit fixer breite und länge

# Modelrestriktion 
    - Leerflächen vorgeben (Sperrflächen)
    - Mindestbreite der Gänge berücksichtigen (Später einbauen, in welchen Bereichen größere Gänge benötigt werden)






# Ideen
    - Distanz zum Personenflow verringern
    - Ungleichmäßiges Rechteck (Non SLicing Layout) -> kann zu vielen optimalen Lösungen die schlecht sind
    - alpha Penalty
    - drei dimensional