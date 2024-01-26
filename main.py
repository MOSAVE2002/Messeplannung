import pandas as pd

df = pd.read_excel("Halle_4.xlsx")
N = list(df['Standname'])
B = list(df['Breite'])
L = list(df['Länge'])
G = list(df['Gesamtquadratmeter'])

breite = {}
for indx,n in enumerate(N):
    breite[n] = B[indx]

laenge = {}

for indx, n in enumerate(N):
    laenge[n] = L[indx]

gesamtquadratmeter = {}
for indx, n in enumerate(N):
    gesamtquadratmeter[n] = G[indx]