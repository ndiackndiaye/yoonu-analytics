"""Fonctions de traitement de données (sans interface) - Yoonu Analytics."""
import html
import io
import re
import unicodedata

import pandas as pd


def liste_feuilles(fichier):
    return pd.ExcelFile(io.BytesIO(fichier.getvalue())).sheet_names


def charger_fichier(fichier, feuille=None):
    """Lit un CSV (séparateur et encodage détectés) ou un fichier Excel."""
    contenu = fichier.getvalue()
    if fichier.name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(contenu), sheet_name=feuille or 0)
    erreur = None
    for encodage in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(contenu), sep=None, engine="python", encoding=encodage)
        except UnicodeDecodeError as e:
            erreur = e
    raise ValueError(f"Impossible de lire le fichier : {erreur}")


def resume_qualite(df):
    cellules = df.shape[0] * df.shape[1]
    manquantes = int(df.isna().sum().sum())
    return {
        "lignes": df.shape[0],
        "colonnes": df.shape[1],
        "manquantes": manquantes,
        "pct_manquantes": (manquantes / cellules * 100) if cellules else 0.0,
        "doublons": int(df.duplicated().sum()),
        "numeriques": len(df.select_dtypes("number").columns),
    }


def tableau_colonnes(df):
    n = len(df)
    return pd.DataFrame({
        "Colonne": df.columns,
        "Type": [str(t) for t in df.dtypes],
        "Manquants": df.isna().sum().values,
        "% manquants": (df.isna().sum().values / n * 100).round(1) if n else 0,
        "Valeurs uniques": df.nunique().values,
    })


def normaliser_nom(nom):
    texte = unicodedata.normalize("NFKD", str(nom)).encode("ascii", "ignore").decode()
    texte = re.sub(r"[^a-zA-Z0-9]+", "_", texte).strip("_").lower()
    return texte or "colonne"


def nettoyer(df, espaces=True, doublons=True, colonnes_vides=True, noms=False,
             remplir_num="Aucun", remplir_txt="Aucun", colonnes_dates=()):
    """Applique les options choisies. Retourne (nouveau_df, journal)."""
    df = df.copy()
    journal = []
    if noms:
        df.columns = [normaliser_nom(c) for c in df.columns]
        # évite les doublons de noms après normalisation
        vus, uniques = {}, []
        for c in df.columns:
            vus[c] = vus.get(c, 0) + 1
            uniques.append(c if vus[c] == 1 else f"{c}_{vus[c]}")
        df.columns = uniques
        journal.append("Noms de colonnes normalisés.")
        colonnes_dates = [normaliser_nom(c) for c in colonnes_dates]
    if espaces:
        for c in df.select_dtypes(include=["object", "string"]).columns:
            df[c] = df[c].apply(lambda v: v.strip() if isinstance(v, str) else v)
            df[c] = df[c].replace("", pd.NA)
        journal.append("Espaces inutiles supprimés, textes vides traités comme manquants.")
    if colonnes_vides:
        vides = [c for c in df.columns if df[c].isna().all()]
        if vides:
            df = df.drop(columns=vides)
            journal.append(f"Colonnes entièrement vides supprimées : {', '.join(map(str, vides))}.")
    for c in colonnes_dates:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce", dayfirst=True)
            journal.append(f"Colonne « {c} » convertie en date (jour/mois/année).")
    if doublons:
        avant = len(df)
        df = df.drop_duplicates()
        if avant - len(df):
            journal.append(f"{avant - len(df)} ligne(s) en double supprimée(s).")
    if remplir_num != "Aucun":
        for c in df.select_dtypes("number").columns:
            if df[c].isna().any():
                valeur = {"Médiane": df[c].median(), "Moyenne": df[c].mean(), "Zéro": 0}[remplir_num]
                df[c] = df[c].fillna(valeur)
        journal.append(f"Valeurs numériques manquantes remplacées ({remplir_num.lower()}).")
    if remplir_txt != "Aucun":
        for c in df.select_dtypes(include=["object", "string"]).columns:
            if df[c].isna().any():
                if remplir_txt == "Valeur la plus fréquente" and not df[c].mode().empty:
                    df[c] = df[c].fillna(df[c].mode().iloc[0])
                else:
                    df[c] = df[c].fillna("Non renseigné")
        journal.append("Textes manquants remplacés.")
    return df, journal


def rapport_html(df, titre, figures_html):
    """Rapport HTML autonome (ouvrable dans un navigateur, imprimable en PDF)."""
    q = resume_qualite(df)
    num = df.select_dtypes("number")
    stats = num.describe().T.round(2).to_html(classes="t") if not num.empty else "<p>Aucune colonne numérique.</p>"
    cols = tableau_colonnes(df).to_html(index=False, classes="t")
    apercu = df.head(10).to_html(index=False, classes="t")
    graphiques = "".join(f"<div class='g'>{f}</div>" for f in figures_html) or "<p>Aucun graphique ajouté.</p>"
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titre)}</title><style>
body{{font-family:Segoe UI,Helvetica,Arial,sans-serif;color:#1F2A27;max-width:1000px;margin:2rem auto;padding:0 1rem}}
h1{{color:#0F4C3A}} h2{{color:#0F4C3A;border-bottom:2px solid #8A8F94;padding-bottom:4px;margin-top:2rem}}
.k{{display:flex;gap:12px;flex-wrap:wrap}} .k div{{background:#F5F6F3;padding:10px 16px;border-radius:8px}} .k b{{display:block;font-size:1.4rem;color:#0F4C3A}}
table.t{{border-collapse:collapse;font-size:.85rem;width:100%}} .t th,.t td{{border:1px solid #D5D8D2;padding:4px 8px;text-align:left}} .t th{{background:#F5F6F3}}
.w{{overflow-x:auto}} .g{{margin:1rem 0}} footer{{margin-top:3rem;color:#6B7075;font-size:.8rem}}
</style></head><body>
<h1>{html.escape(titre)}</h1>
<h2>Qualité des données</h2>
<div class="k"><div><b>{q['lignes']:,}</b>lignes</div><div><b>{q['colonnes']}</b>colonnes</div>
<div><b>{q['pct_manquantes']:.1f} %</b>de valeurs manquantes</div><div><b>{q['doublons']}</b>doublons</div></div>
<div class="w">{cols}</div>
<h2>Statistiques descriptives</h2><div class="w">{stats}</div>
<h2>Visualisations</h2>{graphiques}
<h2>Aperçu des données</h2><div class="w">{apercu}</div>
<footer>Rapport généré par Yoonu Data.</footer></body></html>"""
