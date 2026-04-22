from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Set

KNOWN_SKILLS = {
    "python", "sql", "excel", "power bi", "tableau", "machine learning",
    "deep learning", "tensorflow", "pytorch", "scikit-learn", "fastapi",
    "streamlit", "docker", "git", "github", "mlflow", "aws", "azure",
    "gcp", "pandas", "numpy", "statistics", "data visualization",
    "etl", "airflow", "llm", "rag", "nlp", "spark", "snowflake",
    "postgresql", "mysql", "api", "data analysis", "communication",
    "problem solving", "business analysis", "analyse de donnees",
    "visualisation de donnees", "resolution de problemes"
}

DEGREE_KEYWORDS = {
    "bachelor", "master", "phd", "mba", "engineering", "data science",
    "computer science", "statistics", "mathematics", "business analytics",
    "licence", "mastere", "doctorat", "ingenieur", "informatique",
    "statistiques", "mathematiques", "analyse business", "analyse de donnees"
}

TOOL_SKILLS = {
    "excel", "power bi", "tableau", "fastapi", "streamlit", "docker",
    "git", "github", "mlflow", "aws", "azure", "gcp", "snowflake",
    "spark", "postgresql", "mysql"
}

EXPERIENCE_PATTERNS = [
    r"(\d+)\+?\s+years?",
    r"(\d+)\+?\s+ans?",
    r"(\d+)\+?\s+an\b",
]


@dataclass
class ParsedText:
    raw_text: str
    normalized_text: str
    detected_skills: List[str]
    detected_tools: List[str]
    detected_degrees: List[str]
    experience_years_hint: int
    keyword_tokens: List[str]


class TextParser:
    """Parseur simple avec regles d'extraction transparentes.

    La logique reste volontairement lisible pour conserver l'explicabilite du projet.
    """

    @staticmethod
    def normalize(text: str) -> str:
        text = text.lower().strip()
        text = re.sub(r"\s+", " ", text)
        return text

    @staticmethod
    def _skill_pattern(skill: str) -> re.Pattern[str]:
        escaped = re.escape(skill).replace(r"\ ", r"\s+")
        special_cases = {
            "api": r"\bapis?\b",
            "llm": r"\bllms?\b",
        }
        pattern = special_cases.get(skill, rf"\b{escaped}\b")
        return re.compile(pattern)

    @staticmethod
    def _is_negated_skill(text: str, skill: str) -> bool:
        escaped = re.escape(skill).replace(r"\ ", r"\s+")
        negated_list_patterns = [
            rf"\bno\s+clear\s+.*?\b{escaped}\b.*?\b(background|experience|skills?|knowledge|expertise)\b",
            rf"\bno\s+strong\s+.*?\b{escaped}\b.*?\b(background|experience|skills?|knowledge|expertise)\b",
            rf"\bwithout\s+.*?\b{escaped}\b",
            rf"\bnot\s+.*?\b{escaped}\b",
            rf"\black\s+of\s+.*?\b{escaped}\b",
            rf"\blacks\s+.*?\b{escaped}\b",
            rf"\bsans\s+.*?\b{escaped}\b",
            rf"\bpas\s+de\s+.*?\b{escaped}\b",
            rf"\baucun(?:e)?\s+.*?\b{escaped}\b",
        ]
        return any(re.search(pattern, text) for pattern in negated_list_patterns)

    @classmethod
    def extract_skills(cls, text: str, skills_set: Set[str]) -> List[str]:
        found = []
        for skill in sorted(skills_set):
            if cls._skill_pattern(skill).search(text) and not cls._is_negated_skill(text, skill):
                found.append(skill)
        return found

    @staticmethod
    def extract_experience_years(text: str) -> int:
        years = []
        for pattern in EXPERIENCE_PATTERNS:
            matches = re.findall(pattern, text)
            years.extend(int(m) for m in matches)
        return max(years) if years else 0

    @staticmethod
    def extract_keywords(text: str) -> List[str]:
        tokens = re.findall(r"[a-zA-Z]{4,}", text)
        stop_words = {
            "with", "that", "this", "from", "have", "will", "your", "their",
            "they", "into", "must", "nice", "plus", "team", "role", "years",
            "experience", "candidate", "looking", "strong", "using", "build",
            "avec", "dans", "pour", "doit", "poste", "annees", "annee",
            "candidat", "recherche", "fort", "forte", "utilise", "equipe"
        }
        return [t for t in tokens if t not in stop_words][:80]

    def parse(self, text: str) -> ParsedText:
        normalized = self.normalize(text)
        skills = self.extract_skills(normalized, KNOWN_SKILLS)
        tools = [skill for skill in skills if skill in TOOL_SKILLS]
        degrees = self.extract_skills(normalized, DEGREE_KEYWORDS)
        experience_years_hint = self.extract_experience_years(normalized)
        keywords = self.extract_keywords(normalized)
        return ParsedText(
            raw_text=text,
            normalized_text=normalized,
            detected_skills=skills,
            detected_tools=tools,
            detected_degrees=degrees,
            experience_years_hint=experience_years_hint,
            keyword_tokens=keywords,
        )
