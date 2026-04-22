from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.analyzer import RecruiterAnalyzer
from core.file_ingestion import FileIngestionError, FileIngestor, LoadedDocument
from core.llm_client import LLMClientError, LLMConfig, LMStudioClient

st.set_page_config(page_title="Assistant IA de Recrutement", layout="wide")

analyzer = RecruiterAnalyzer()
ingestor = FileIngestor()


def build_component_chart_df(results: List) -> pd.DataFrame:
    rows = []
    for result in results:
        for component, score in result.component_scores.items():
            rows.append(
                {
                    "Candidat": result.candidate_name,
                    "Dimension": component,
                    "Score": score,
                }
            )
    return pd.DataFrame(rows)


def build_coverage_df(results: List) -> pd.DataFrame:
    rows = []
    for result in results:
        rows.append(
            {
                "Candidat": result.candidate_name,
                "Competences alignees": len(result.matched_skills),
                "Competences manquantes": len(result.missing_skills),
                "Outils alignes": len(result.matched_tools),
                "Mots-cles alignes": len(result.matched_keywords),
            }
        )
    return pd.DataFrame(rows)

st.title("Assistant IA de Recrutement")
st.caption("Preselection de CV par lot avec scoring explicable pour les recruteurs")

st.markdown(
    """
Ce mini-produit aide les equipes RH a :
- comparer plusieurs CV a une meme fiche de poste
- classer automatiquement les candidats
- comprendre la raison derriere chaque score
- garder la decision finale entre des mains humaines
"""
)

with st.expander("Pourquoi l'application est concue ainsi"):
    st.write(
        "Le recruteur fournit une seule fiche de poste car c'est la reference d'evaluation. "
        "Ensuite, il fournit plusieurs CV car la preselection reelle se fait par lot, pas un par un. "
        "L'application renvoie un classement avec des explications, car un score seul n'est pas suffisant dans un vrai processus de recrutement."
    )

st.subheader("1) Fiche de poste")
input_mode = st.radio(
    "Choisissez comment fournir la fiche de poste",
    ["Coller du texte", "Importer un fichier (.txt, .pdf, .docx)"],
    horizontal=True,
)

job_description = ""
job_doc: LoadedDocument | None = None

if input_mode == "Coller du texte":
    job_description = st.text_area(
        "Texte de la fiche de poste",
        height=220,
        placeholder="Collez la fiche de poste ici...",
    )
else:
    job_file = st.file_uploader(
        "Importer un fichier de fiche de poste",
        type=["txt", "pdf", "docx"],
        accept_multiple_files=False,
    )
    if job_file is not None:
        try:
            job_doc = ingestor.extract_text(job_file.name, job_file.getvalue())
            job_description = job_doc.text
            st.success(f"Fiche de poste chargee depuis {job_file.name}")
            with st.expander("Apercu du texte extrait"):
                st.text(job_description[:3000])
        except FileIngestionError as exc:
            st.error(str(exc))

st.subheader("2) Candidats")
candidate_mode = st.radio(
    "Choisissez comment fournir les CV",
    ["Importer des fichiers (.txt, .pdf, .docx)", "Coller du JSON manuellement"],
    horizontal=True,
)

candidate_docs: List[LoadedDocument] = []
manual_batch_input = ""

if candidate_mode == "Importer des fichiers (.txt, .pdf, .docx)":
    uploaded_candidate_files = st.file_uploader(
        "Importer un ou plusieurs CV",
        type=["txt", "pdf", "docx"],
        accept_multiple_files=True,
    )
    if uploaded_candidate_files:
        try:
            candidate_docs = ingestor.load_many(
                [(uploaded_file.name, uploaded_file.getvalue()) for uploaded_file in uploaded_candidate_files]
            )
            st.success(f"{len(candidate_docs)} CV charge(s)")
            preview_df = pd.DataFrame(
                [
                    {
                        "Candidat": doc.name,
                        "Format": doc.extension,
                        "Caracteres extraits": len(doc.text),
                    }
                    for doc in candidate_docs
                ]
            )
            st.dataframe(preview_df, use_container_width=True)
        except FileIngestionError as exc:
            st.error(str(exc))
else:
    st.write("Utilisez ce mode pour tester rapidement sans importer de fichiers.")
    example_format = {
        "Ali": "Python, SQL, Power BI, 2 ans d'experience en analyse de donnees, master en data science",
        "Maya": "Python, Tableau, Excel, machine learning, 1 an de stage, diplome en business analytics",
    }
    st.code(json.dumps(example_format, indent=2), language="json")
    manual_batch_input = st.text_area(
        "Candidats au format JSON",
        height=260,
        placeholder='{"Candidat A": "Texte du CV...", "Candidat B": "Texte du CV..."}',
    )

st.subheader("3) Option LLM local")
with st.expander("Configurer LM Studio / Mistral"):
    enable_llm = st.checkbox("Activer l'analyse LLM locale", value=False)
    llm_base_url = st.text_input("URL LM Studio", value="http://127.0.0.1:1234/v1")
    llm_model = st.text_input("Modele", value="mistralai/mathstral-7b-v0.1")
    llm_temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=0.2, step=0.1)
    llm_max_tokens = st.slider("Max tokens", min_value=200, max_value=1200, value=500, step=50)
    llm_top_candidates = st.slider(
        "Nombre de candidats a enrichir avec le LLM",
        min_value=1,
        max_value=5,
        value=2,
        step=1,
    )
    st.caption(
        "Le LLM local reste optionnel. Si LM Studio n'est pas lance, le scoring et les graphiques continuent de fonctionner."
    )

run = st.button("Analyser les candidats", type="primary")

if run:
    if not job_description.strip():
        st.error("Veuillez fournir une fiche de poste avant de lancer l'analyse.")
    else:
        try:
            cvs: Dict[str, str] = {}
            if candidate_mode == "Importer des fichiers (.txt, .pdf, .docx)":
                cvs = {doc.name: doc.text for doc in candidate_docs}
            else:
                cvs = json.loads(manual_batch_input) if manual_batch_input.strip() else {}

            if not cvs:
                st.error("Veuillez fournir au moins un CV candidat.")
                st.stop()

            results = analyzer.analyze_batch(job_description, cvs)
            job_parsed = analyzer.parser.parse(job_description)

            ranking_df = pd.DataFrame([
                {
                    "Candidat": r.candidate_name,
                    "Score": r.matching_score,
                    "Confiance": r.confidence_score,
                    "Decision": r.decision,
                }
                for r in results
            ])

            st.subheader("4) Classement")
            st.dataframe(ranking_df, use_container_width=True)
            st.bar_chart(ranking_df.set_index("Candidat")[["Score", "Confiance"]], use_container_width=True)

            st.subheader("5) Graphiques de comparaison")
            comparison_tab, components_tab, coverage_tab = st.tabs(
                ["Vue d'ensemble", "Sous-scores", "Couverture face au poste"]
            )

            with comparison_tab:
                st.write(
                    f"La fiche de poste contient {len(job_parsed.detected_skills)} competences detectees, "
                    f"{len(job_parsed.detected_tools)} outils et {len(job_parsed.detected_degrees)} signaux de formation."
                )
                st.bar_chart(ranking_df.set_index("Candidat")[["Score"]], use_container_width=True)

            with components_tab:
                component_chart_df = build_component_chart_df(results)
                st.dataframe(component_chart_df, use_container_width=True)
                pivot_df = component_chart_df.pivot(index="Candidat", columns="Dimension", values="Score")
                st.bar_chart(pivot_df, use_container_width=True)

            with coverage_tab:
                coverage_df = build_coverage_df(results)
                st.dataframe(coverage_df, use_container_width=True)
                st.bar_chart(
                    coverage_df.set_index("Candidat")[["Competences alignees", "Competences manquantes"]],
                    use_container_width=True,
                )
                st.bar_chart(
                    coverage_df.set_index("Candidat")[["Outils alignes", "Mots-cles alignes"]],
                    use_container_width=True,
                )

            st.subheader("Meilleur candidat")
            if results:
                top = results[0]
                st.success(f"{top.candidate_name} est actuellement classe numero 1 avec un score de {top.matching_score}/100.")

            llm_batch_summary = None
            llm_candidate_summaries: Dict[str, str] = {}
            llm_error = None

            if enable_llm:
                try:
                    llm_client = LMStudioClient(
                        LLMConfig(
                            base_url=llm_base_url,
                            model=llm_model,
                            temperature=llm_temperature,
                            max_tokens=llm_max_tokens,
                        )
                    )
                    with st.spinner("Generation des analyses LLM locales en cours..."):
                        llm_batch_summary = llm_client.generate_batch_summary(job_description, results)
                        for result in results[:llm_top_candidates]:
                            llm_candidate_summaries[result.candidate_name] = llm_client.generate_candidate_analysis(
                                job_description=job_description,
                                candidate_name=result.candidate_name,
                                cv_text=cvs[result.candidate_name],
                                result=result,
                            )
                except LLMClientError as exc:
                    llm_error = str(exc)

            st.subheader("6) Analyse detaillee")
            if enable_llm and llm_error:
                st.warning(llm_error)

            if llm_batch_summary:
                st.write("**Synthese comparative LLM**")
                st.write(llm_batch_summary)

            for result in results:
                with st.container(border=True):
                    st.markdown(f"### {result.candidate_name}")
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Score de correspondance", result.matching_score)
                    col2.metric("Score de confiance", result.confidence_score)
                    col3.metric("Decision", result.decision)

                    st.write("**Competences detectees**")
                    st.write(", ".join(result.detected_skills) if result.detected_skills else "Aucune competence claire detectee")

                    metrics_df = pd.DataFrame(
                        {
                            "Mesure": [
                                "Competences alignees",
                                "Competences manquantes",
                                "Outils alignes",
                                "Mots-cles alignes",
                            ],
                            "Valeur": [
                                len(result.matched_skills),
                                len(result.missing_skills),
                                len(result.matched_tools),
                                len(result.matched_keywords),
                            ],
                        }
                    )
                    st.bar_chart(metrics_df.set_index("Mesure"), use_container_width=True)

                    st.write("**Points forts**")
                    for item in result.strengths:
                        st.write(f"- {item}")

                    st.write("**Ecarts**")
                    for item in result.gaps:
                        st.write(f"- {item}")

                    st.write("**Explication**")
                    st.write(result.explanation)

                    st.write("**Questions d'entretien**")
                    for q in result.interview_questions:
                        st.write(f"- {q}")

                    if result.candidate_name in llm_candidate_summaries:
                        st.write("**Synthese LLM locale**")
                        st.write(llm_candidate_summaries[result.candidate_name])

            st.info(
                "Cet outil est une aide a la decision. Le recruteur doit valider les resultats avant toute decision d'embauche."
            )
        except json.JSONDecodeError:
            st.error("La saisie manuelle des candidats doit etre un JSON valide.")
        except FileIngestionError as exc:
            st.error(str(exc))
