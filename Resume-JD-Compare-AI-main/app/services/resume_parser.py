from pathlib import Path

import fitz  # PyMuPDF
from docx import Document


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF resume."""
    text = []

    with fitz.open(file_path) as pdf:
        for page in pdf:
            text.append(page.get_text())

    return "\n".join(text).strip()


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from a DOCX resume."""
    document = Document(file_path)

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n".join(paragraphs).strip()


def parse_resume(file_path: str) -> str:
    """Extract resume text based on file extension."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("Resume file not found.")

    extension = path.suffix.lower()

    if extension == ".pdf":
        text = extract_text_from_pdf(str(path))
    elif extension == ".docx":
        text = extract_text_from_docx(str(path))
    else:
        raise ValueError("Only PDF and DOCX files are supported.")

    if not text:
        raise ValueError(
            "No text found in this document. It appears to be a scanned or image-based PDF — please upload a text-selectable PDF or DOCX."
        )

    return text
