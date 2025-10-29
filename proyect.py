import random

def pasos(matriz, n):
    print("PRIMER PASO\nPoner los unos diagonales")
    for i in range(n):
        matriz[i][i]=1
    for fila in matriz:
        print(fila)
    print("\nSEGUNDO PASO\nHallar la matriz de caminos")
    for fila in range(n):
        while 1 in matriz[fila]:      #repetir hasta que sea puro 2 o 0 en la fila
            for columna in range(n):
                if matriz[fila][columna]==1:
                    count=0                       #lleva la cuenta de en qué columna se encontró el uno
                    for unos in matriz[columna]:
                        if unos==1 and matriz[fila][count]!=2:
                            matriz[fila][count]=1
                        count+=1
                    matriz[fila][columna]=2     #flaggear un 1 como 2 para que rechace el while de arriba
        for columna in range(n):     #cambiar los 2s por 1s de la fila
            if matriz[fila][columna]==2:
                matriz[fila][columna]=1

    for fila in matriz:
        print(fila)    #perdón

print("\t--Componentes conexas de un grafo--")
while True:
  n = int(input("Ingrese un numero [6-12]: "))
  if 6 <= n <= 12: 
    break
  else: 
    print("numero no valido")

matriz = []
for i in range(n):
  fila = []
  for j in range(n):
     fila.append(random.randint(0,1))#muchos unos, siempre acaba en toda la matriz llena de unos al hacer la de caminos, solucionar
  matriz.append(fila)
#matriz=[[0,0,0,1,1,0],[0,0,0,0,0,0],[0,0,0,0,0,1],[1,1,1,0,0,0],[0,1,1,0,0,1],[0,0,0,0,1,0]] #eliminable, solo para ejemplificar con un problema real
print("\nMatriz generada")
for fila in matriz:
    print(fila)
pasos(matriz, n)