<div align="center">

<img src="assets/header.svg" alt="Analyseur de Bilan Sanguin, Édition Maroc : un bilan lu ligne par ligne, chaque valeur reçoit son statut" width="100%">

# 🩺 Analyseur de Bilan Sanguin — Édition Maroc

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-Orchestration-1C3C3C?logo=langchain&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-Groq%20Llama%203.3%2070B-F55036)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)
![Type](https://img.shields.io/badge/Usage-Portfolio%20%2F%20Pédagogique-lightgrey)
[![Licence MIT](https://img.shields.io/badge/Licence-MIT-E3A857)](LICENSE)

**[🎯 Aperçu](#-aperçu) · [✨ Fonctionnalités](#-fonctionnalités) · [🏗️ Pipeline](#️-architecture-du-pipeline) · [💡 Exemple](#-exemple-de-sortie) · [⚙️ Stack](#️-stack-technique) · [🚀 Installation](#-installation)**

**[▶️ Utilisation](#️-utilisation) · [📂 Structure](#-structure-du-projet) · [⚠️ Limites](#️-limites--avertissement) · [🚧 À venir](#-pistes-damélioration) · [🫖 Auteur et licence](#-le-thé-est-servi)**

</div>

> Pipeline LLM en deux étapes qui extrait automatiquement les valeurs anormales d'un bilan sanguin et génère un résumé de santé accompagné d'un plan alimentaire personnalisé, adapté aux habitudes alimentaires marocaines (tajine, couscous, harira, huile d'olive, thé à la menthe...).

> ⚠️ **Outil pédagogique / portfolio** — ne réalise aucun diagnostic médical et ne remplace en aucun cas l'avis d'un professionnel de santé. Voir [Limites & avertissement](#️-limites--avertissement).

---

## 🎯 Aperçu

Deux façons d'utiliser le projet :

| Point d'entrée | Description |
|---|---|
| **[`streamlit_app/app.py`](streamlit_app/app.py)** | Application interactive Streamlit — coller ou importer un bilan, obtenir résultats et plan alimentaire en quelques secondes |
| **[`blood_work_analysis.ipynb`](blood_work_analysis.ipynb)** | Notebook d'exploration montrant le pipeline étape par étape (prompts, parsing, structure de sortie) |

---

## ✨ Fonctionnalités

- **Extraction structurée (JSON)** de chaque valeur du bilan, avec statut `HIGH` / `LOW` / `NORMAL` déterminé à partir des normes indiquées dans le rapport lui-même
- **Résumé de santé** en langage simple et non technique
- **Plan alimentaire marocain** en deux sections claires : aliments à éviter / aliments à privilégier
- **Interface Streamlit** : copier-coller ou import de fichier `.txt`, tableau coloré par statut, export du rapport final en `.txt`
- **Gestion des erreurs** : vérification de la clé API au démarrage, messages d'erreur explicites en cas d'échec d'appel au modèle

---

## 🏗️ Architecture du pipeline

```mermaid
flowchart LR
    A["🩸 Bilan sanguin<br/>texte brut"] --> B["Étape 1<br/>Extraction par le LLM"]
    B -- "JSON strict" --> C["analyse · valeur<br/>statut · reference"]
    C --> T["📊 Tableau coloré<br/>HIGH / LOW / NORMAL"]
    C --> D["Étape 2<br/>Résumé et plan<br/>par le LLM"]
    D -- "RESUME" --> R["📋 Résumé de santé"]
    D -- "PLAN" --> P["🍽 Plan alimentaire<br/>marocain"]
    R --> X["⬇ Rapport .txt"]
    P --> X
```

**Point clé** par rapport à une première version du projet : les deux étapes s'appuient sur des **formats de sortie explicites et peu ambigus** — JSON strict pour l'étape 1, marqueurs `###RESUME###` / `###PLAN###` pour l'étape 2 — plutôt que sur un découpage de texte libre. Cela rend le parsing beaucoup plus fiable et évite de dépendre d'heuristiques fragiles sur la réponse brute du modèle.

---

## 💡 Exemple de sortie

Dans le bilan fictif fourni ([`blood_work.txt`](blood_work.txt)), **4 valeurs sur 15** sortent des normes du laboratoire :

| Analyse | Valeur | Norme | Statut |
|---|---|---|---|
| Cholestérol total | 238 mg/dL | < 200 | 🔴 HIGH |
| Cholestérol LDL | 162 mg/dL | < 100 | 🔴 HIGH |
| Cholestérol HDL | 36 mg/dL | > 40 | 🔵 LOW |
| Triglycérides | 188 mg/dL | < 150 | 🔴 HIGH |

<details>
<summary><b>🍽️ Goûter un extrait du plan alimentaire généré</b></summary>

**À éviter**
- Les aliments frits et gras, tels que les samoussas et les beignets
- Les boissons sucrées et les jus de fruits industriels

**À privilégier**
- Les céréales complètes, comme le khobz complet et le couscous intégral
- Les poissons gras et les viandes blanches, comme le poisson grillé et le poulet rôti

Rapport complet : [`rapport_bilan_20260707_1035.txt`](rapport_bilan_20260707_1035.txt)

</details>

<details>
<summary><b>🧾 Voir le format JSON de l'étape 1</b></summary>

Format JSON produit par l'étape 1 pour chaque valeur du bilan (schéma illustratif — données fictives) :

```json
{
  "analyse": "Cholestérol LDL",
  "valeur": "1.65 g/L",
  "statut": "HIGH",
  "reference": "0.00 - 1.60 g/L"
}
```

L'étape 2 consomme l'ensemble de ces objets pour produire un résumé et un plan alimentaire structurés autour des marqueurs `###RESUME###` / `###PLAN###`, que l'application Streamlit sépare ensuite pour l'affichage en tableau et en sections dédiées.

</details>

---

## ⚙️ Stack technique

<details>
<summary><b>🧰 Déplier la stack complète</b></summary>

| Composant | Rôle |
|---|---|
| Python 3.12 | Langage principal |
| LangChain + langchain-groq | Orchestration du pipeline LLM |
| Groq (Llama 3.3 70B) | Modèle de langage utilisé pour les deux étapes |
| Streamlit | Interface web interactive |
| pandas | Traitement et affichage tabulaire des résultats |
| python-dotenv | Gestion de la clé API via un fichier `.env` |

</details>

---

## 🚀 Installation

```bash
git clone https://github.com/amine-LabsCraft/health_analysis.git
cd health_analysis

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
```

Crée un fichier `.env` à la racine du projet :

```
GROQ_API_KEY=ta_cle_api_groq
```

> Une clé API Groq gratuite peut être obtenue sur [console.groq.com](https://console.groq.com).

---

## ▶️ Utilisation

### Interface Streamlit

```bash
streamlit run streamlit_app/app.py
```

Colle un bilan sanguin (ou importe le fichier `blood_work.txt` fourni en exemple), clique sur **Analyser**, et récupère le tableau des valeurs, le résumé de santé, le plan alimentaire, ainsi qu'un rapport téléchargeable.

### Notebook

```bash
jupyter notebook blood_work_analysis.ipynb
```

Utile pour comprendre ou modifier le pipeline étape par étape (prompts, parsing, structure de sortie) sans passer par l'interface.

---

## 📂 Structure du projet

<details>
<summary><b>🗂️ Déplier l'arborescence</b></summary>

```
├── streamlit_app/
│   └── app.py                   # Application Streamlit
├── blood_work_analysis.ipynb    # Notebook pipeline (exploration)
├── blood_work.txt               # Exemple de bilan sanguin (données fictives)
├── rapport_bilan_*.txt          # Exemple de rapport généré
├── assets/                      # Bannières animées du README
├── requirements.txt
├── LICENSE                      # Licence MIT
└── README.md
```

</details>

---

## ⚠️ Limites & avertissement

Ce projet est un **outil pédagogique / portfolio**. Il ne réalise aucun diagnostic médical et ne remplace en aucun cas l'avis d'un professionnel de santé. Les données du fichier `blood_work.txt` sont fictives.

Autres limites connues :

- Le parsing JSON de l'étape 1 dépend de la qualité de la réponse du modèle ; en cas de réponse malformée, l'application affiche la réponse brute en secours plutôt que de planter.
- Le modèle (`llama-3.3-70b-versatile` via Groq) peut évoluer ou être déprécié ; vérifier la disponibilité du modèle sur la [documentation Groq](https://console.groq.com/docs/models).

---

## 🚧 Pistes d'amélioration

- [ ] Support de bilans sanguins au format PDF ou image (OCR)
- [ ] Historique des analyses (base de données locale)
- [ ] Interface multilingue (arabe / anglais / français)
- [ ] Tests unitaires sur les fonctions de parsing (`parse_extraction`, `split_diet_response`)
- [ ] Validation des sorties JSON avec un schéma (ex. Pydantic) plutôt qu'un simple `json.loads`

---

## 🫖 Le thé est servi

<div align="center">

<img src="assets/signature.svg" alt="Une théière remplit un verre de thé. Servi par Amine Ait Ali, Data &amp; AI Engineer. Tampon : licence MIT." width="100%">

<br>

| 🍽️ Au menu | |
|:---|:---|
| **Le plat** | Analyseur de Bilan Sanguin, Édition Maroc |
| **Le chef** | **Amine Ait Ali**, Data & AI Engineer |
| **Les adresses** | [GitHub](https://github.com/amine-LabsCraft) · [portfolio](https://amine-aitali-5752.netlify.app/) |
| **La recette** | Projet sous [licence MIT](LICENSE) : reprends-la, modifie-la, partage-la, en gardant la notice de copyright |
| **À noter** | Se déguste sans ordonnance, mais ne remplace pas ton médecin |

<br>

<a href="https://github.com/amine-LabsCraft"><img src="https://img.shields.io/badge/GitHub-amine--LabsCraft-181717?style=for-the-badge&logo=github" alt="GitHub : amine-LabsCraft"></a>
<a href="https://amine-aitali-5752.netlify.app/"><img src="https://img.shields.io/badge/Portfolio-Amine_Ait_Ali-1E7E77?style=for-the-badge&logo=netlify&logoColor=white" alt="Portfolio d'Amine Ait Ali"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/Licence-MIT-E3A857?style=for-the-badge" alt="Licence MIT"></a>

<sub>Le projet t'a plu ? Laisse une ⭐ en pourboire. Bssaha !</sub>

</div>
