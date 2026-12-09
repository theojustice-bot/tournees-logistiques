"""Carte Folium : usines en bleu, entrepôts en rouge, liaisons colorées d'épaisseur ∝ quantité."""
from __future__ import annotations

import folium

from .geo import arc

COULEURS = ["#16a34a", "#9333ea", "#ea580c", "#0d9488", "#db2777", "#ca8a04",
            "#4b5563", "#65a30d", "#7c3aed", "#a16207", "#be185d", "#0f766e"]


def fmt(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def construire_carte(liaisons: list[dict], usines: dict, entrepots: dict,
                     unite: str = "unités", devise: str = "€") -> folium.Map:
    """
    liaisons : dicts {usine, entrepot, quantite, cout_unitaire, cout_total}
    usines / entrepots : {nom: (lat, lon, valeur)} — capacité ou demande
    """
    pts = [(v[0], v[1]) for v in (*usines.values(), *entrepots.values())]
    m = folium.Map(location=[20, 0], zoom_start=2, tiles="OpenStreetMap", world_copy_jump=True)
    if pts:
        m.fit_bounds([[min(p[0] for p in pts), min(p[1] for p in pts)],
                      [max(p[0] for p in pts), max(p[1] for p in pts)]], padding=(30, 30))

    couleur_usine = {u: COULEURS[k % len(COULEURS)] for k, u in enumerate(usines)}
    qmax = max((l["quantite"] for l in liaisons), default=1) or 1

    flux = folium.FeatureGroup(name="Liaisons retenues")
    for l in sorted(liaisons, key=lambda l: -l["quantite"]):
        if l["usine"] not in usines or l["entrepot"] not in entrepots:
            continue
        a, b = usines[l["usine"]], entrepots[l["entrepot"]]
        info = (f"<b>{l['usine']} → {l['entrepot']}</b><br>"
                f"Quantité expédiée : {fmt(l['quantite'])} {unite}<br>"
                f"Coût unitaire : {l['cout_unitaire']:,.2f} {devise}<br>".replace(",", " ")
                + f"Coût total de la liaison : <b>{fmt(l['cout_total'])} {devise}</b>")
        folium.PolyLine(arc((a[0], a[1]), (b[0], b[1])), color=couleur_usine[l["usine"]],
                        weight=2 + 12 * l["quantite"] / qmax, opacity=0.75,
                        tooltip=folium.Tooltip(info, sticky=True)).add_to(flux)
    flux.add_to(m)

    g_u = folium.FeatureGroup(name="Usines (bleu)")
    for nom, (lat, lon, cap) in usines.items():
        folium.Marker([lat, lon], tooltip=f"🏭 Usine {nom} — capacité {fmt(cap)} {unite}",
                      icon=folium.Icon(color="blue", icon="industry", prefix="fa")).add_to(g_u)
    g_u.add_to(m)
    g_e = folium.FeatureGroup(name="Entrepôts (rouge)")
    for nom, (lat, lon, dem) in entrepots.items():
        folium.Marker([lat, lon], tooltip=f"📦 Entrepôt {nom} — demande {fmt(dem)} {unite}",
                      icon=folium.Icon(color="red", icon="warehouse", prefix="fa")).add_to(g_e)
    g_e.add_to(m)

    lignes = "".join(
        f'<div><span style="display:inline-block;width:14px;height:4px;background:{c};'
        f'margin-right:6px;vertical-align:middle"></span>Flux depuis {u}</div>'
        for u, c in couleur_usine.items() if any(l["usine"] == u for l in liaisons))
    m.get_root().html.add_child(folium.Element(
        '<div style="position:fixed;bottom:18px;left:18px;z-index:9999;background:white;'
        'padding:8px 10px;border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.3);font:12px sans-serif">'
        '<div>🔵 Usine &nbsp; 🔴 Entrepôt</div>' + lignes +
        '<div style="color:#666;margin-top:3px">Épaisseur du trait ∝ quantité</div></div>'))
    folium.LayerControl(collapsed=True).add_to(m)
    return m
