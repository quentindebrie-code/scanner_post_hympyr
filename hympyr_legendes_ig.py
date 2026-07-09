"""
Hympyr Énergies — Assistant légendes & hashtags Instagram
-----------------------------------------------------------
Analyse un texte source (article, brief produit, brouillon de légende)
et propose :
  1. Les mots-clés métier à mettre en avant dans la légende
  2. Une sélection de hashtags (3 à 5, mix marque / produit / local)

Aucun appel API externe : extraction 100% locale (glossaire métier
maintenu en dur + YAKE pour la détection statistique complémentaire).

Déploiement : Streamlit Cloud (comme ficli-hympyr)
Dépendances : streamlit, yake (voir requirements.txt)
"""

import re
import unicodedata

import streamlit as st
import yake

# ============================================================
# 1. GLOSSAIRE MÉTIER — source de vérité, à enrichir directement ici
# ============================================================

PRODUITS = {
    "GNR (Gazole Non Routier)": {
        "alias": ["gnr", "gazole non routier", "gasoil non routier"],
        "hashtags": {
            "produit": ["#GNR", "#GazoleNonRoutier", "#CarburantAgricole"],
            "niche": ["#GNRagricole", "#CarburantBTP"],
        },
    },
    "Fioul domestique": {
        "alias": ["fioul domestique", "fioul", "chauffage fioul", "citerne fioul"],
        "hashtags": {
            "produit": ["#FioulDomestique", "#ChauffageFioul"],
            "niche": ["#LivraisonFioul", "#CuveFioul"],
        },
    },
    "Granulés bois": {
        "alias": ["granulés", "granulés de bois", "granulés bois", "pellets", "pellet"],
        "hashtags": {
            "produit": ["#GranulesBois", "#Pellets", "#ChauffageBois"],
            "niche": ["#EnergieRenouvelable", "#BoisEnergie"],
        },
    },
}

DEPARTEMENTS = {
    "Tarn": {
        "alias": ["tarn", "81", "albi", "castres"],
        "hashtags": ["#Tarn81", "#Albi", "#Occitanie"],
    },
    "Tarn-et-Garonne": {
        "alias": ["tarn-et-garonne", "tarn et garonne", "82", "montauban"],
        "hashtags": ["#TarnEtGaronne", "#Montauban", "#Occitanie"],
    },
    "Haute-Garonne": {
        "alias": ["haute-garonne", "haute garonne", "31", "toulouse"],
        "hashtags": ["#HauteGaronne31", "#Toulouse", "#Occitanie"],
    },
    "Aude": {
        "alias": ["aude", "11", "carcassonne"],
        "hashtags": ["#Aude11", "#Carcassonne", "#Occitanie"],
    },
    "Hautes-Pyrénées": {
        "alias": ["hautes-pyrénées", "hautes pyrenees", "65", "tarbes"],
        "hashtags": ["#HautesPyrenees", "#Tarbes", "#Occitanie"],
    },
}

HASHTAG_MARQUE = ["#HympyrEnergies"]

# Tokens de marque à exclure des suggestions YAKE (déjà couverts par le glossaire)
TOKENS_MARQUE = ["hympyr", "energies", "energie"]

# Bonnes pratiques 2026 : 3 à 5 hashtags ciblés > listes longues et génériques
MAX_HASHTAGS = 5
MAX_MOTS_CLES_YAKE = 5


# ============================================================
# 2. FONCTIONS D'ANALYSE
# ============================================================

def normaliser(texte: str) -> str:
    """Minuscules + suppression des accents, pour un matching robuste."""
    texte = texte.lower()
    texte = unicodedata.normalize("NFKD", texte)
    return "".join(c for c in texte if not unicodedata.combining(c))


def detecter_glossaire(texte: str, dico: dict) -> list:
    """Retourne les clés du dictionnaire dont un alias apparaît dans le texte (avec limites de mots)."""
    texte_norm = normaliser(texte)
    trouves = []
    for cle, infos in dico.items():
        for alias in infos["alias"]:
            alias_norm = normaliser(alias)
            pattern = r"\b" + re.escape(alias_norm) + r"\b"
            if re.search(pattern, texte_norm):
                trouves.append(cle)
                break
    return trouves


def extraire_mots_cles_yake(texte: str, deja_detectes: list, top: int = 10) -> list:
    """Extraction statistique complémentaire (YAKE, 100% local, sans API)."""
    try:
        extracteur = yake.KeywordExtractor(lan="fr", n=2, top=top, dedupLim=0.7)
        candidats = extracteur.extract_keywords(texte)
    except Exception:
        return []

    deja_norm = {normaliser(m) for m in deja_detectes}
    resultats = []
    for mot, score in sorted(candidats, key=lambda x: x[1]):
        mot_norm = normaliser(mot)
        if any(t in mot_norm for t in TOKENS_MARQUE):
            continue
        if mot_norm in deja_norm or any(mot_norm in d or d in mot_norm for d in deja_norm):
            continue
        if len(mot_norm) < 3:
            continue
        resultats.append(mot)
        if len(resultats) >= MAX_MOTS_CLES_YAKE:
            break
    return resultats


def construire_hashtags(produits_detectes: list, departements_detectes: list) -> list:
    """Assemble une sélection de hashtags : 1 marque + produit(s) + local, plafonnée à MAX_HASHTAGS."""
    selection = list(HASHTAG_MARQUE)

    for p in produits_detectes:
        for tag in PRODUITS[p]["hashtags"]["produit"]:
            if tag not in selection:
                selection.append(tag)
                break

    for d in departements_detectes:
        for tag in DEPARTEMENTS[d]["hashtags"]:
            if tag not in selection:
                selection.append(tag)
                break

    for p in produits_detectes:
        for tag in PRODUITS[p]["hashtags"]["niche"]:
            if len(selection) >= MAX_HASHTAGS:
                break
            if tag not in selection:
                selection.append(tag)

    return selection[:MAX_HASHTAGS]


# ============================================================
# 3. INTERFACE STREAMLIT
# ============================================================

st.set_page_config(page_title="Hympyr — Légendes Instagram", page_icon="📱", layout="centered")

st.title("📱 Assistant légendes & hashtags Instagram — Hympyr")
st.caption(
    "Colle un article, un brief produit ou un brouillon de légende. "
    "L'outil détecte les termes métier à mettre en avant et propose une sélection de hashtags "
    "(3 à 5, conformément aux pratiques 2026 : au-delà, l'algorithme n'accorde plus de valeur ajoutée mesurable). "
    "Aucune donnée n'est envoyée à un service externe."
)

if "historique_hashtags" not in st.session_state:
    st.session_state.historique_hashtags = []

texte_source = st.text_area(
    "Texte source",
    height=220,
    placeholder="Ex : Hympyr Énergies livre du GNR pour les professionnels agricoles du Tarn...",
)

col1, _ = st.columns([1, 3])
with col1:
    analyser = st.button("🔍 Analyser", type="primary", use_container_width=True)

if analyser:
    if not texte_source.strip():
        st.warning("Colle d'abord un texte à analyser.")
    else:
        produits_detectes = detecter_glossaire(texte_source, PRODUITS)
        departements_detectes = detecter_glossaire(texte_source, DEPARTEMENTS)
        glossaire_detecte = produits_detectes + departements_detectes

        mots_yake = extraire_mots_cles_yake(texte_source, glossaire_detecte)
        hashtags = construire_hashtags(produits_detectes, departements_detectes)

        st.divider()
        st.subheader("✅ Mots-clés à mettre en avant dans la légende")

        if glossaire_detecte:
            st.markdown("**Termes métier détectés :** " + " · ".join(f"`{m}`" for m in glossaire_detecte))
        else:
            st.info("Aucun terme du glossaire métier (produits/départements) détecté dans ce texte.")

        if mots_yake:
            st.markdown(
                "**Autres mots-clés suggérés (extraction statistique) :** "
                + " · ".join(f"`{m}`" for m in mots_yake)
            )

        st.subheader("🏷️ Hashtags suggérés")
        st.code(" ".join(hashtags), language=None)

        if st.session_state.historique_hashtags and hashtags == st.session_state.historique_hashtags[-1]:
            st.warning(
                "⚠️ Cette sélection est identique à la précédente. "
                "Varie les hashtags de niche d'un post à l'autre plutôt que de réutiliser toujours le même set."
            )
        st.session_state.historique_hashtags.append(hashtags)

        with st.expander("Historique des sélections de cette session"):
            for i, h in enumerate(st.session_state.historique_hashtags, 1):
                st.text(f"{i}. {' '.join(h)}")

        st.divider()
        st.caption(
            "⚠️ Les volumes de publications par hashtag ne sont pas vérifiés en temps réel par cet outil — "
            "à contrôler ponctuellement via la recherche native Instagram pour t'assurer qu'ils sont toujours pertinents."
        )

st.divider()
with st.expander("ℹ️ Comment enrichir le glossaire / la banque de hashtags"):
    st.markdown(
        """
Le glossaire (produits, départements, hashtags associés) est défini en dur en haut de ce fichier,
dans les dictionnaires `PRODUITS` et `DEPARTEMENTS`.

Pour ajouter une ville desservie, un nouveau produit ou un hashtag : édite directement ces
dictionnaires. Pas de base de données, pas d'appel externe — tout reste versionné dans le repo,
comme le reste de tes outils.

**Limite à connaître :** l'historique des hashtags n'est conservé que pendant la session en cours
(mémoire du navigateur). Il n'est pas sauvegardé entre deux visites — si tu veux un vrai suivi
dans le temps des sets déjà utilisés, il faudra l'écrire dans un fichier ou une feuille externe.
        """
    )
