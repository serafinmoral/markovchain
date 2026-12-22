# -*- coding: utf-8 -*-
import torch
import utils as u
from tablaClausulas import nodoTabla, tableunit
from time import time,sleep



def computesize(lista):
    vs = set()
    for p in lista:
        vs.update(set(p.getvars()))
    return len(vs)


class varpot:

    def __init__(self):
        self.tablas = dict()
        self.unit = set()
        self.contradict = False
        self.orden = []
        self.compiled = dict()
        self.posvar = dict()
        self.prob = dict()
        self.svars = set()
        self.det = dict()
        self.wait = dict()
        self.w = 1
        self.Q = 26
        self.A = -1
        self.second = False

    def preset(self, L=25, total=True):
        if self.A == -1:
            return
        listi = []
        listd = []
        K = 0 if total else self.A

        for i in range(K, len(self.orden)):
            v = self.orden[i]
            if v in self.compiled:
                listi.append(self.compiled[v])
                if self.det[v] and len(self.compiled[v].getvars()) <= L and v in self.compiled[v].getvars():
                    listd.append((v, self.compiled[v]))
            if v in self.wait:
                for p in self.wait[v]:
                    listi.append(p)
                del self.wait[v]

            if v in self.compiled:
                del self.compiled[v]
            del self.posvar[v]
            del self.det[v]

        for p in listi:
            for (v, q) in listd:
                if p != q and set(q.getvars()) <= set(p.getvars()):
                    p = p.combina(q).borra([v])
                    print("reduzco ", len(p.getvars()))
            self.insertar(p)

        del self.orden[K:]
        self.A = -1

    def anula(self):
        self.tablas = dict()
        self.contradict = True
        self.unit = set()
        self.compiled = dict()
        self.wait = dict()
        self.A = -1

    def computefromBayes(self, tables, evid):
        self.w = 1
        tar = []
        for p in tables:
            q = p.reduce(evid)
            tar.append(q)
        for x in evid:
            p = tableunit(x)
            self.insertar(p)
            self.svars.add(abs(x))
        for p in tar:
            self.insertbay(p)
            self.svars.update(p.getvars())

            q = nodoTabla(p.listavar, device=p.device)
            q.tabla = p.tabla > 0
            if not q.trivial():
                self.insertar(q)

    def computefromSimple(self, infor):
        self.w = 1
        self.svars = infor.listavar.copy()
        self.A = -1
        self.unit = infor.unit.copy()

        (sets, clusters) = u.createclusters(infor.listaclaus)
        for i in range(len(sets)):
            p = nodoTabla(list(sets[i]))
            p.introducelista(clusters[i])
            self.insertar(p)

    def eliminar(self, p):
        if len(p.getvars()) == 1:
            print(p, self.unit, p.getvars()[0], self.tablas[p.getvars()[0]])
            if not bool(p.tabla[0]) and bool(p.tabla[1]):
                self.unit.discard(p.getvars()[0])
            elif bool(p.tabla[0]) and not bool(p.tabla[1]):
                self.unit.discard(-p.getvars()[0])

        for v in p.getvars():
            self.tablas[v].remove(p)

    def insertvar(self, v):
        if v in self.unit:
            return
        if -v in self.unit:
            self.anula()
            return
        self.unit.add(v)
        self.regenerate(v)

    def insertar(self, p):
        p = p.reduce(self.unit)
        if self.contradict:
            return []

        svar = set(p.getvars())
        if p.trivial():
            return []

        p = self.checkequal(p)

        if p.contradict():
            self.anula()
            return

        if len(p.getvars()) == 1:
            if not bool(p.tabla[0]) and bool(p.tabla[1]):
                if -p.getvars()[0] in self.unit:
                    self.anula()
                    return
                self.unit.add(p.getvars()[0])
                self.regenerate(p.getvars()[0])
            elif bool(p.tabla[0]) and not bool(p.tabla[1]):
                if p.getvars()[0] in self.unit:
                    self.anula()
                    return
                self.unit.add(-p.getvars()[0])
                self.regenerate(-p.getvars()[0])
            return

        for v in svar:
            if v in self.tablas:
                self.tablas[v].append(p)
            else:
                self.tablas[v] = [p]

    def regenerate(self, v):
        var = abs(v)
        if var in self.tablas:
            lista = self.tablas[var].copy()
            for p in lista:
                self.eliminar(p)
            for p in lista:
                q = p.reduce([v])
                self.insertar(q)

        K = self.posvar[var] - 1 if var in self.posvar else len(self.orden) - 1
        L = -1 if self.A == -1 else self.A - 1

        for i in range(K, L, -1):
            va = self.orden[i]
            if va in self.compiled and var in self.compiled[va].getvars():
                q = self.compiled[va].reduce([v])
                if q.contradict():
                    self.anula()
                else:
                    self.compiled[va] = q

            if va in self.wait:
                for j in range(len(self.wait[va])):
                    if var in self.wait[va][j].getvars():
                        q = self.wait[va][j].reduce([v])
                        if q.contradict():
                            self.anula()
                            return
                        self.wait[va][j] = q

        self.det[var] = True
        self.compiled[var] = tableunit(v)

    def compile(self, verb=True, H=10, cxt=[]):
        print(cxt)
        self.Q = H
        if self.contradict:
            return
        self.compiletotal(verb=False)

        print(len(self.orden) - self.A)
        if self.contradict:
            self.A = -1
            print("vuelvo por contradiccion ")
            return

        count = 0
        for _ in range(200):
            old = self.A
            print(">>>>>>>>>>>>>>>Q= ", self.Q)

            self.preset(total=False)
            if self.contradict:
                print("contradiccion despues de preset ", self.A, self.contradict)
                break
            self.compiletotal(verb=False)
            new = self.A
            if self.A == -1:
                return

            print(len(self.orden) - self.A)
            if self.contradict:
                print("contradiccion despues de compilar ", self.A, self.contradict)
                self.A = -1
                break

            if new <= old:
                count += 1
            else:
                count = 0

            if count == 2 and self.Q == 25:
                break
            elif count == 2 and 10 < self.Q < 25:
                self.Q += 1
                count = 0
            elif count == 4 and self.Q <= 10:
                self.Q += 1
                count = 0

        if self.A != -1:
            print("No he terminado ")
            for x in self.orden:
                if x in self.wait and self.wait[x]:
                    print(x, len(self.wait[x]))
            sleep(5)
                    
            self.preset(total=False)
            remain = self.svars - set(self.orden)
            remain = remain - set(map(abs, self.unit))
            v = self.choose(remain)
            print("elijo ", v)

            pos = self.reduce(v)
            cxt.append(v)
            pos.compile(H=25, verb=False, cxt=cxt)
            cxt.pop()
            if pos.contradict:
                print("contradiccion + ", v)
                self.insertvar(-v)
                cxt.append(-v)
                self.compile(H=25, verb=False, cxt=cxt)
                cxt.pop()
            else:
                print("solucion encontrada con ", cxt)
                cxt.append(-v)
                pos = self.reduce(-v)
                pos.compile(H=25, verb=False, cxt=cxt)
                cxt.pop()
                if pos.contradict:
                    print("contradiccion - ", -v)
                else:
                    print("solucion encontrada con ", cxt)

    def compiletotal(self, wait=True, test=True, verb=True):
        remain = self.svars - set(self.orden)
        remain = remain - set(map(abs, self.unit))
        if self.contradict:
            return
        while remain and not self.contradict:
            var = self.siguientep(remain)
            remain.remove(var)
            lista = self.get(var)
            if verb:
                print("analizando variable ", var, "quedan ", len(remain))

            if len(lista) == 0:
                if verb:
                    print("borrando variable no potential", var)
                self.orden.append(var)
                self.posvar[var] = len(self.orden) - 1
                self.compiled[var] = nodoTabla([])
                self.det[var] = False

            elif len(lista) == 1:
                if verb:
                    print("borrando variable one potential", var)
                p = lista[0]
                if len(p.getvars()) == 1:
                    print(p, p.getvars(), self.unit, self.tablas[p.getvars()[0]])
                self.eliminar(p)

                self.orden.append(var)
                self.posvar[var] = len(self.orden) - 1
                h = p.borra([var], inplace=False)
                self.insertar(h)
                if var in p.det or p.checkdetermi(var):
                    pot = p.minimizadep(var)
                    self.det[var] = True
                    self.compiled[var] = pot
                    if verb:
                        print("determinismo ", p.getvars(), pot.getvars())
                else:
                    old = len(p.getvars())
                    p = p.minimiza(h)
                    new = len(p.getvars())
                    if new < old and verb:
                        print("minimizo *********--------------->", new, old)
                    self.compiled[var] = p
                    self.det[var] = False
            else:
                ok = self.borrasidet(var, len(remain), verb=verb)
                if not ok:
                    self.compilevar(var, nondet=True, test=test, wait=True, verb=verb)

    def borrasidet(self, var, K, verb=True):
        lista = self.get(var)
        for q in lista:
            self.eliminar(q)
        d = False
        u.improve(lista)
        u.agrupatam(lista, self.Q)
        for q in lista:
            self.insertar(q)
        if self.contradict:
            return
        lista = self.get(var)
        for p in lista:
            if var in p.det or p.checkdetermi(var):
                d = True
                for q in lista:
                    self.eliminar(q)
                pot = p.minimizadep(var)

                if self.tadref(pot, lista) <= self.Q:
                    if verb:
                        print("borrando deterministic ", var, " quedan ", K)
                    if len(lista) == 1:
                        h = p.borra([var], inplace=False)
                        self.insertar(h)
                    else:
                        if pot == p and len(lista) > 1:
                            lista.remove(p)
                        u.combinasize(lista, pot, self.Q)
                        for q in lista:
                            h = pot.combina(q, inplace=False).borra([var], inplace=False)
                            self.insertar(h)
                    if self.contradict:
                        return
                    self.orden.append(var)
                    self.posvar[var] = len(self.orden) - 1
                    self.det[var] = True
                    self.compiled[var] = pot
                    break
                else:
                    if pot == p and len(lista) > 1:
                        lista.remove(p)
                    u.combinasize(lista, pot, self.Q)
                    refs = set(pot.getvars())
                    for q in lista:
                        if len(refs.union(set(q.getvars()))) <= self.Q:
                            h = pot.combina(q, inplace=False).borra([var], inplace=False)
                            self.insertar(h)
                        else:
                            if verb:
                                print("******* reservando un potencial determinista ")
                            if var not in self.wait:
                                self.wait[var] = [q]
                            else:
                                self.wait[var].append(q)
                            if self.A == -1:
                                self.A = len(self.orden)
                    self.orden.append(var)
                    self.posvar[var] = len(self.orden) - 1
                    self.det[var] = True
                    self.compiled[var] = pot
                    break
        return d

    def moreinforma(self, lista,var):
        lista2 = lista.copy()
        del lista[:]
        total = set()
        p = min(
            lista2,
            key=lambda x: (x.tabla.sum().item() if isinstance(x.tabla, torch.Tensor) else int(x.tabla)) / (2**len(x.getvars()))
        )
        lista2.remove(p)
        lista.append(p)
        total.update(set(p.getvars()))
        while lista2:
            p = min(lista2, key=lambda x: len(total.union(set(x.getvars()))))
            if len(total.union(set(p.getvars()))) > self.Q:
                break
            total.update(set(p.getvars()))
            lista2.remove(p)
            lista.append(p)
        return lista2

    def compilevar(self, var, nondet=False, wait=False, test=True, verb=True):
        lista = self.get(var)
        size = computesize(lista)
        if size > self.Q and not wait:
            return False
        for p in lista:
            self.eliminar(p)
        if size > self.Q and wait:
            list2 = self.moreinforma(lista,var)
            if list2:
                if self.A == -1:
                    self.A = len(self.orden)
                if verb:
                    print("reservando variable ********************* ", var, len(list2))
                self.wait[var] = list2
        else:
            list2 = []

        size = computesize(lista)
        if verb:
            print(size, len(lista))
        if size <= self.Q and lista:
            if len(lista) == 1:
                p = lista[0]
            else:
                p = nodoTabla([])
                for q in lista:
                    p = p.combina(q)

            if var in p.det or p.checkdetermi(var):
                self.borradetl(var, p, lista, list2, verb=verb)
            elif nondet:
                if test and self.A == -1:
                    if verb:
                        print("Comprobando ")
                    r = p.computedet(var)
                    if verb:
                        r_sum = r.tabla.sum().item() if isinstance(r.tabla, torch.Tensor) else int(r.tabla)
                        print("No determinismo ", r_sum / 2**(len(r.getvars())))
                    nuevo = self.copia()
                    nuevo.insertar(r)
                    nuevo.orden.append(var)
                    nuevo.posvar[var] = len(self.orden) - 1
                    nuevo.det[var] = False
                    nuevo.Q = max(self.Q, 25)
                    nuevo.compiletotal(verb=False, test=False)
                    if nuevo.contradict:
                        if verb:
                            print("SII exito ")
                        p = p.combina(r.neg())
                        self.borradetl(var, p, lista, list2, verb=verb)
                        return
                    elif verb:
                        print("NOO exito ")

                h = p.borra([var], inplace=False)
                self.orden.append(var)
                self.posvar[var] = len(self.orden) - 1
                self.det[var] = False
                old = len(p.getvars())
                p = p.minimiza(h)
                new = len(p.getvars())
                if new < old and verb:
                    print("minimizo *********--------------->", new, old)
                self.compiled[var] = p
                if verb:
                    print("borrando no determinismo")
                self.insertar(h)
                u.agrupa(list2, self.Q)
                for q in list2:
                    h = q.borra([var], inplace=False)
                    self.insertar(h)

        elif wait:
            if self.A == -1:
                self.A = len(self.orden)
            if verb:
                print("reservando variable ------------------->", len(lista))
            self.wait[var] = lista
            self.compiled[var] = nodoTabla([])
            self.orden.append(var)
            self.posvar[var] = len(self.orden) - 1
            self.det[var] = False

        return False

    def borradetl(self, var, p, lista, list2, verb=True):
        self.orden.append(var)
        self.posvar[var] = len(self.orden) - 1
        self.det[var] = True
        pot = p.minimizadep(var)

        self.compiled[var] = pot
        if verb:
            print(p.getvars(), pot.getvars())
        if pot != p:
            u.combinasize(lista, pot, self.Q)
            for q in lista:
                h = pot.combina(q, inplace=False).borra([var], inplace=False)
                self.insertar(h)
        else:
            h = p.borra([var], inplace=False)
            self.insertar(h)
        sv = set(p.getvars())

        lr = []
        for q in list2:
            if len(sv.union(set(q.getvars()))) <= self.Q:
                h = pot.combina(q, inplace=False).borra([var], inplace=False)
                self.insertar(h)
                lr.append(q)
            else:
                h = q.borra([var], inplace=False)
                self.insertar(h)
        for q in lr:
            list2.remove(q)

    def siguientep(self, pos):
        for x in pos:
            lista = self.tablas.get(x)
            x1 = len(lista) if lista else 0
            if x1 <= 1:
                return x

        for x in pos:
            lista = self.tablas.get(x)
            lred = [p for p in lista if x in p.det]
            if lred:
                mp = min(lred, key=lambda p: len(p.getvars()))
                if len(mp.getvars()) == 2:
                    return x

        return min(pos, key=lambda x: self.tadm2(x))

    def choose(self, pos):
        return max(pos, key=lambda x: self.tadm2(x))

    def insertbay(self, p):
        if not p.getvars():
            print("sin variables ")
            val = p.tabla.item() if isinstance(p.tabla, torch.Tensor) else p.tabla
            self.w = self.w * val
            print(self.w)
        for v in p.getvars():
            if v in self.prob:
                self.prob[v].append(p)
            else:
                self.prob[v] = [p]

    def copia(self):
        res = varpot()
        if self.contradict:
            res.contradict = True
            return res
        for v in self.tablas:
            res.tablas[v] = self.tablas[v].copy()

        res.svars = self.svars.copy()

        for v in self.prob:
            res.prob[v] = self.prob[v].copy()

        res.orden = self.orden.copy()
        res.posvar = self.posvar.copy()
        res.w = self.w
        res.Q = self.Q
        res.A = self.A

        if self.compiled:
            res.compiled = self.compiled.copy()

        return res

    def reduce(self, v):
        res = self.copia()
        res.insertvar(v)
        return res

    def checkequal(self, p):
        svars = p.getvars()
        if not svars:
            return p
        if svars[0] in self.tablas:
            lista = self.tablas[svars[0]].copy()
        else:
            return p

        for q in lista:
            if set(q.getvars()) == set(svars):
                self.eliminar(q)
                return p.combina(q)
        return p

    def tadm2(self, v):
        d = False
        if v in self.tablas:
            for q in self.tablas[v]:
                if v in q.det:
                    piv = q
                    d = True
                    break

        if d:
            sset = set(piv.getvars())
            return max([len(sset.union(set(q.getvars()))) for q in self.tablas[v]])

        sset = set()
        if v in self.tablas:
            for q in self.tablas[v]:
                sset.update(set(q.getvars()))

        return len(sset)

    def tadref(self, pot, lista):
        svars = set(pot.getvars())
        return max([len(svars.union(set(x.getvars()))) for x in lista], default=0)

    def get(self, i):
        return self.tablas.get(i, []).copy()
    