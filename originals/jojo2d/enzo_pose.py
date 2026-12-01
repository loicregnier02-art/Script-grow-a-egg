"""Construction : reperes anatomiques de la pose (canevas 1200x1800, tete = 180 px, ~8.2 tetes).
Courbe en C : torse a gauche, bassin pousse a droite (hanche d'appui haute), epaules contre-inclinees."""
J = {
    "head": (572, 212), "chin": (548, 302), "neck": (592, 348),
    "sR": (410, 392), "sL": (790, 410),
    "chest": (598, 470), "ribs": (618, 585), "navel": (652, 695),
    "hR": (612, 818), "hL": (772, 782), "pelvis": (690, 805),
    "kL": (792, 1148), "aL": (770, 1512), "tL": (850, 1570),
    "kR": (700, 1112), "aR": (642, 1478), "tR": (566, 1540),
    "eR": (296, 222), "wR": (452, 118),
    "eL": (905, 642), "wL": (992, 820),
}
