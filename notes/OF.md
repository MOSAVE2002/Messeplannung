# Objective Function

## General Formulation

`Min OF = (1/w_1) * g(...) + (1/w_2) * f(Abständen) + P * (number_stands - stands_in_solution)`

## f(Abständen) zwischen Ausstellern

![[Pasted image 20240222115140.png]]
![[Pasted image 20240222115053.png]]
![[Pasted image 20240222115207.png]]
- Faktor bezieht Abstände zwischen Ständen ein
- Aufbau einer Präferenzmatrix $p_{ij} \in \{-1, 0, 1\}$
	- $-1$ : Aussteller i möchte nicht neben Aussteller j stehen
	- $0$ : Aussteller i hat keine Präferenzen hinsichtlich der Positionierung zu Aussteller j
	- $1$ : Aussteller i möchte neben Aussteller j stehen
- Gewichtung der Einträge nach Prioritätswert $s_i$ der jeweiligen Aussteller 
	- $s_i \in \{1, 2, 3, 4\}$ wobei 4 die höchste Prioritätsklasse ist und 1 die kleinste

Dann ergibt sich der Teil der OF f(realen Abständen) zu:
				$\sum_{i \in I} U_i s_i^\alpha (\sum_{j \in I} p_{ij} \cdot (d_{ij}^x + d_{ij}^y))$  
Parameter $\alpha$ gibt an wie stark die Priorität zwischen den Prioritätsstufen ansteigen soll. Kann angepasst werden. Die Summe soll nur bedeutsam sein, wenn Stand i ausgwählt wird.


## Weights (1/w1, 1/w2, ..., 1/wn)
Vielleicht Gewichtung zwischen einzelnen Bestandteilen der OF einführen, um Vergleichbarkeit zu erreichen
## g(...)
Potenziell noch weitere Bestandteile der Objective Function hinzufügen
