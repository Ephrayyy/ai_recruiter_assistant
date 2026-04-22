from __future__ import annotations

from typing import Dict, List

from core.parser import TextParser
from core.scorer import RecruiterScorer, CandidateResult


class RecruiterAnalyzer:
    def __init__(self) -> None:
        self.parser = TextParser()
        self.scorer = RecruiterScorer()

    def analyze_single(self, job_description: str, candidate_name: str, cv_text: str) -> CandidateResult:
        parsed_job = self.parser.parse(job_description)
        parsed_cv = self.parser.parse(cv_text)
        return self.scorer.score(candidate_name, parsed_job, parsed_cv)

    def analyze_batch(self, job_description: str, cvs: Dict[str, str]) -> List[CandidateResult]:
        results = []
        parsed_job = self.parser.parse(job_description)
        for candidate_name, cv_text in cvs.items():
            parsed_cv = self.parser.parse(cv_text)
            results.append(self.scorer.score(candidate_name, parsed_job, parsed_cv))
        results.sort(key=lambda x: x.matching_score, reverse=True)
        return results
