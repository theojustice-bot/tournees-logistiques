"""
A4.7 – Projet Recherche Opérationnelle / Supply Chain
Outil d'aide à la décision : optimisation des flux usines -> entrepôts
par la méthode des pénalités (cellule par cellule).

Lancer :  streamlit run app.py
"""
import io
import json

import numpy as np
import pandas as pd
import streamlit as st

from flux import donnees, geo
from flux.carte import construire_carte, fmt
from flux.penalites import FICTIF_ENTREPOT, FICTIF_USINE, resoudre

st.set_page_config(page_title="Optimisation des flux logistiques", page_icon="🏭", layout="wide")
ss = st.session_state
COLS_U = ["Usine", "Latitude", "Longitude", "Capacité", "Coût production"]
COLS_E = ["Entrepôt", "Latitude", "Longitude", "Demande"]


# =========================================================================== #
#  État
# =========================================================================== #
def charger(usines, entrepots, couts):
    ss.usines_src = usines.reset_index(drop=True)
    ss.entrepots_src = entrepots.reset_index(drop=True)
    ss.couts_src = couts.astype(float)
    for k in ("usines", "entrepots", "couts"):
        ss.pop(k, None)
    for v in ("ver_u", "ver_e", "ver_c"):
        ss[v] = ss.get(v, 0) + 1


if "usines_src" not in ss:
    charger(*donnees.annexe())


def afficher_html(html: str, hauteur: int):
    """st.iframe (Streamlit récent) ; repli sur components.html (anciennes versions)."""
    if hasattr(st, "iframe"):
        st.iframe(html, height=hauteur)
    else:
        import streamlit.components.v1 as components
        components.html(html, height=hauteur)


def localiser(nom: str):
    for ville, c in donnees.VILLES.items():
        if ville.lower() == nom.strip().lower():
            return c
    try:
        return geo.geocoder(nom)
    except Exception:
        return None


def noms(df, col):
    s = df[col].dropna().astype(str).str.strip()
    return [x for x in s if x]


def aligner(m: pd.DataFrame, lignes, colonnes) -> pd.DataFrame:
    """Garde les coûts connus quand on ajoute / renomme / supprime un site."""
    if len(m.index) == len(lignes) and list(m.index) != lignes:
        m = m.set_axis(lignes, axis=0)
    if len(m.columns) == len(colonnes) and list(m.columns) != colonnes:
        m = m.set_axis(colonnes, axis=1)
    return m.reindex(index=lignes, columns=colonnes).astype(float)


# =========================================================================== #
#  Barre latérale
# =========================================================================== #
with st.sidebar:
    st.title("🏭 Flux logistiques")
    st.caption("A4.7 – Projet RO / Supply Chain\nMéthode des pénalités")

    jeu = st.selectbox("Jeu de données", list(donnees.JEUX))
    if st.button("📄 Charger ce jeu de données", width="stretch"):
        charger(*donnees.JEUX[jeu]()); st.rerun()
    if st.button("🗑️ Partir d'un scénario vide", width="stretch"):
        charger(pd.DataFrame(columns=COLS_U), pd.DataFrame(columns=COLS_E), pd.DataFrame()); st.rerun()

    st.subheader("Unités")
    unite = st.text_input("Unité de quantité", "unités")
    devise = st.text_input("Devise", "€")

    st.subheader("Options de calcul")
    avec_prod = st.checkbox("Inclure les coûts de production", value=False,
                            help="Coût unitaire total = coût de production de l'usine + coût de transport.")
    optimiser = st.checkbox("Optimiser le plan (méthode des potentiels)", value=False,
                            help="La méthode des pénalités donne une très bonne solution, mais pas toujours "
                                 "l'optimum. Cette option l'améliore jusqu'au coût minimal exact.")

    st.subheader("Scénario")
    fichier = st.file_uploader("Importer un scénario (.json)", type="json")
    if fichier is not None and ss.get("dernier_import") != fichier.file_id:
        js = json.load(fichier)
        charger(pd.DataFrame(js["usines"]), pd.DataFrame(js["entrepots"]), pd.DataFrame(js["couts"]))
        ss.dernier_import = fichier.file_id
        st.rerun()


# =========================================================================== #
st.title("Outil d'aide à la décision — optimisation des flux logistiques")
t_sites, t_couts, t_plan, t_calcul = st.tabs(
    ["🏭 Usines & entrepôts", "💶 Coûts", "🗺️ Plan de distribution", "🧮 Détail du calcul"])

with t_sites:
    def bloc_ajout(cle, label_qte, col_nom, src):
        with st.form(f"ajout_{cle}", clear_on_submit=True):
            a, b, c = st.columns([4, 2, 1.3])
            nom = a.text_input(f"Ville ou adresse ({cle})", placeholder="ex. Hambourg, Casablanca…")
            q = b.number_input(label_qte, min_value=0.0, step=1000.0, format="%.0f")
            c.write(""); c.write("")
            if c.form_submit_button("➕ Ajouter", width="stretch") and nom:
                pos = localiser(nom)
                if not pos:
                    st.error(f"« {nom} » introuvable : ajoute-le dans le tableau avec ses coordonnées.")
                    return
                ligne = {col_nom: nom.strip(), "Latitude": pos[0], "Longitude": pos[1], label_qte: q}
                if cle == "usine":
                    ligne["Coût production"] = 0.0
                ss[src] = pd.concat([ss[src.replace("_src", "")], pd.DataFrame([ligne])], ignore_index=True)
                ss["ver_u" if cle == "usine" else "ver_e"] += 1
                st.rerun()

    st.subheader("🔵 Usines (offre)")
    bloc_ajout("usine", "Capacité", "Usine", "usines_src")
    cfg_u = {"Latitude": st.column_config.NumberColumn(format="%.4f"),
             "Longitude": st.column_config.NumberColumn(format="%.4f"),
             "Capacité": st.column_config.NumberColumn(f"Capacité ({unite})", min_value=0, format="%.0f"),
             "Coût production": st.column_config.NumberColumn(f"Coût de production ({devise}/{unite})",
                                                              min_value=0, format="%.2f")}
    ss.usines = st.data_editor(ss.usines_src, key=f"u{ss.ver_u}", num_rows="dynamic", width="stretch",
                               column_config=cfg_u)
    if not avec_prod:
        st.caption("La colonne « Coût de production » n'est prise en compte que si l'option "
                   "« Inclure les coûts de production » est cochée (barre latérale).")

    st.subheader("🔴 Entrepôts (demande)")
    bloc_ajout("entrepôt", "Demande", "Entrepôt", "entrepots_src")
    ss.entrepots = st.data_editor(
        ss.entrepots_src, key=f"e{ss.ver_e}", num_rows="dynamic", width="stretch",
        column_config={"Latitude": st.column_config.NumberColumn(format="%.4f"),
                       "Longitude": st.column_config.NumberColumn(format="%.4f"),
                       "Demande": st.column_config.NumberColumn(f"Demande ({unite})", min_value=0, format="%.0f")})
    st.caption("Tableaux modifiables : double-clic pour éditer, ligne vide en bas pour ajouter, "
               "case à gauche + 🗑️ pour supprimer.")

# --------------------------------------------------------------------------- #
usines_df = ss.usines.dropna(subset=["Usine"]).assign(Usine=lambda d: d["Usine"].astype(str).str.strip())
usines_df = usines_df[usines_df["Usine"] != ""]
entrepots_df = ss.entrepots.dropna(subset=["Entrepôt"]).assign(Entrepôt=lambda d: d["Entrepôt"].astype(str).str.strip())
entrepots_df = entrepots_df[entrepots_df["Entrepôt"] != ""]
L_u, L_e = usines_df["Usine"].tolist(), entrepots_df["Entrepôt"].tolist()
doublons = sorted({x for x in L_u if L_u.count(x) > 1} | {x for x in L_e if L_e.count(x) > 1})

if not doublons and (list(ss.couts_src.index) != L_u or list(ss.couts_src.columns) != L_e):
    ss.couts_src = aligner(ss.get("couts", ss.couts_src), L_u, L_e); ss.ver_c += 1

offre, demande = usines_df["Capacité"].fillna(0).sum(), entrepots_df["Demande"].fillna(0).sum()
with t_sites:
    c1, c2, c3 = st.columns(3)
    c1.metric("Offre totale", f"{fmt(offre)} {unite}")
    c2.metric("Demande totale", f"{fmt(demande)} {unite}")
    if abs(offre - demande) < 1e-9:
        c3.success("Problème équilibré ✔")
    elif offre > demande:
        c3.info(f"Surplus de {fmt(offre - demande)} : un **entrepôt fictif** (coût 0) l'absorbera.")
    else:
        c3.warning(f"Pénurie de {fmt(demande - offre)} : une **usine fictive** (coût 0) représentera "
                   "la demande non satisfaite.")

with t_couts:
    st.subheader(f"Coûts unitaires de transport ({devise} par {unite})")
    st.caption("Ligne = usine, colonne = entrepôt.")
    if doublons:
        st.error(f"Noms en double : {', '.join(doublons)}.")
        couts = None
    else:
        edit = st.data_editor(ss.couts_src, key=f"c{ss.ver_c}", width="stretch",
                              column_config={c: st.column_config.NumberColumn(c, min_value=0, format="%.2f")
                                             for c in ss.couts_src.columns})
        couts = ss.couts = edit

    with st.expander("Aide à la saisie : estimer les coûts à partir de la distance"):
        a, b, c = st.columns(3)
        fixe = a.number_input(f"Coût fixe ({devise}/{unite})", 0.0, value=0.0)
        km = b.number_input(f"Coût par km ({devise}/{unite}/km)", 0.0, value=0.05, format="%.3f")
        vides = c.checkbox("Ne compléter que les cases vides", value=True)
        ok_coords = usines_df[["Latitude", "Longitude"]].notna().all(axis=None) and \
            entrepots_df[["Latitude", "Longitude"]].notna().all(axis=None)
        if st.button("📐 Estimer", disabled=not ok_coords or couts is None):
            est = pd.DataFrame(
                [[round(fixe + km * geo.haversine((u.Latitude, u.Longitude), (e.Latitude, e.Longitude)), 2)
                  for e in entrepots_df.itertuples()] for u in usines_df.itertuples()], index=L_u, columns=L_e)
            ss.couts_src = couts.where(couts.notna(), est) if vides else est
            ss.ver_c += 1; st.rerun()
        st.caption("Coût = coût fixe + coût/km × distance à vol d'oiseau. Utile si l'on n'a pas de grille tarifaire.")

    if couts is not None:
        st.download_button("⬇️ Télécharger la matrice des coûts (CSV)", couts.to_csv(sep=";").encode("utf-8-sig"),
                           "couts.csv", "text/csv")

# --------------------------------------------------------------------------- #
#  Validation + calcul
# --------------------------------------------------------------------------- #
erreurs = []
if doublons:
    erreurs.append("Des sites ont le même nom.")
if not L_u or not L_e:
    erreurs.append("Ajoute au moins une usine et un entrepôt.")
if couts is not None and L_u and L_e and couts.isna().any(axis=None):
    trous = [f"{u} → {e}" for u in L_u for e in L_e if pd.isna(couts.loc[u, e])]
    erreurs.append(f"Coûts manquants ({len(trous)}) : " + ", ".join(trous[:6]) + (" …" if len(trous) > 6 else ""))
if L_u and usines_df["Capacité"].isna().any():
    erreurs.append("Certaines usines n'ont pas de capacité.")
if L_e and entrepots_df["Demande"].isna().any():
    erreurs.append("Certains entrepôts n'ont pas de demande.")

res = None
if not erreurs:
    prod = usines_df["Coût production"].fillna(0).astype(float).values if avec_prod else None
    res = resoudre(L_u, usines_df["Capacité"].astype(float).tolist(), L_e,
                   entrepots_df["Demande"].astype(float).tolist(), couts.values, prod, optimiser)

if couts is not None:
    scen = {"usines": usines_df.to_dict(orient="records"), "entrepots": entrepots_df.to_dict(orient="records"),
            "couts": json.loads(couts.to_json())}
    st.sidebar.download_button("⬇️ Exporter le scénario (.json)", json.dumps(scen, ensure_ascii=False).encode(),
                               "scenario_flux.json", "application/json", width="stretch")


def liaisons_de(plan):
    out = []
    for i, u in enumerate(res.pb.usines):
        for j, e in enumerate(res.pb.entrepots):
            q = plan[i, j]
            if q > 1e-9:
                transport = 0.0 if FICTIF_USINE in (u,) or e == FICTIF_ENTREPOT else float(couts.loc[u, e])
                p = float(prod[i]) if (avec_prod and i < len(L_u)) else 0.0
                cu = res.pb.couts[i, j]
                out.append({"usine": u, "entrepot": e, "quantite": q, "cout_unitaire": cu,
                            "transport": transport, "production": p, "cout_total": q * cu})
    return out


# --------------------------------------------------------------------------- #
with t_plan:
    if erreurs:
        for e in erreurs:
            st.warning(e)
    else:
        liaisons = liaisons_de(res.plan)
        reelles = [l for l in liaisons if FICTIF_USINE not in l["usine"] and l["entrepot"] != FICTIF_ENTREPOT]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Coût total minimal" if optimiser else "Coût total (méthode des pénalités)",
                  f"{fmt(res.cout_total)} {devise}")
        k2.metric("Liaisons utilisées", len(reelles))
        k3.metric(f"Quantité expédiée ({unite})", fmt(sum(l["quantite"] for l in reelles)))
        if optimiser:
            gain = res.cout_penalites - res.cout_total
            k4.metric("Gain vs méthode des pénalités", f"{fmt(gain)} {devise}",
                      f"-{gain / res.cout_penalites:.1%}" if gain > 0 else "déjà optimal", delta_color="inverse")
        else:
            k4.metric("Coût minimal possible", f"{fmt(res.cout_optimal)} {devise}",
                      "plan déjà optimal ✔" if res.penalites_optimal
                      else f"-{(res.cout_total - res.cout_optimal) / res.cout_total:.1%} avec l'option « Optimiser »",
                      delta_color="off")

        st.markdown(f"**Plan de distribution** ({unite} expédiées de chaque usine vers chaque entrepôt)")
        plan_df = pd.DataFrame(res.plan, index=res.pb.usines, columns=res.pb.entrepots)
        st.dataframe(plan_df.style.format(lambda v: fmt(v) if v > 0 else "")
                     .map(lambda v: "background-color:#dbeafe;font-weight:600" if v > 0 else ""),
                     width="stretch")
        if res.pb.fictif:
            st.caption("Ligne / colonne fictive : quantité " + ("non produite (surplus des usines)"
                       if res.pb.fictif == "entrepot" else "non livrée (demande non satisfaite)") + ", coût 0.")

        tab = pd.DataFrame([{
            "Usine": l["usine"], "Entrepôt": l["entrepot"], f"Quantité ({unite})": l["quantite"],
            **({f"Transport ({devise}/u)": l["transport"], f"Production ({devise}/u)": l["production"]} if avec_prod else {}),
            f"Coût unitaire ({devise})": l["cout_unitaire"], f"Coût total ({devise})": l["cout_total"],
        } for l in liaisons])
        st.dataframe(tab.style.format({c: (lambda v: fmt(v)) for c in tab.columns if "Quantité" in c or "total" in c}
                                      | {c: "{:,.2f}" for c in tab.columns if "/u" in c or "unitaire" in c}),
                     hide_index=True, width="stretch")

        u_pos = {r.Usine: (r.Latitude, r.Longitude, r.Capacité) for r in usines_df.itertuples()
                 if pd.notna(r.Latitude) and pd.notna(r.Longitude)}
        e_pos = {r.Entrepôt: (r.Latitude, r.Longitude, r.Demande) for r in entrepots_df.itertuples()
                 if pd.notna(r.Latitude) and pd.notna(r.Longitude)}
        if len(u_pos) < len(L_u) or len(e_pos) < len(L_e):
            st.warning("Carte incomplète : certains sites n'ont pas de coordonnées.")
        carte = construire_carte(reelles, u_pos, e_pos, unite, devise)
        afficher_html(carte.get_root().render(), 600)

        d1, d2 = st.columns(2)
        d1.download_button("⬇️ Plan de distribution (CSV)", tab.to_csv(index=False, sep=";").encode("utf-8-sig"),
                           "plan_distribution.csv", "text/csv", width="stretch")
        buf = io.BytesIO(); carte.save(buf, close_file=False)
        d2.download_button("⬇️ Carte interactive (HTML)", buf.getvalue(), "carte_flux.html", "text/html",
                           width="stretch")

# --------------------------------------------------------------------------- #
with t_calcul:
    if erreurs:
        st.info("Complète les données pour afficher le détail du calcul.")
    else:
        pb = res.pb
        st.markdown(
            "**Méthode des pénalités (cellule par cellule)**\n"
            "- *Pénalité demande* de (usine i, entrepôt j) : écart entre c(i,j) et l'entrepôt de substitution "
            "de la même usine, **le moins cher parmi les plus chers** (0 si c'est déjà le plus cher).\n"
            "- *Pénalité capacité* : même chose avec l'usine de substitution du même entrepôt.\n"
            "- *Pénalité globale* = somme des deux. On **sature** la cellule de pénalité globale maximale "
            "(le « regret » le plus fort), puis on barre la ligne ou la colonne épuisée.")

        def grille(a, titre, fmt_=lambda v: f"{v:,.0f}".replace(",", " ")):
            st.markdown(f"**{titre}**")
            df = pd.DataFrame(a, index=pb.usines, columns=pb.entrepots)
            st.dataframe(df.style.format(fmt_), width="stretch")

        c1, c2 = st.columns(2)
        with c1:
            grille(pb.couts, f"Coûts unitaires ({devise})" + (" — production incluse" if avec_prod else ""))
            grille(res.pen_demandes, "Pénalités demandes (sur la ligne)")
        with c2:
            st.markdown("**Pénalités globales** (demande + capacité)")
            st.dataframe(pd.DataFrame(res.pen_globales, index=pb.usines, columns=pb.entrepots)
                         .style.format("{:,.0f}").background_gradient(cmap="Oranges", axis=None),
                         width="stretch")
            grille(res.pen_capacites, "Pénalités capacités (sur la colonne)")

        st.markdown("**Saturations successives**")
        j = pd.DataFrame(res.journal)
        st.dataframe(j.style.format({"Pénalité globale": "{:,.0f}", "Coût unitaire": "{:,.2f}",
                                     "Quantité": lambda v: fmt(v), "Coût": lambda v: fmt(v)}),
                     hide_index=True, width="stretch")
        calc = " + ".join(f"({r['Coût unitaire']:g} × {fmt(r['Quantité'])})" for r in res.journal if r["Quantité"] > 0)
        st.markdown(f"**Coût de transport** : C = {calc} = **{fmt(res.cout_penalites)} {devise}**")

        st.divider()
        st.markdown("### Ce plan est-il optimal ? — méthode des potentiels")
        st.caption("On associe un potentiel u(i) à chaque usine et v(j) à chaque entrepôt tels que "
                   "u(i) + v(j) = c(i,j) sur les liaisons utilisées (ce sont les **variables duales** du problème, "
                   "cf. cours Primal-Dual). Si tous les coûts réduits c(i,j) − u(i) − v(j) sont ≥ 0, "
                   "le plan est optimal ; sinon on fait entrer la cellule la plus négative et on recommence.")
        if res.penalites_optimal:
            st.success("Le plan obtenu par la méthode des pénalités est **optimal** : aucun coût réduit négatif.")
        else:
            st.warning(f"La méthode des pénalités donne {fmt(res.cout_penalites)} {devise}, mais le coût minimal "
                       f"exact est **{fmt(res.cout_optimal)} {devise}** "
                       f"(−{(res.cout_penalites - res.cout_optimal) / res.cout_penalites:.1%}). "
                       "La méthode des pénalités est une heuristique : très bonne, mais pas toujours optimale.")
            st.markdown("**Itérations d'amélioration** (cellule entrante, quantité déplacée le long du cycle)")
            st.dataframe(pd.DataFrame(res.iterations_modi).style.format(
                {"Coût réduit": "{:,.0f}", "Quantité déplacée": lambda v: fmt(v), "Gain": lambda v: fmt(v),
                 "Coût total": lambda v: fmt(v)}), hide_index=True, width="stretch")
            if not optimiser:
                st.markdown("**Plan optimal** (coche « Optimiser le plan » pour l'afficher sur la carte)")
                st.dataframe(pd.DataFrame(res.plan_optimal, index=pb.usines, columns=pb.entrepots)
                             .style.format(lambda v: fmt(v) if v > 0 else "")
                             .map(lambda v: "background-color:#dcfce7;font-weight:600" if v > 0 else ""),
                             width="stretch")
        u, v = res.potentiels
        st.markdown("**Potentiels à l'optimum**")
        st.dataframe(pd.concat([pd.DataFrame({"Site": pb.usines, "Type": "Usine u(i)", "Potentiel": u}),
                                pd.DataFrame({"Site": pb.entrepots, "Type": "Entrepôt v(j)", "Potentiel": v})])
                     .style.format({"Potentiel": "{:,.0f}"}), hide_index=True)
