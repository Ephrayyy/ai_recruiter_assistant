from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.analyzer import RecruiterAnalyzer
from core.file_ingestion import FileIngestionError, FileIngestor

app = FastAPI(title="API Assistant IA de Recrutement")
analyzer = RecruiterAnalyzer()
ingestor = FileIngestor()


class BatchRequest(BaseModel):
    job_description: str
    cvs: Dict[str, str]


class CandidateResponse(BaseModel):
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


@app.get('/')
def root() -> dict:
    return {'message': "L'API Assistant IA de Recrutement est en cours d'execution"}


@app.post('/analyze', response_model=List[CandidateResponse])
def analyze_batch(request: BatchRequest):
    results = analyzer.analyze_batch(request.job_description, request.cvs)
    return [CandidateResponse(**result.__dict__) for result in results]


@app.post('/analyze-files', response_model=List[CandidateResponse])
async def analyze_files(
    job_file: UploadFile = File(...),
    candidate_files: List[UploadFile] = File(...),
):
    try:
        job_bytes = await job_file.read()
        job_description = ingestor.extract_text(job_file.filename or 'job_description.txt', job_bytes).text

        cvs: Dict[str, str] = {}
        for candidate_file in candidate_files:
            content = await candidate_file.read()
            loaded = ingestor.extract_text(candidate_file.filename or 'candidate.txt', content)
            cvs[loaded.name] = loaded.text

        if not cvs:
            raise HTTPException(status_code=400, detail='Au moins un fichier candidat est requis.')

        results = analyzer.analyze_batch(job_description, cvs)
        return [CandidateResponse(**result.__dict__) for result in results]
    except FileIngestionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
