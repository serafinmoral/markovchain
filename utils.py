# -*- coding: utf-8 -*-


def dist(l1, l2, c):
    s1 = set(l1)
    s2 = set(l2)
    sc = set(c)
    s1.update(sc)
    s2.update(sc)
    su = s1.union(s2)
    return 2**len(su) - 2**len(s1) - 2**len(s2)


def combinasize(lista, pivote, Q):
    c = set(pivote.getvars())
    i = 0
    while i < len(lista) - 1:
        j = i + 1
        while j < len(lista) and i < len(lista):
            if j != i:
                p = lista[i]
                q = lista[j]
                if dist(p.getvars(), q.getvars(), c) <= 0 and len(set(p.getvars()).union(set(q.getvars())).union(c)) <= Q:
                    t = p.combina(q, inplace=False)
                    lista[i] = t
                    lista.remove(q)
                    j = 0
                else:
                    j += 1
            else:
                j += 1
        i += 1


def agrupa(lista, Q):
    i = 0
    while i < len(lista) - 1:
        j = i + 1
        while j < len(lista) and i < len(lista):
            if j != i:
                p = lista[i]
                q = lista[j]
                if len(set(p.getvars()).union(set(q.getvars()))) <= Q:
                    t = p.combina(q, inplace=False)
                    lista[i] = t
                    lista.remove(q)
                    j = 0
                else:
                    j += 1
            else:
                j += 1
        i += 1


def improve(lista):
    n = len(lista)
    for i in range(n):
        for j in range(i + 1, n):
            lista[i] = lista[i].mejora(lista[j])
            lista[j] = lista[j].mejora(lista[i])


def agrupatam(lista, Q=25):
    lista.sort(key=lambda x: -len(x.getvars()))
    i = 0
    while i < len(lista) - 1:
        j = i + 1
        while j < len(lista):
            s1 = set(lista[j].listavar)
            s2 = set(lista[i].listavar)
            if s1 <= s2 or ((len(s1) == len(s2) and len(s1 - s2) == 1) and len(s1.union(s2)) <= Q):
                p = lista[i]
                q = lista[j]
                t = p.combina(q)
                if t.contradict():
                    lista = [t]
                    print("contradicion ")
                    return
                lista[i] = t
                del lista[j]
            else:
                j += 1
        i += 1
    lista.reverse()


def createclusters(lista):
    listasets = []
    for cl in lista:
        va = set(map(abs, cl))
        encontrado = False
        for x in listasets:
            if va <= x:
                encontrado = True
                break
        if not encontrado:
            listasets.append(va)

    i = 0
    j = 1
    while i < len(listasets) - 1:
        if listasets[i] <= listasets[j]:
            del listasets[i]
            j = i + 1
        elif listasets[j] <= listasets[i]:
            del listasets[j]
            if j >= len(listasets):
                i += 1
                j = i + 1
        else:
            j += 1
            if j >= len(listasets):
                i += 1
                j = i + 1

    listaclaus = [[] for _ in range(len(listasets))]
    for cl in lista:
        va = set(map(abs, cl))
        for i in range(len(listasets)):
            if va <= listasets[i]:
                listaclaus[i].append(cl)
                break

    return (listasets, listaclaus)


def leeArchivoEvid(Archivo):
    conjEvid = set()
    with open(Archivo, "r") as reader:
        lunitario = []
        for x in reader:
            lunitario.extend(map(int, x.strip().split()))
    for x in range(1, len(lunitario), 2):
        conjEvid.add((lunitario[x] + 1) * (-1 if lunitario[x + 1] == 0 else 1))
    return conjEvid
