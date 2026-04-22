from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from core.parser import ParsedText


@dataclass
class CandidateResult:
    candidate_name: str
    matching_score: int
    confidence_score: int
    decision: str
    detected_skills: List[str]
    strengths: List[str]
    gaps: List[str]
    explanation: str
    interview_questions: List[str]
    component_scores: Dict[str, int]
    matched_skills: List[str]
    missing_skills: List[str]
    matched_tools: List[str]
    matched_keywords: List[str]
    matched_degrees: List[str]


class RecruiterScorer:
    """Moteur de scoring transparent.

    La ponderation est explicite pour qu'un recruteur comprenne comment le score est construit.
    """

    SKILLS_WEIGHT = 40
    TOOLS_WEIGHT = 20
    EXPERIENCE_WEIGHT = 20
    EDUCATION_WEIGHT = 10
    KEYWORDS_WEIGHT = 10

    @staticmethod
    def _safe_ratio(found: int, total: int) -> float:
        return found / total if total > 0 else 0.0

    def score(self, candidate_name: str, job: ParsedText, cv: ParsedText) -> CandidateResult:
        matched_skills = sorted(set(job.detected_skills) & set(cv.detected_skills))
        matched_tools = sorted(set(job.detected_tools) & set(cv.detected_tools))
        matched_keywords = sorted(set(job.keyword_tokens) & set(cv.keyword_tokens))
        matched_degrees = sorted(set(job.detected_degrees) & set(cv.detected_degrees))

        skills_points = round(self.SKILLS_WEIGHT * self._safe_ratio(len(matched_skills), len(job.detected_skills))) if job.detected_skills else 0
        tools_points = round(self.TOOLS_WEIGHT * self._safe_ratio(len(matched_tools), len(job.detected_tools))) if job.detected_tools else 0
        experience_points = 0
        if job.experience_years_hint > 0:
            ratio = min(cv.experience_years_hint / job.experience_years_hint, 1)
            experience_points = round(self.EXPERIENCE_WEIGHT * ratio)
        education_points = self.EDUCATION_WEIGHT if matched_degrees else 0
        keywords_points = round(self.KEYWORDS_WEIGHT * self._safe_ratio(len(matched_keywords), max(len(set(job.keyword_tokens[:20])), 1)))

        total = min(skills_points + tools_points + experience_points + education_points + keywords_points, 100)

        if total >= 80:
            decision = "RETENU"
        elif total >= 60:
            decision = "A_EXAMINER"
        else:
            decision = "NON_RETENU"

        confidence = 60
        if job.detected_skills:
            confidence += min(len(matched_skills) * 5, 20)
        if cv.experience_years_hint > 0:
            confidence += 10
        if len(cv.detected_skills) < 3:
            confidence -= 10
        confidence = max(40, min(confidence, 95))

        missing_skills = sorted(set(job.detected_skills) - set(cv.detected_skills))
        strengths = []
        gaps = []

        if matched_skills:
            strengths.append(f"Competences techniques alignees : {', '.join(matched_skills[:5])}")
        if matched_tools:
            strengths.append(f"Outils pertinents detectes : {', '.join(matched_tools[:5])}")
        if cv.experience_years_hint >= job.experience_years_hint and job.experience_years_hint > 0:
            strengths.append("Le niveau d'experience semble aligne avec le poste")
        if matched_degrees:
            strengths.append(f"Signaux de formation pertinents : {', '.join(matched_degrees[:3])}")

        if missing_skills:
            gaps.append(f"Competences manquantes ou peu claires : {', '.join(missing_skills[:5])}")
        if job.experience_years_hint > cv.experience_years_hint:
            gaps.append("L'experience semble inferieure au niveau attendu pour le poste")
        if not matched_degrees and job.detected_degrees:
            gaps.append("Le niveau de diplome requis n'apparait pas clairement dans le CV")
        if not strengths:
            strengths.append("Un alignement general existe, mais les preuves restent limitees")
        if not gaps:
            gaps.append("Aucun ecart majeur detecte dans le texte disponible")

        explanation = (
            f"Le candidat obtient {total}/100 sur la base du recouvrement des competences, de l'alignement des outils, "
            f"des indices d'experience, des signaux de formation et des mots-cles de la fiche de poste. "
            f"Decision : {decision}."
        )

        component_scores = {
            "Competences": skills_points,
            "Outils": tools_points,
            "Experience": experience_points,
            "Formation": education_points,
            "Mots-cles": keywords_points,
        }

        interview_questions = []
        for skill in missing_skills[:3]:
            interview_questions.append(f"Pouvez-vous decrire votre experience avec {skill} ?")
        if not interview_questions:
            interview_questions = [
                "Pouvez-vous presenter un projet qui correspond particulierement bien a ce poste ?",
                "Comment mesurez-vous l'impact de votre travail ?"
            ]

        return CandidateResult(
            candidate_name=candidate_name,
            matching_score=total,
            confidence_score=confidence,
            decision=decision,
            detected_skills=cv.detected_skills,
            strengths=strengths,
            gaps=gaps,
            explanation=explanation,
            interview_questions=interview_questions,
            component_scores=component_scores,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            matched_tools=matched_tools,
            matched_keywords=matched_keywords[:10],
            matched_degrees=matched_degrees,
        )
