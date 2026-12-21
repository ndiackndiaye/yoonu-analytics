# Yoonu Analytics (version 1)

Importe un fichier CSV ou Excel, contrôle sa qualité, nettoie-le, explore-le et génère un rapport HTML.

## Installation en local
```bash
python -m venv .venv
# Windows : .venv\Scripts\activate    |    Mac/Linux : source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Déploiement gratuit (Streamlit Community Cloud)
1. Mets le dossier sur GitHub (dépôt privé ou public).
2. Va sur share.streamlit.io, connecte GitHub, choisis le dépôt et le fichier `app.py`.
3. Cette application ne stocke rien sur le serveur : elle convient bien au déploiement gratuit.
Limites : l'application se met en veille après une période sans visite, et les ressources (mémoire) sont limitées,
donc évite les fichiers de plusieurs centaines de Mo. Vérifie les conditions actuelles sur le site de Streamlit.

## Confidentialité
Les fichiers importés restent en mémoire pendant la session. Pour des données clientes sensibles, utilise l'application en local.
