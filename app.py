"""Yoonu Analytics - application d'analyse de données (version 1).

Lancer en local :  streamlit run app.py
Les fichiers importés restent en mémoire pendant la session et ne sont pas enregistrés sur le serveur.
"""
import base64
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

import analytics as an

PALETTE = ["#0F4C3A", "#8A8F94", "#2E7D5B", "#B8BDC1", "#5E9C84", "#4A4F54"]

st.set_page_config(page_title="Yoonu Analytics", page_icon="📈", layout="wide")
components.html(
    "<script>const d=window.parent.document.documentElement;"
    "d.lang='fr';d.setAttribute('translate','no');</script>",
    height=0,
)


def logo_html():
    chemin = Path(__file__).parent / "assets" / "logo.svg"
    if not chemin.exists():
        return ""
    b64 = base64.b64encode(chemin.read_bytes()).decode()
    return f'<img src="data:image/svg+xml;base64,{b64}" style="width:100%;border-radius:8px" alt="Yoonu Data">'


if logo_html():
    st.sidebar.markdown(logo_html(), unsafe_allow_html=True)
else:
    st.sidebar.title("Yoonu Data")
st.sidebar.markdown("**Analytics** : importe, nettoie, explore, rapporte.")

fichier = st.sidebar.file_uploader("Importer un fichier (CSV ou Excel)", type=["csv", "xlsx", "xls"])
st.title("Analyse de données")

if fichier is None:
    st.info("Importe un fichier CSV ou Excel dans le menu de gauche pour commencer. Les données restent dans ta session et ne sont pas enregistrées.")
    st.stop()

feuille = None
if fichier.name.lower().endswith((".xlsx", ".xls")):
    feuilles = an.liste_feuilles(fichier)
    feuille = st.sidebar.selectbox("Feuille", feuilles) if len(feuilles) > 1 else feuilles[0]

cle = f"{fichier.name}|{fichier.size}|{feuille}"
if st.session_state.get("cle") != cle:
    try:
        st.session_state["brut"] = an.charger_fichier(fichier, feuille)
    except Exception as e:
        st.error(f"Lecture impossible : {e}. Vérifie que le fichier n'est pas protégé ou corrompu.")
        st.stop()
    st.session_state.update(cle=cle, propre=None, journal=[], figures=[])

brut = st.session_state["brut"]
df = st.session_state["propre"] if st.session_state["propre"] is not None else brut
if st.session_state["propre"] is not None:
    st.sidebar.success("Version nettoyée en cours d'utilisation.")
    if st.sidebar.button("Revenir aux données brutes"):
        st.session_state.update(propre=None, journal=[], figures=[])
        st.rerun()

onglets = st.tabs(["Aperçu", "Qualité", "Nettoyage", "Statistiques", "Visualisations", "Rapport"])

# ---- Aperçu
with onglets[0]:
    q = an.resume_qualite(df)
    a, b, c, d = st.columns(4)
    a.metric("Lignes", f"{q['lignes']:,}".replace(",", " "))
    b.metric("Colonnes", q["colonnes"])
    c.metric("Colonnes numériques", q["numeriques"])
    d.metric("Valeurs manquantes", f"{q['pct_manquantes']:.1f} %")
    st.dataframe(df.head(100), use_container_width=True)

# ---- Qualité
with onglets[1]:
    q = an.resume_qualite(df)
    st.markdown(f"**{q['doublons']}** ligne(s) en double, **{q['manquantes']}** cellule(s) vide(s).")
    st.dataframe(an.tableau_colonnes(df), use_container_width=True, hide_index=True)
    if q["doublons"] or q["manquantes"]:
        st.caption("Va dans l'onglet « Nettoyage » pour corriger ces points.")

# ---- Nettoyage
with onglets[2]:
    st.markdown("Choisis les corrections à appliquer. Tes données brutes ne sont jamais modifiées : tu peux revenir en arrière.")
    c1, c2 = st.columns(2)
    espaces = c1.checkbox("Supprimer les espaces inutiles dans les textes", value=True)
    doublons = c1.checkbox("Supprimer les lignes en double", value=True)
    vides = c1.checkbox("Supprimer les colonnes entièrement vides", value=True)
    noms = c1.checkbox("Normaliser les noms de colonnes (minuscules, sans accents)", value=False)
    num = c2.selectbox("Valeurs numériques manquantes", ["Aucun", "Médiane", "Moyenne", "Zéro"])
    txt = c2.selectbox("Textes manquants", ["Aucun", "Valeur la plus fréquente", "Non renseigné"])
    dates = st.multiselect("Colonnes à convertir en dates (jour/mois/année)", list(brut.columns))
    if st.button("Appliquer le nettoyage", type="primary"):
        propre, journal = an.nettoyer(brut, espaces, doublons, vides, noms, num, txt, dates)
        st.session_state.update(propre=propre, journal=journal, figures=[])
        st.rerun()
    if st.session_state["journal"]:
        st.success("Nettoyage appliqué :")
        for ligne in st.session_state["journal"]:
            st.write("- " + ligne)
        st.download_button("Télécharger les données nettoyées (CSV)",
                           df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="donnees_nettoyees.csv", mime="text/csv")

# ---- Statistiques
with onglets[3]:
    numeriques = df.select_dtypes("number")
    if numeriques.empty:
        st.info("Aucune colonne numérique détectée. Vérifie les types dans l'onglet « Qualité ».")
    else:
        st.subheader("Colonnes numériques")
        st.dataframe(numeriques.describe().T.round(2), use_container_width=True)
    textes = df.select_dtypes(exclude=["number", "datetime"]).columns.tolist()
    if textes:
        st.subheader("Colonnes catégorielles")
        col = st.selectbox("Colonne", textes)
        freq = df[col].value_counts(dropna=False).head(20).reset_index()
        freq.columns = [col, "Effectif"]
        st.dataframe(freq, use_container_width=True, hide_index=True)

# ---- Visualisations
with onglets[4]:
    num_cols = df.select_dtypes("number").columns.tolist()
    cat_cols = df.select_dtypes(exclude=["number", "datetime"]).columns.tolist()
    date_cols = df.select_dtypes("datetime").columns.tolist()
    type_graphique = st.selectbox("Type de graphique", [
        "Histogramme", "Barres (catégorie)", "Nuage de points", "Courbe dans le temps",
        "Boîte à moustaches", "Corrélations"])
    fig = None
    if type_graphique == "Histogramme" and num_cols:
        x = st.selectbox("Variable", num_cols)
        fig = px.histogram(df, x=x, nbins=30, color_discrete_sequence=PALETTE)
    elif type_graphique == "Barres (catégorie)" and cat_cols:
        cat = st.selectbox("Catégorie", cat_cols)
        mesure = st.selectbox("Mesure", ["Nombre de lignes"] + num_cols)
        if mesure == "Nombre de lignes":
            d = df[cat].value_counts().head(20).reset_index()
            d.columns = [cat, "Valeur"]
        else:
            agg = st.selectbox("Calcul", ["Somme", "Moyenne", "Médiane"])
            fonction = {"Somme": "sum", "Moyenne": "mean", "Médiane": "median"}[agg]
            d = df.groupby(cat)[mesure].agg(fonction).sort_values(ascending=False).head(20).reset_index()
            d.columns = [cat, "Valeur"]
        fig = px.bar(d, x=cat, y="Valeur", color_discrete_sequence=PALETTE)
    elif type_graphique == "Nuage de points" and len(num_cols) >= 2:
        x = st.selectbox("Axe X", num_cols)
        y = st.selectbox("Axe Y", [c for c in num_cols if c != x])
        couleur = st.selectbox("Couleur (optionnel)", ["Aucune"] + cat_cols)
        fig = px.scatter(df, x=x, y=y, color=None if couleur == "Aucune" else couleur,
                         color_discrete_sequence=PALETTE)
    elif type_graphique == "Courbe dans le temps" and date_cols and num_cols:
        dc = st.selectbox("Colonne de dates", date_cols)
        mesure = st.selectbox("Mesure", num_cols)
        freq = st.selectbox("Regrouper par", ["Jour", "Semaine", "Mois"])
        code = {"Jour": "D", "Semaine": "W", "Mois": "MS"}[freq]
        d = df.dropna(subset=[dc]).set_index(dc)[mesure].resample(code).sum().reset_index()
        fig = px.line(d, x=dc, y=mesure, markers=True, color_discrete_sequence=PALETTE)
    elif type_graphique == "Boîte à moustaches" and num_cols:
        y = st.selectbox("Variable", num_cols)
        groupe = st.selectbox("Grouper par (optionnel)", ["Aucun"] + cat_cols)
        fig = px.box(df, y=y, x=None if groupe == "Aucun" else groupe, color_discrete_sequence=PALETTE)
    elif type_graphique == "Corrélations" and len(num_cols) >= 2:
        fig = px.imshow(df[num_cols].corr().round(2), text_auto=True, zmin=-1, zmax=1,
                        color_continuous_scale=["#8A8F94", "#FFFFFF", "#0F4C3A"])
    else:
        st.info("Ce graphique demande des colonnes qui ne sont pas disponibles. Pour les dates, convertis d'abord une colonne dans l'onglet « Nettoyage ».")
    if fig is not None:
        fig.update_layout(margin=dict(t=30, b=10))
        st.plotly_chart(fig, use_container_width=True)
        if st.button("Ajouter ce graphique au rapport"):
            st.session_state["figures"].append(fig.to_html(full_html=False, include_plotlyjs="cdn"))
            st.success(f"Graphique ajouté ({len(st.session_state['figures'])} au total).")

# ---- Rapport
with onglets[5]:
    titre = st.text_input("Titre du rapport", value=f"Rapport d'analyse : {fichier.name}")
    st.caption(f"{len(st.session_state['figures'])} graphique(s) sélectionné(s). Ajoute-en depuis l'onglet « Visualisations ».")
    if st.button("Générer le rapport"):
        st.session_state["rapport"] = an.rapport_html(df, titre, st.session_state["figures"])
    if st.session_state.get("rapport"):
        st.download_button("Télécharger le rapport (HTML)", st.session_state["rapport"].encode("utf-8"),
                           file_name="rapport_yoonu.html", mime="text/html")
        st.caption("Ouvre le fichier dans ton navigateur, puis Imprimer > Enregistrer au format PDF si le client le souhaite.")
