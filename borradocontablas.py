# -*- coding: utf-8 -*-
from time import time
import torch
from SimpleClausulas import simpleClausulas
from tablaClausulas import nodoTabla
from utils import leeArchivoEvid
from vartablasd import varpot


def leeArchivoGlobal(Archivo):
    with open(Archivo, "r") as reader:
        cadena = reader.readline()
        while cadena[0] == 'c':
            cadena = reader.readline()

        listaaux = cadena.strip().split()
        print(listaaux)
        nvar = int(listaaux[2])
        nclaus = int(listaaux[3])
        print(nvar)

        infor = simpleClausulas()
        for cadena in reader:
            if cadena[0] != 'c':
                listaux = cadena.strip().split()
                listaux.pop()
                clausula = set(map(int, listaux))
                nc = {-t for t in clausula}

                infor.listaclausOriginal.append(clausula.copy())
                if not nc.intersection(clausula):
                    infor.insertar(clausula, test=False)
                else:
                    print("trivial ", clausula)

                if infor.contradict:
                    print("contradiccion leyendo")

    return infor, nvar, nclaus


def leeficheroUAI(Archivo):
    lista = []
    with open(Archivo, "r") as reader:
        reader.readline()
        reader.readline()
        reader.readline()
        numFactor = int(reader.readline())
        for _ in range(numFactor):
            cadena = reader.readline()
            nodoAdd = nodoTabla([int(i) + 1 for i in cadena.split()[1:]])
            lista.append(nodoAdd)

        if 'or_chain' not in Archivo and 'Promedus' not in Archivo:
            for l in lista:
                reader.readline()
                lee = int(reader.readline()) // 2
                datos = []
                for _ in range(lee):
                    datos.extend(map(float, reader.readline().split()))
                l.tabla = torch.tensor(datos, dtype=torch.float32).reshape((2,) * len(l.listavar))
        elif 'or_chain' in Archivo:
            for l in lista:
                datosb = reader.readline().split()
                while not datosb:
                    datosb = reader.readline().split()
                datos = torch.tensor(list(map(float, datosb[1:])), dtype=torch.float32)
                l.tabla = datos.reshape((2,) * len(l.listavar))
        elif 'Promedus' in Archivo:
            reader.readline()
            for l in lista:
                reader.readline()
                datosb = reader.readline().split()
                datos = torch.tensor(list(map(float, datosb)), dtype=torch.float32)
                l.tabla = datos.reshape((2,) * len(l.listavar))

    setevid = leeArchivoEvid(Archivo + ".evid")
    return (lista, setevid)


def main(prob):
    prob.compile()
    return []


def experimentUAI(archivolee, archivogenera="salida.csv"):
    with open(archivolee, "r") as reader, open(archivogenera, "w") as writer:
        writer.write("Problema;Variable;Claúsulas;Q;MejoraLocal;Previo;PartirVars;TLectura;TBúsqueda;TTotal;SAT\n")
        for linea in reader:
            nombre = linea.strip()
            if len(nombre) > 0:
                print(nombre)
                t1 = time()
                (tablas, evi) = leeficheroUAI(nombre)
                prob = varpot()
                prob.computefromBayes(tablas, evi)
                main(prob)
                t2 = time()
                print(nombre, t2 - t1)


def borradocontablas(archivolee, archivogenera="salida.csv", Q=30):
    with open(archivolee, "r") as reader, open(archivogenera, "w") as writer:
        writer.write("Problema;Variable;Claúsulas;Q;MejoraLocal;Previo;PartirVars;TLectura;TBúsqueda;TTotal;SAT\n")
        for linea in reader:
            nombre = linea.strip()
            if len(nombre) > 0:
                print(nombre)
                t1 = time()
                infor, nvar, nclaus = leeArchivoGlobal(nombre)

                prob = varpot()
                prob.computefromSimple(infor)

                main(prob)
                t5 = time()
                writer.write("tiemp " + str(t5 - t1) + "\n")


if __name__ == "__main__":
    borradocontablas("entrada.txt", "salida", Q=30)
    # experimentUAI("entrada2.txt", "salidauai")
    