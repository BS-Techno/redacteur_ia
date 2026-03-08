# BS-Technologie | Veille Stratégique Innovation 2026

Cette application permet de faire une veille hebdomadaire sur les actualités dans les domaines suivants :

- Innovation technologique (informatique, IA, Web3)
- Investissement immobilier
- Rénovation immobilière

L'utilisateur peut sélectionner les articles à analyser et l'application génère un article structuré en français grâce à l'IA OpenAI.

---

## Prérequis

- Python >= 3.10
- Clés API :
  - NewsAPI : [https://newsapi.org](https://newsapi.org)
  - OpenAI : [https://platform.openai.com/](https://platform.openai.com/)

1---

python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

2 ---
pip install --upgrade pip
pip install openai customtkinter requests

