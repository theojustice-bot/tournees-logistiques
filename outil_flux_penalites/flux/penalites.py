"""
Problème de transport usines -> entrepôts.

1) Méthode des pénalités « cellule par cellule » (cours de RO) :
   - pénalité demande  de (i, j) : écart entre c[i][j] et l'entrepôt de substitution
     j' de la même usine, « le moins cher parmi les plus chers » ;
   - pénalité capacité de (i, j) : écart entre c[i][j] et l'usine de substitution
     i' du même entrepôt, « la moins chère parmi les plus chères » ;
   - pénalité globale = somme des deux ; on sature la cellule de pénalité globale
     maximale, on barre la ligne (capacité épuisée) ou la colonne (demande
     satisfaite) et on recommence. Les pénalités sont calculées une seule fois.

2) Optionnel : amélioration jusqu'à l'optimum par la méthode des potentiels
   (MODI / stepping-stone) : u_i + v_j = c_ij sur les cellules utilisées
   (variables duales), puis coûts réduits d_ij = c_ij - u_i - v_j.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

FICTIF_USINE = "Usine fictive (pénurie)"
FICTIF_ENTREPOT = "Entrepôt fictif (surplus)"


@dataclass
class Probleme:
    usines: list[str]
    capacites: list[float]
    entrepots: list[str]
    demandes: list[float]
    couts: np.ndarray                       # coût unitaire usine i -> entrepôt j
    fictif: str | None = None               # "usine" / "entrepot" si équilibrage

    @property
    def m(self):
        return len(self.usines)

    @property
    def n(self):
        return len(self.entrepots)


@dataclass
class Resultat:
    pb: Probleme
    plan: np.ndarray
    cout_total: float
    pen_demandes: np.ndarray
    pen_capacites: np.ndarray
    pen_globales: np.ndarray
    journal: list[dict] = field(default_factory=list)
    plan_penalites: np.ndarray | None = None     # plan avant optimisation
    cout_penalites: float | None = None
    iterations_modi: list[dict] = field(default_factory=list)
    potentiels: tuple | None = None              # (u, v)
    couts_reduits: np.ndarray | None = None
    plan_optimal: np.ndarray | None = None
    cout_optimal: float | None = None
    penalites_optimal: bool | None = None        # le plan des pénalités était-il déjà optimal ?


# --------------------------------------------------------------------------- #
def equilibrer(usines, capacites, entrepots, demandes, couts) -> Probleme:
    """Ajoute une usine ou un entrepôt fictif (coût 0) si offre ≠ demande."""
    c = np.asarray(couts, float)
    offre, dem = float(sum(capacites)), float(sum(demandes))
    if offre > dem + 1e-9:
        return Probleme(list(usines), list(capacites), list(entrepots) + [FICTIF_ENTREPOT],
                        list(demandes) + [offre - dem], np.hstack([c, np.zeros((len(usines), 1))]), "entrepot")
    if dem > offre + 1e-9:
        return Probleme(list(usines) + [FICTIF_USINE], list(capacites) + [dem - offre], list(entrepots),
                        list(demandes), np.vstack([c, np.zeros((1, len(entrepots)))]), "usine")
    return Probleme(list(usines), list(capacites), list(entrepots), list(demandes), c)


def penalites(c: np.ndarray):
    """Pénalités demandes (sur la ligne) et capacités (sur la colonne)."""
    m, n = c.shape
    pd_, pc = np.zeros((m, n)), np.zeros((m, n))
    for i in range(m):
        for j in range(n):
            sub_j = [c[i, k] for k in range(n) if k != j and c[i, k] >= c[i, j]]
            sub_i = [c[k, j] for k in range(m) if k != i and c[k, j] >= c[i, j]]
            pd_[i, j] = min(sub_j) - c[i, j] if sub_j else 0.0   # le plus cher -> « - »
            pc[i, j] = min(sub_i) - c[i, j] if sub_i else 0.0
    return pd_, pc


def methode_penalites(pb: Probleme):
    c = pb.couts
    pd_, pc = penalites(c)
    pg = pd_ + pc
    reste_cap, reste_dem = list(pb.capacites), list(pb.demandes)
    actif = np.ones(c.shape, bool)
    plan = np.zeros(c.shape)
    journal = []
    while actif.any():
        # pénalité globale max ; égalité -> coût le plus faible, puis ordre du tableau
        g, _, i, j = max((pg[i, j], -c[i, j], -i, -j) for i, j in zip(*np.nonzero(actif)))
        i, j = -i, -j
        q = min(reste_cap[i], reste_dem[j])
        plan[i, j] += q
        reste_cap[i] -= q
        reste_dem[j] -= q
        barre = []
        if reste_cap[i] <= 1e-9:
            actif[i, :] = False
            barre.append(f"ligne {pb.usines[i]} (capacité épuisée)")
        if reste_dem[j] <= 1e-9:
            actif[:, j] = False
            barre.append(f"colonne {pb.entrepots[j]} (demande satisfaite)")
        journal.append({
            "Étape": len(journal) + 1, "Usine": pb.usines[i], "Entrepôt": pb.entrepots[j],
            "Pénalité globale": g, "Coût unitaire": c[i, j], "Quantité": q,
            "Coût": q * c[i, j], "On barre": " + ".join(barre),
        })
    return plan, (pd_, pc, pg), journal


# --------------------------------------------------------------------------- #
def _base_initiale(plan, c):
    """Cellules de base (m+n-1), complétées par des zéros si le plan est dégénéré."""
    m, n = plan.shape
    parent = list(range(m + n))

    def rac(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    base = set()
    for i, j in zip(*np.nonzero(plan > 1e-9)):
        base.add((i, j))
        parent[rac(i)] = rac(m + j)
    for _, i, j in sorted((c[i, j], i, j) for i in range(m) for j in range(n)):
        if len(base) == m + n - 1:
            break
        if rac(i) != rac(m + j):
            base.add((i, j))
            parent[rac(i)] = rac(m + j)
    return base


def _potentiels(base, c, m, n):
    u, v = [None] * m, [None] * n
    u[0] = 0.0
    modif = True
    while modif:
        modif = False
        for i, j in base:
            if u[i] is not None and v[j] is None:
                v[j] = c[i, j] - u[i]; modif = True
            elif v[j] is not None and u[i] is None:
                u[i] = c[i, j] - v[j]; modif = True
    return np.array(u, float), np.array(v, float)


def _cycle(base, i0, j0, m):
    """Chemin dans l'arbre de base de la ligne i0 à la colonne j0."""
    adj = {}
    for i, j in base:
        adj.setdefault(("r", i), []).append(("c", j))
        adj.setdefault(("c", j), []).append(("r", i))
    pile, vus, prec = [("r", i0)], {("r", i0)}, {}
    while pile:
        x = pile.pop()
        if x == ("c", j0):
            break
        for y in adj.get(x, []):
            if y not in vus:
                vus.add(y); prec[y] = x; pile.append(y)
    chemin, x = [("c", j0)], ("c", j0)
    while x != ("r", i0):
        x = prec[x]; chemin.append(x)
    chemin.reverse()                     # r_i0, c_., r_., ..., c_j0
    cellules = []
    for a, b in zip(chemin, chemin[1:]):
        r, k = (a, b) if a[0] == "r" else (b, a)
        cellules.append((r[1], k[1]))
    # cycle : (i0,j0) +, puis en remontant depuis c_j0 : -, +, -, ...
    signes = [((i0, j0), +1)]
    for k, cell in enumerate(reversed(cellules)):
        signes.append((cell, -1 if k % 2 == 0 else +1))
    return signes


def optimiser_potentiels(pb: Probleme, plan: np.ndarray, max_iter: int = 200):
    c = pb.couts
    m, n = c.shape
    x = plan.copy()
    base = _base_initiale(x, c)
    iterations = []
    for _ in range(max_iter):
        u, v = _potentiels(base, c, m, n)
        d = c - u[:, None] - v[None, :]
        for i, j in base:
            d[i, j] = 0.0
        i0, j0 = np.unravel_index(np.argmin(d), d.shape)
        if d[i0, j0] >= -1e-9:
            return x, iterations, (u, v), d, True
        cyc = _cycle(base, i0, j0, m)
        moins = [cell for cell, s in cyc if s < 0]
        theta = min(x[cell] for cell in moins)
        sortante = min((cell for cell in moins if abs(x[cell] - theta) < 1e-9), key=lambda cl: c[cl])
        for cell, s in cyc:
            x[cell] += s * theta
        base.add((i0, j0)); base.discard(sortante)
        iterations.append({
            "Itération": len(iterations) + 1,
            "Cellule entrante": f"{pb.usines[i0]} → {pb.entrepots[j0]}",
            "Coût réduit": d[i0, j0], "Quantité déplacée": theta,
            "Cellule sortante": f"{pb.usines[sortante[0]]} → {pb.entrepots[sortante[1]]}",
            "Gain": -d[i0, j0] * theta, "Coût total": float((x * c).sum()),
        })
    return x, iterations, (u, v), d, False


# --------------------------------------------------------------------------- #
def resoudre(usines, capacites, entrepots, demandes, couts, couts_production=None,
             optimiser: bool = False) -> Resultat:
    c = np.asarray(couts, float)
    if couts_production is not None:          # coût total unitaire = production + transport
        c = c + np.asarray(couts_production, float)[:, None]
    pb = equilibrer(usines, capacites, entrepots, demandes, c)
    plan, (pd_, pc, pg), journal = methode_penalites(pb)
    cout = float((plan * pb.couts).sum())
    res = Resultat(pb, plan, cout, pd_, pc, pg, journal, plan.copy(), cout)
    plan_opt, its, pot, d, _ = optimiser_potentiels(pb, plan)
    res.plan_optimal, res.cout_optimal = plan_opt, float((plan_opt * pb.couts).sum())
    res.iterations_modi, res.potentiels, res.couts_reduits = its, pot, d
    res.penalites_optimal = len(its) == 0
    if optimiser:
        res.plan, res.cout_total = plan_opt, res.cout_optimal
    return res
