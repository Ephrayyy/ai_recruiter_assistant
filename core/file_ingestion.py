from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Iterable, List

from docx import Document
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {'.txt', '.pdf', '.docx'}


@dataclass
class LoadedDocument:
    name: str
    extension: str
    text: str


class FileIngestionError(Exception):
    pass


class FileIngestor:
    """Lit les entrees recruteur depuis plusieurs formats de document."""

    @staticmethod
    def _normalize_extracted_text(text: str) -> str:
        normalized = text.replace('\r\n', '\n')
        return '\n'.join(line.rstrip() for line in normalized.split('\n')).strip()

    def _read_txt_bytes(self, raw_bytes: bytes) -> str:
        for encoding in ('utf-8', 'latin-1', 'cp1252'):
            try:
                return raw_bytes.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise FileIngestionError("Impossible de decoder le fichier TXT avec les encodages courants.")

    def _read_pdf_bytes(self, raw_bytes: bytes) -> str:
        reader = PdfReader(BytesIO(raw_bytes))
        pages = [(page.extract_text() or '') for page in reader.pages]
        text = '\n'.join(pages).strip()
        if not text:
            raise FileIngestionError("Le PDF ne contient aucun texte extractible. Il est peut-etre uniquement compose d'images.")
        return text

    def _read_docx_bytes(self, raw_bytes: bytes) -> str:
        document = Document(BytesIO(raw_bytes))
        paragraphs = [p.text for p in document.paragraphs]
        text = '\n'.join(paragraphs).strip()
        if not text:
            raise FileIngestionError("Le fichier DOCX ne contient aucun texte lisible.")
        return text

    def extract_text(self, filename: str, raw_bytes: bytes) -> LoadedDocument:
        extension = Path(filename).suffix.lower()
        if extension not in SUPPORTED_EXTENSIONS:
            raise FileIngestionError(
                f'Format non pris en charge : {extension or "inconnu"}. Formats acceptes : txt, pdf, docx.'
            )

        if extension == '.txt':
            text = self._read_txt_bytes(raw_bytes)
        elif extension == '.pdf':
            text = self._read_pdf_bytes(raw_bytes)
        elif extension == '.docx':
            text = self._read_docx_bytes(raw_bytes)
        else:
            raise FileIngestionError(f'Format non pris en charge : {extension}')

        return LoadedDocument(
            name=Path(filename).stem,
            extension=extension,
            text=self._normalize_extracted_text(text),
        )

    def validate_non_empty(self, doc: LoadedDocument) -> LoadedDocument:
        if not doc.text.strip():
            raise FileIngestionError(f'{doc.name} est vide apres extraction.')
        return doc

    def load_many(self, files: Iterable[tuple[str, bytes]]) -> List[LoadedDocument]:
        loaded: List[LoadedDocument] = []
        for filename, raw_bytes in files:
            doc = self.extract_text(filename, raw_bytes)
            loaded.append(self.validate_non_empty(doc))
        return loaded
