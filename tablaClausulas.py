# -*- coding: utf-8 -*-
import torch

DEFAULT_DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


def tableunit(x, device=DEFAULT_DEVICE):
    res = nodoTabla([abs(x)], device=device)
    if x > 0:
        res.tabla[0] = False
    else:
        res.tabla[1] = False
    return res


class nodoTabla:
    def __init__(self, lista, device=DEFAULT_DEVICE):
        self.listavar = list(lista)
        n = len(self.listavar)
        self.device = torch.device('cpu' if n > 25 else DEFAULT_DEVICE)
        self.tabla = torch.ones(size=(2,) * n, dtype=torch.bool, device=self.device)
        self.det = []
        self.mindet = []

    def _es_escalar_bool(self, t):
        return isinstance(t, bool) or (isinstance(t, torch.Tensor) and t.ndim == 0 and t.dtype == torch.bool)

    def _val_bool(self, t):
        return t.item() if isinstance(t, torch.Tensor) else bool(t)

    def _alinear_tensores(self, result, op):
        extra_op = set(op.getvars()) - set(result.getvars())
        if extra_op:
            slice_ = [slice(None)] * len(result.getvars()) + [None] * len(extra_op)
            result.tabla = result.tabla[tuple(slice_)]
            result.listavar.extend(extra_op)

        extra_res = set(result.getvars()) - set(op.getvars())
        if extra_res:
            slice_ = [slice(None)] * len(op.listavar) + [None] * len(extra_res)
            op.tabla = op.tabla[tuple(slice_)]
            op.listavar.extend(extra_res)

        perm = [op.listavar.index(v) for v in result.listavar]
        if perm:
            op.tabla = op.tabla.permute(*perm)
            op.listavar = result.listavar.copy()

    def copia(self):
        result = nodoTabla(self.listavar.copy(), device=self.device)
        if isinstance(self.tabla, (bool, int, float)):
            result.tabla = self.tabla
        else:
            result.tabla = self.tabla.clone()
        result.det = self.det.copy()
        result.mindet = self.mindet.copy()
        return result

    def getvars(self):
        return self.listavar

    def neg(self, inplace=False):
        nuevatabla = torch.logical_not(self.tabla) if isinstance(self.tabla, torch.Tensor) else not self.tabla
        if inplace:
            self.tabla = nuevatabla
            return self
        res = nodoTabla(self.listavar.copy(), device=self.device)
        res.tabla = nuevatabla
        res.det = self.det.copy()
        res.mindet = self.mindet.copy()
        return res

    def implicadopor(self, p):
        return self.suma(p.neg()).trivial()

    def minimiza(self, con, pro=None):
        if pro is None:
            pro = set()
        rest = set(self.listavar) - pro
        if not rest:
            return self
        v = rest.pop()
        h = self.borra([v], inplace=False)
        if self.implicadopor(h.combina(con)):
            return h.minimiza(con, pro)
        pro.add(v)
        return self.minimiza(con, pro)

    def combina(self, op, inplace=False, des=False):
        if self._es_escalar_bool(self.tabla):
            if self._val_bool(self.tabla):
                if inplace:
                    self.__dict__.update(op.copia().__dict__)
                    return self
                return op.copia()
            return self if inplace else self.copia()

        result = self if inplace else self.copia()
        result.det = result.det + [x for x in op.det if x not in result.det]
        result.mindet = []

        if self._es_escalar_bool(op.tabla):
            if self._val_bool(op.tabla):
                return result
            result.anula()
            return result

        if not des:
            op = op.copia()

        self._alinear_tensores(result, op)
        result.tabla = result.tabla & op.tabla
        return result if not inplace else self

    def checkdetermi(self, v):
        if v not in self.listavar:
            return False
        t0 = self.reduce([v])
        t1 = self.reduce([-v])
        t = t0.combina(t1, inplace=False)
        if t.contradict():
            self.mindet = []
            self.det.append(v)
            return True
        return False

    def computedet(self, v):
        t0 = self.reduce([v])
        t1 = self.reduce([-v])
        return t0.combina(t1, inplace=False)

    def minimizadep(self, v, seg=None):
        if v in self.mindet:
            return self
        if not seg:
            seg = set()
        vars = set(self.listavar) - seg
        vars.remove(v)

        if not vars:
            self.mindet.append(v)
            return self

        nv = vars.pop()
        np_node = self.borra([nv])

        if not np_node.trivial() and np_node.checkdetermi(v):
            return np_node.minimizadep(v, seg.copy())
        seg.add(nv)
        return self.minimizadep(v, seg)

    def mejora(self, q):
        vars = list(set(q.listavar) - set(self.listavar))
        return self.combina(q.borra(vars))

    def suma(self, op, inplace=False, des=False):
        result = self if inplace else self.copia()
        result.det = self.det.copy()
        result.mindet = self.mindet.copy()

        if self._es_escalar_bool(op.tabla):
            if self._val_bool(op.tabla):
                return result
            result.tabla = result.tabla | op.tabla
            return result

        if self._es_escalar_bool(self.tabla):
            if self._val_bool(self.tabla):
                return result
            return op.copia()

        if not des:
            op = op.copia()

        self._alinear_tensores(result, op)
        result.tabla = result.tabla | op.tabla
        return result if not inplace else self

    def reduce(self, val, inplace=False):
        if isinstance(val, int):
            return self.reduce([val], inplace=inplace)

        values = [x for x in val if abs(x) in self.listavar]
        phi = self if inplace else nodoTabla([], device=self.device)
        phi.mindet = []
        phi.det = []

        values = [(abs(var), 0 if var < 0 else 1) for var in values]
        if not values:
            return self if inplace else self.copia()

        var_index_to_del = []
        slice_ = [slice(None)] * len(self.listavar)
        for var, state in values:
            var_index = self.listavar.index(var)
            slice_[var_index] = state
            var_index_to_del.append(var_index)

        var_index_to_keep = sorted(set(range(len(self.listavar))) - set(var_index_to_del))
        phi.listavar = [self.listavar[index] for index in var_index_to_keep]
        phi.tabla = self.tabla[tuple(slice_)].clone()
        return phi

    def introducelista(self, lista):
        for cl in lista:
            self.introduceclau(cl)

    def introduceclau(self, values):
        for var in values:
            if abs(var) not in self.listavar:
                raise ValueError(f"La variable: {abs(var)} no está en el potencial")

        values = [(abs(var), 1 if var < 0 else 0) for var in values]
        slice_ = [slice(None)] * len(self.listavar)
        for var, state in values:
            var_index = self.listavar.index(var)
            slice_[var_index] = state

        self.tabla[tuple(slice_)] = False

    def borra(self, variables, inplace=False):
        phi = self if inplace else self.copia()
        for var in variables:
            if var not in phi.listavar:
                raise ValueError(f"{var} no está en la lista.")
        phi.det = []
        phi.mindet = []

        if not variables:
            return phi

        var_indexes = [phi.listavar.index(var) for var in variables]
        index_to_keep = sorted(set(range(len(self.listavar))) - set(var_indexes))
        phi.listavar = [phi.listavar[index] for index in index_to_keep]
        phi.tabla = torch.amax(phi.tabla, dim=tuple(var_indexes))

        return phi if not inplace else self

    def borram(self, variables, inplace=False):
            phi = self if inplace else self.copia()
            for var in variables:
                if var not in phi.listavar:
                    raise ValueError(f"{var} no está en la lista.")
            phi.det = []
            phi.mindet = []
    
            if not variables:
                return phi
    
            var_indexes = [phi.listavar.index(var) for var in variables]
            index_to_keep = sorted(set(range(len(self.listavar))) - set(var_indexes))
            phi.listavar = [phi.listavar[index] for index in index_to_keep]
            phi.tabla = torch.amin(phi.tabla, dim=tuple(var_indexes))
    
            return phi if not inplace else self

    def contradict(self):
        if isinstance(self.tabla, bool):
            return not self.tabla
        return not torch.any(self.tabla).item()

    def anula(self):
        self.listavar = []
        self.tabla = torch.zeros(size=(), dtype=torch.bool, device=self.device)

    def trivial(self):
        if isinstance(self.tabla, bool):
            return self.tabla
        return torch.all(self.tabla).item()
    