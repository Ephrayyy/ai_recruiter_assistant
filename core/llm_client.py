from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Iterable, List
from urllib import error, request

from core.scorer import CandidateResult


class LLMClientError(Exception):
    pass


@dataclass
class LLMConfig:
    base_url: str = "http://127.0.0.1:1234/v1"
    model: str = "mistralai/mathstral-7b-v0.1"
    temperature: float = 0.2
    max_tokens: int = 500
    timeout_seconds: int = 60


class LMStudioClient:
    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig()

    def _post_chat(self, messages: List[dict]) -> str:
        payload = json.dumps(
            {
                "model": self.config.model,
                "messages": messages,
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens,
            }
        ).encode("utf-8")

        req = request.Request(
            url=f"{self.config.base_url.rstrip('/')}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=self.config.timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="ignore")
            raise LLMClientError(f"Erreur HTTP LM Studio: {exc.code} {details}") from exc
        except error.URLError as exc:
            raise LLMClientError(
                "Impossible de joindre LM Studio. Verifiez que le serveur local est lance et que l'URL est correcte."
            ) from exc

        try:
            return body["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMClientError("Reponse LLM invalide ou incomplete.") from exc

    def generate_candidate_analysis(
        self,
        job_description: str,
        candidate_name: str,
        cv_text: str,
        result: CandidateResult,
    ) -> str:
        messages = [
            {
                "role": "system",
                "content": (
                    "Tu es un assistant RH francophone. "
                    "Tu rediges une synthese concise, factuelle et explicable. "
                    "Tu ne dois jamais inventer d'experience ni de competence absente des donnees."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Fiche de poste :\n{job_description}\n\n"
                    f"Candidat : {candidate_name}\n"
                    f"CV :\n{cv_text}\n\n"
                    f"Resultat de scoring : score={result.matching_score}, confiance={result.confidence_score}, "
                    f"decision={result.decision}\n"
                    f"Sous-scores : {json.dumps(result.component_scores, ensure_ascii=False)}\n"
                    f"Competences alignees : {', '.join(result.matched_skills) or 'aucune'}\n"
                    f"Competences manquantes : {', '.join(result.missing_skills) or 'aucune'}\n\n"
                    "Redige en francais une synthese en 5 lignes maximum avec : "
                    "resume du profil, adequation au poste, risque principal, recommandation d'entretien."
                ),
            },
        ]
        return self._post_chat(messages)

    def generate_batch_summary(self, job_description: str, results: Iterable[CandidateResult]) -> str:
        serialized_results = []
        for result in results:
            serialized_results.append(
                {
                    "candidat": result.candidate_name,
                    "score": result.matching_score,
                    "confiance": result.confidence_score,
                    "decision": result.decision,
                    "sous_scores": result.component_scores,
                    "competences_alignees": result.matched_skills,
                    "competences_manquantes": result.missing_skills,
                }
            )

        messages = [
            {
                "role": "system",
                "content": (
                    "Tu es un assistant RH francophone. "
                    "Tu compares plusieurs candidats de facon concise, sans inventer d'informations."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Fiche de poste :\n{job_description}\n\n"
                    f"Resultats candidats :\n{json.dumps(serialized_results, ensure_ascii=False, indent=2)}\n\n"
                    "Redige une synthese courte en francais avec : le meilleur profil, les ecarts majeurs entre candidats, "
                    "et une recommandation de priorisation des entretiens."
                ),
            },
        ]
        return self._post_chat(messages)
