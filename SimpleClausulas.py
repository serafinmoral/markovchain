class simpleClausulas:
    def __init__(self):
        self.listaclaus = []
        self.contradict = False
        self.listavar = set()
        self.unit = set()
        self.listaclausOriginal = []

    def insertar(self, x, test=True):
        if self.contradict:
            return []
        if not x:
            self.anula()
            self.contradict = True
            self.listaclaus.append(set())
            return []

        y = []
        borr = []
        if len(x) == 1:
            v = x.pop()
            if -v in self.unit:
                self.insertar(set())
            else:
                self.listavar.add(abs(v))
                self.unit.add(v)
                for cl in self.listaclaus:
                    if v in cl:
                        borr.append(cl)
                    if -v in cl:
                        borr.append(cl)
                        cl.discard(-v)
                        y.append(cl)
        else:
            if x.intersection(self.unit):
                return []
            else:
                neg = {-v for v in self.unit}
                x = x - neg
                if len(x) <= 1:
                    self.insertar(x)
                    return

            if test:
                for cl in self.listaclaus:
                    if len(x) <= len(cl):
                        claudif = x - cl
                        if not claudif:
                            borr.append(cl)
                        elif len(claudif) == 1:
                            var = claudif.pop()
                            if -var in cl:
                                cl.discard(-var)
                                borr.append(cl)
                                y.append(cl)
                    if len(cl) <= len(x):
                        claudif = cl - x
                        if not claudif:
                            return []
                        elif len(claudif) == 1:
                            var = claudif.pop()
                            if -var in x:
                                x.discard(-var)
                                for cl_b in borr:
                                    self.eliminar(cl_b)
                                self.insertar(x)
                                return []

            nvar = set(map(abs, x))
            self.listavar.update(nvar)
            self.listaclaus.append(x)

        for cl in borr:
            self.eliminars(cl)
        for cl in y:
            self.insertar(cl)

    def eliminar(self, x):
        if len(x) == 1:
            v = x.pop()
            self.unit.discard(v)
            return
        try:
            self.listaclaus.remove(x)
        except ValueError:
            pass

    def eliminars(self, x):
        try:
            self.listaclaus.remove(x)
        except ValueError:
            pass

    def anula(self):
        self.listaclaus.clear()
        self.listavar.clear()
        self.unit.clear()