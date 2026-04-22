# AI Document Matching Assistant

Application Python pour comparer plusieurs documents texte a un document de reference, calculer un score explicable, afficher des graphiques de comparaison, et enrichir l'analyse avec un LLM local via LM Studio.

Le projet fonctionne bien pour des cas comme :
- comparer plusieurs CV a une fiche de poste
- comparer plusieurs profils a une description
- comparer plusieurs textes a une reference commune

L'idee principale est simple : transformer des documents en texte, extraire des signaux utiles, calculer un score transparent, puis afficher des resultats faciles a comprendre.

## Fonctionnalites

- interface web avec Streamlit
- API avec FastAPI
- import de fichiers `.txt`, `.pdf`, `.docx`
- analyse par lot de plusieurs documents
- score de correspondance explicable
- score de confiance
- sous-scores par dimension
- graphiques de comparaison
- synthese optionnelle avec LLM local via LM Studio

## Comment ca marche

Le pipeline du projet est le suivant :

1. un document de reference est fourni
2. un ou plusieurs documents a comparer sont charges
3. les fichiers sont convertis en texte
4. le texte est parse pour detecter competences, outils, diplomes, experience et mots-cles
5. un moteur de scoring calcule un score global et des sous-scores
6. l'application affiche un classement, des ecarts et des graphiques
7. en option, un LLM local produit une synthese redigee

## Structure du projet

```text
ai_recruiter_assistant/
├── README.md
├── requirements.txt
├── app/
│   ├── streamlit_app.py
│   └── api.py
├── core/
│   ├── analyzer.py
│   ├── file_ingestion.py
│   ├── llm_client.py
│   ├── parser.py
│   ├── prompts.py
│   └── scorer.py
└── data/
    └── samples/
```

## Fichiers principaux

- [app/streamlit_app.py](app/streamlit_app.py) : interface utilisateur
- [app/api.py](app/api.py) : endpoints API
- [core/file_ingestion.py](core/file_ingestion.py) : lecture des fichiers
- [core/parser.py](core/parser.py) : extraction des signaux
- [core/scorer.py](core/scorer.py) : logique de scoring et d'explication
- [core/analyzer.py](core/analyzer.py) : orchestration globale
- [core/llm_client.py](core/llm_client.py) : integration LM Studio

## Logique de scoring

Le moteur de scoring est volontairement simple et explicable.

Dimensions utilisees :
- competences techniques
- outils et plateformes
- experience
- formation
- mots-cles

Le resultat renvoie notamment :
- un score global
- un score de confiance
- une decision
- des sous-scores par dimension
- les elements alignes
- les elements manquants
- une explication textuelle

Ce projet repose sur des regles transparentes, pas sur un modele de machine learning entraine.

## Graphiques disponibles

L'interface Streamlit affiche :
- comparaison du score et de la confiance entre documents
- comparaison des sous-scores par dimension
- couverture face au document de reference
- vue detaillee par document

## LLM local avec LM Studio

Le projet peut utiliser un modele local pour generer des syntheses plus naturelles.

Configuration par defaut :
- URL : `http://127.0.0.1:1234/v1`
- modele : `mistralai/mathstral-7b-v0.1`

Le LLM est optionnel.
Si LM Studio n'est pas lance, le coeur du projet continue de fonctionner sans cette partie.

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Lancer l'application

Interface Streamlit :

```bash
streamlit run app/streamlit_app.py
```

API FastAPI :

```bash
uvicorn app.api:app --reload
```

## Formats supportes

- `.txt`
- `.pdf`
- `.docx`

## Limites actuelles

- le parsing repose sur des listes de mots et des regles simples
- les PDF scannes sans texte extractible ne sont pas bien geres
- le systeme n'est pas un moteur semantique avance
- le score de confiance reste heuristique

## Cas d'usage

Ce repo peut servir comme base pour :
- un outil de matching de documents
- un prototype d'analyse explicable
- une interface de comparaison de profils ou de dossiers
- une demo d'integration LLM locale avec LM Studio

## Roadmap possible

- OCR pour PDF images
- anonymisation automatique des donnees sensibles
- export de rapports d'analyse
- prompts LLM structures en JSON
- persistance des analyses en base
- moteur de matching plus semantique
