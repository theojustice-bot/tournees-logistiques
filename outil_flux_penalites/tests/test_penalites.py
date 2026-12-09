"""Tests : on retrouve les résultats du cours et de l'annexe.   Lancer : python -m pytest"""
import numpy as np

from flux.donnees import annexe, exemple_cours
from flux.penalites import FICTIF_ENTREPOT, FICTIF_USINE, resoudre


def lancer(jeu, **kw):
    u, e, c = jeu()
    return resoudre(u["Usine"].tolist(), u["Capacité"].tolist(), e["Entrepôt"].tolist(),
                    e["Demande"].tolist(), c.values, **kw)


def test_exemple_du_cours():
    """Cours « Algorithme des pénalités » : mêmes saturations, C = 5 689 000 €."""
    r = lancer(exemple_cours)
    ordre = [(j["Usine"], j["Entrepôt"], j["Quantité"]) for j in r.journal]
    assert ordre == [("Rennes", "Vertou", 9000), ("Cholet", "Rezé", 11000), ("Rennes", "Carquefou", 4000),
                     ("La Roche sur Yon", "Rezé", 4000), ("La Roche sur Yon", "St Herblain", 6000),
                     ("La Roche sur Yon", "Carquefou", 6000)]
    assert r.pen_globales[0, 2] == 71 and r.pen_globales[2, 0] == 63      # valeurs des diapos
    assert r.cout_total == 5_689_000


def test_annexe():
    """Annexe du sujet : même plan de distribution, coût = 38 280 000 €."""
    r = lancer(annexe)
    attendu = np.array([[7000, 0, 0, 0, 0, 0, 8000], [0, 0, 0, 15000, 0, 0, 12000],
                        [5000, 20000, 0, 0, 0, 0, 0], [0, 0, 0, 0, 30000, 20000, 0],
                        [13000, 0, 20000, 0, 0, 0, 0]])
    assert (r.plan == attendu).all()
    assert r.cout_total == 38_280_000


def test_optimisation_potentiels():
    """La méthode des potentiels atteint l'optimum exact (vérifié par programmation linéaire)."""
    assert lancer(annexe, optimiser=True).cout_total == 31_980_000
    assert lancer(exemple_cours, optimiser=True).cout_total == 5_263_000


def test_probleme_desequilibre():
    u, e, c = annexe()
    r = resoudre(u["Usine"].tolist(), [x + 1000 for x in u["Capacité"]], e["Entrepôt"].tolist(),
                 e["Demande"].tolist(), c.values)
    assert r.pb.entrepots[-1] == FICTIF_ENTREPOT and r.plan[:, -1].sum() == 5000
    r = resoudre(u["Usine"].tolist(), u["Capacité"].tolist(), e["Entrepôt"].tolist(),
                 [x + 1000 for x in e["Demande"]], c.values)
    assert r.pb.usines[-1] == FICTIF_USINE and r.plan[-1].sum() == 7000
    assert (r.plan.sum(axis=0) == np.array(e["Demande"]) + 1000).all()
