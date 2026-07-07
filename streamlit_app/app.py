"""
Analyseur de Bilan Sanguin — Édition Maroc
--------------------------------------------
Pipeline en deux étapes (via Groq / Llama 3.3 70B) :
  1) Extraction structurée (JSON) des valeurs du bilan + statut HIGH/LOW/NORMAL
  2) Résumé de santé + plan alimentaire marocain (aliments à éviter / à privilégier)
"""

import os
import re
import json
from datetime import datetime

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

# ------------------------------------------------------------------------------------
# Configuration de la page
# ------------------------------------------------------------------------------------
st.set_page_config(
    page_title="Analyseur de Bilan Sanguin — Maroc",
    page_icon="🩺",
    layout="wide",
)

# ------------------------------------------------------------------------------------
# Vérification de la clé API (échec propre plutôt qu'une stack trace)
# ------------------------------------------------------------------------------------
if not os.getenv("GROQ_API_KEY"):
    st.error(
        "🔑 Clé API Groq introuvable. Ajoute `GROQ_API_KEY=ta_cle` dans un fichier "
        "`.env` à la racine du projet, puis relance l'application."
    )
    st.stop()


@st.cache_resource(show_spinner=False)
def get_llm(temperature: float = 0.0):
    return ChatGroq(model="llama-3.3-70b-versatile", temperature=temperature)


# ------------------------------------------------------------------------------------
# Style — thème inspiré des zelliges marocains
# ------------------------------------------------------------------------------------
ZELLIGE_DOTS = "".join(
    f'<span style="background:{"#E3A857" if i % 2 else "#1E7E77"}"></span>'
    for i in range(18)
)

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Reem+Kufi:wght@400..700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap');

:root {{
    --bg: #171310;
    --surface: #221C17;
    --surface-alt: #2A231D;
    --border: #3A2F26;
    --text: #EFE7DA;
    --text-muted: #B8A995;
    --teal: #1E7E77;
    --saffron: #E3A857;
    --henna: #C1442D;
    --blue: #4E7EA0;
    --olive: #6F8F5B;
}}

html, body, [class*="css"] {{ font-family: 'IBM Plex Sans', sans-serif; }}

.stApp {{ background: var(--bg); color: var(--text); }}

.app-header {{ text-align: center; padding: 8px 0 0 0; }}
.app-header .eyebrow {{
    color: var(--saffron);
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.78rem;
    letter-spacing: 3px;
    text-transform: uppercase;
}}
.app-header h1 {{
    font-family: 'Reem Kufi', sans-serif !important;
    font-size: 2.3rem;
    margin: 4px 0 2px 0;
    color: var(--text);
}}
.app-header p {{ color: var(--text-muted); font-size: 0.95rem; margin-bottom: 4px; }}

.zellige-divider {{ display: flex; justify-content: center; margin: 10px 0 26px 0; }}
.zellige-divider span {{
    width: 12px; height: 12px; margin: 0 -1px;
    transform: rotate(45deg); display: inline-block;
}}

.scroll-box {{
    height: 260px;
    overflow-y: auto;
    padding: 14px 18px;
    border: 1px solid var(--border);
    border-radius: 10px;
    background-color: var(--surface);
    font-size: 0.92rem;
    line-height: 1.65;
}}
.scroll-box p, .scroll-box li {{ color: var(--text); }}
.scroll-box:empty::before {{
    content: "En attente d'une analyse…";
    color: var(--text-muted);
    font-style: italic;
}}

.section-label {{ font-size: 1.05rem; font-weight: 600; margin-bottom: 8px; color: var(--text); }}

.disclaimer {{
    border-left: 3px solid var(--henna);
    background: var(--surface-alt);
    padding: 10px 14px;
    border-radius: 6px;
    font-size: 0.82rem;
    color: var(--text-muted);
    margin-top: 10px;
}}

.stButton>button {{
    background: var(--henna) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}}
.stButton>button:hover {{ background: var(--saffron) !important; color: #171310 !important; }}

.stTabs [data-baseweb="tab"] {{ font-family: 'IBM Plex Sans', sans-serif; color: var(--text-muted); }}
.stTabs [aria-selected="true"] {{ color: var(--saffron) !important; }}

div[data-testid="stMetric"] {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 6px;
}}

section[data-testid="stSidebar"] {{
    background: var(--surface-alt);
    border-right: 1px solid var(--border);
}}
</style>
""",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------------------------
# En-tête
# ------------------------------------------------------------------------------------
st.markdown(
    f"""
<div class="app-header">
    <div class="eyebrow">Santé &amp; Nutrition</div>
    <h1>🩺 Analyseur de Bilan Sanguin</h1>
    <p>Un diagnostic clair et un plan alimentaire marocain, en quelques secondes.</p>
</div>
<div class="zellige-divider">{ZELLIGE_DOTS}</div>
""",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------------------------
# Barre latérale
# ------------------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### ℹ️ À propos")
    st.write(
        "Cet outil utilise un modèle de langage (Llama 3.3 70B) pour "
        
    )
    st.markdown("### 🌡️ Paramètres avancés")
    temperature = st.slider(
        "Créativité du plan alimentaire",
        0.0, 1.0, 0.0, 0.1,
        help="0 = strictement factuel, 1 = suggestions plus créatives.",
    )
    st.markdown(
        '<div class="disclaimer">⚠️ Cet outil est fourni à titre informatif '
        "uniquement et ne remplace en aucun cas l'avis d'un professionnel de "
        "santé. Consulte ton médecin pour toute décision médicale.</div>",
        unsafe_allow_html=True,
    )

# ------------------------------------------------------------------------------------
# Fonctions utilitaires — parsing robuste des réponses du LLM
# ------------------------------------------------------------------------------------
def clean_json_block(raw: str) -> str:
    """Retire d'éventuelles balises ```json autour de la réponse."""
    return re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()


def parse_extraction(raw: str):
    """Parse la réponse JSON de l'étape 1. Renvoie None si le format est invalide."""
    try:
        data = json.loads(clean_json_block(raw))
        if isinstance(data, list) and data:
            return data
    except (json.JSONDecodeError, TypeError):
        pass
    return None


def split_diet_response(raw: str):
    """Découpe la réponse de l'étape 2 sur des marqueurs peu ambigus."""
    if "###PLAN###" in raw:
        before, after = raw.split("###PLAN###", 1)
        summary = before.replace("###RESUME###", "").strip()
        diet = after.strip()
        return summary, diet
    return raw.strip(), ""


STATUS_STYLES = {
    "HIGH": "background-color:#3a2018; color:#f2a65a; font-weight:600;",
    "LOW": "background-color:#1c2f3d; color:#7fc4e0; font-weight:600;",
    "NORMAL": "background-color:#1c3324; color:#8fd19e; font-weight:600;",
}


def style_status(val):
    return STATUS_STYLES.get(str(val).upper(), "")


def apply_status_style(df):
    """Compatible avec les différentes versions de pandas (map vs applymap)."""
    styler = df.style
    try:
        return styler.map(style_status, subset=["Statut"])
    except AttributeError:
        return styler.applymap(style_status, subset=["Statut"])


# ------------------------------------------------------------------------------------
# Mise en page principale
# ------------------------------------------------------------------------------------
left_col, right_col = st.columns([1, 1], gap="large")

with left_col:
    st.markdown('<div class="section-label">📄 Bilan sanguin</div>', unsafe_allow_html=True)
    input_tab, upload_tab = st.tabs(["✍️ Coller le texte", "📁 Importer un fichier"])

    pasted_text = ""
    uploaded_text = ""

    with input_tab:
        pasted_text = st.text_area(
            label="Colle ton bilan ici",
            height=420,
            placeholder="Colle ici le contenu de ton bilan sanguin...",
            label_visibility="collapsed",
        )

    with upload_tab:
        uploaded_file = st.file_uploader("Fichier .txt", type=["txt"], label_visibility="collapsed")
        if uploaded_file is not None:
            # encoding explicite pour éviter les problèmes d'accents (é, %, -) sous Windows
            uploaded_text = uploaded_file.read().decode("utf-8", errors="replace")
            st.text_area("Aperçu du fichier importé", uploaded_text, height=350, disabled=True)

    blood_report = (uploaded_text or pasted_text).strip()
    analyze_clicked = st.button("🔍 Analyser", type="primary", use_container_width=True)

with right_col:
    st.markdown('<div class="section-label">🩸 Valeurs extraites</div>', unsafe_allow_html=True)
    table_placeholder = st.empty()
    metrics_placeholder = st.empty()

    st.markdown('<div class="section-label">📋 Résumé de santé</div>', unsafe_allow_html=True)
    health_box = st.empty()
    health_box.markdown('<div class="scroll-box"></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-label">🍽️ Plan alimentaire marocain</div>', unsafe_allow_html=True)
    diet_box = st.empty()
    diet_box.markdown('<div class="scroll-box"></div>', unsafe_allow_html=True)

    download_placeholder = st.empty()

# ------------------------------------------------------------------------------------
# Pipeline d'analyse
# ------------------------------------------------------------------------------------
if analyze_clicked:
    if not blood_report:
        st.warning("Merci de coller ou d'importer un bilan sanguin avant de lancer l'analyse.")
    else:
        llm = get_llm(temperature)
        extracted_data = None
        extracted_raw = ""
        health_summary = ""
        diet_plan = ""

        with st.status("Analyse en cours...", expanded=True) as status:
            try:
                # --- Étape 1 : extraction structurée ---
                status.write("Étape 1 — Extraction des valeurs...")
                extraction_prompt = f"""
Tu es un assistant d'extraction de données médicales.

À partir du bilan sanguin ci-dessous, extrais TOUTES les valeurs mesurées et
classe chacune comme HIGH, LOW ou NORMAL selon les valeurs de référence
indiquées dans le rapport.

Réponds UNIQUEMENT avec un tableau JSON valide (aucun texte autour, aucune
balise markdown), où chaque élément a exactement ces clés :
"analyse", "valeur", "statut", "reference".

Bilan sanguin :
{blood_report}
"""
                extraction_response = llm.invoke(extraction_prompt)
                extracted_raw = extraction_response.content
                extracted_data = parse_extraction(extracted_raw)

                # --- Étape 2 : résumé + plan alimentaire marocain ---
                status.write("Étape 2 — Résumé de santé et plan alimentaire...")
                diet_prompt = f"""
Tu es un(e) nutritionniste clinique spécialisé(e) dans l'alimentation
marocaine traditionnelle (tajine, couscous, harira, khobz complet, huile
d'olive, thé à la menthe, fruits secs, etc.).

À partir de l'analyse du bilan sanguin ci-dessous :
1. Rédige un résumé de santé en 4 à 5 phrases, en langage simple et rassurant.
2. Propose un plan alimentaire marocain pratique en deux sections
   UNIQUEMENT : Aliments à éviter, puis Aliments à privilégier. N'ajoute
   aucune autre section.

Respecte EXACTEMENT ce format, sans rien ajouter avant ou après :
###RESUME###
<résumé>
###PLAN###
<plan alimentaire>

Analyse du bilan sanguin :
{extracted_raw}
"""
                diet_response = llm.invoke(diet_prompt)
                health_summary, diet_plan = split_diet_response(diet_response.content)

                status.update(label="Analyse terminée ✅", state="complete")
            except Exception as exc:
                status.update(label="Échec de l'analyse ❌", state="error")
                st.error(f"Une erreur est survenue lors de l'appel au modèle : {exc}")
                st.stop()

        # --- Affichage du tableau des valeurs extraites ---
        if extracted_data:
            df = pd.DataFrame(extracted_data).rename(columns={
                "analyse": "Analyse", "valeur": "Valeur",
                "statut": "Statut", "reference": "Référence",
            })
            table_placeholder.dataframe(
                apply_status_style(df), use_container_width=True, hide_index=True
            )

            counts = df["Statut"].astype(str).str.upper().value_counts()
            c1, c2, c3 = metrics_placeholder.columns(3)
            c1.metric("🔴 Élevé", int(counts.get("HIGH", 0)))
            c2.metric("🔵 Faible", int(counts.get("LOW", 0)))
            c3.metric("🟢 Normal", int(counts.get("NORMAL", 0)))
        else:
            table_placeholder.warning(
                "Le modèle n'a pas renvoyé un JSON exploitable. Voici sa réponse brute :"
            )
            table_placeholder.markdown(
                f'<div class="scroll-box">{extracted_raw}</div>', unsafe_allow_html=True
            )

        # --- Résumé & plan alimentaire ---
        health_box.markdown(f'<div class="scroll-box">{health_summary}</div>', unsafe_allow_html=True)
        diet_box.markdown(
            f'<div class="scroll-box">{diet_plan or "Non disponible."}</div>',
            unsafe_allow_html=True,
        )

        # --- Rapport téléchargeable ---
        report_text = "\n".join([
            "RAPPORT D'ANALYSE - BILAN SANGUIN",
            f"Genere le {datetime.now().strftime('%d/%m/%Y a %H:%M')}",
            "",
            "RESUME DE SANTE",
            "----------------",
            health_summary,
            "",
            "PLAN ALIMENTAIRE MAROCAIN",
            "--------------------------",
            diet_plan or "Non disponible.",
        ])
        download_placeholder.download_button(
            "⬇️ Télécharger le rapport",
            data=report_text.encode("utf-8"),
            file_name=f"rapport_bilan_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True,
        )