import os
from pathlib import Path
import re
import tempfile

from app.core.config import get_settings
from app.rag.chunking import clean_text, identify_section, split_section_content
from app.rag.master_store import (
    delete_master_file_chunks,
    list_master_documents,
    upsert_master_chunks,
)
from app.schemas.profile import (
    DocType,
    ProfileDocumentInfo,
    ProfileDocumentListResponse,
)
from app.services.resume_parser import extract_text_from_docx, extract_text_from_pdf

SUPPORTED_PROFILE_EXTENSIONS = {".pdf", ".docx", ".md", ".txt"}
MAX_PROFILE_FILE_BYTES = 2 * 1024 * 1024  # 2 MB


def _extract_text_from_bytes(filename: str, content: bytes) -> str:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_PROFILE_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{extension}'. Allowed: PDF, MD, TXT, DOCX."
        )
    if not content:
        raise ValueError(f"File '{filename}' is empty.")
    settings = get_settings()
    if len(content) > settings.max_upload_bytes:
        raise ValueError(
            f"File '{filename}' exceeds the {settings.MAX_UPLOAD_MB} MB limit."
        )

    if extension in {".md", ".txt"}:
        try:
            text = content.decode("utf-8").strip()
        except UnicodeDecodeError:
            text = content.decode("latin-1").strip()
        if not text:
            raise ValueError(f"File '{filename}' contains no readable text.")
        return text

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as tmp:
            tmp.write(content)
            temp_path = tmp.name

        if extension == ".pdf":
            text = extract_text_from_pdf(temp_path)
        else:
            text = extract_text_from_docx(temp_path)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

    if not text:
        raise ValueError(f"No readable text could be extracted from '{filename}'.")
    return text


def chunk_profile_document(
    text: str,
    chunk_size: int = 600,
    overlap: int = 100,
) -> list[dict]:
    """Split markdown/text/resume documents into section-aware overlapping chunks."""
    cleaned = clean_text(text)
    if not cleaned:
        return []

    sections: list[dict] = []
    current_section = "general"
    current_lines: list[str] = []

    for raw_line in cleaned.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        md_match = re.match(r"^#{1,6}\s+(.+)$", line)
        if md_match:
            if current_lines:
                sections.append({
                    "section": current_section,
                    "content": "\n".join(current_lines),
                })
            heading_text = md_match.group(1).strip()
            current_section = (
                identify_section(heading_text)
                or re.sub(r"[^a-z0-9]+", "_", heading_text.lower()).strip("_")
                or "general"
            )
            current_lines = []
            continue

        detected = identify_section(line)
        if detected:
            if current_lines:
                sections.append({
                    "section": current_section,
                    "content": "\n".join(current_lines),
                })
            current_section = detected
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        sections.append({
            "section": current_section,
            "content": "\n".join(current_lines),
        })

    chunks: list[dict] = []
    for section_data in sections:
        pieces = split_section_content(
            content=section_data["content"],
            chunk_size=chunk_size,
            overlap=overlap,
        )
        for piece in pieces:
            if piece.strip():
                chunks.append({
                    "chunk_index": len(chunks),
                    "section": section_data["section"],
                    "content": piece,
                })

    return chunks


def ingest_master_documents(
    files: list[tuple[str, bytes]],
    doc_type: DocType = "project_readme",
) -> list[ProfileDocumentInfo]:
    """Extract, chunk, and index one or more documents into master_profile."""
    if not files:
        raise ValueError("At least one document file is required.")

    uploaded: list[ProfileDocumentInfo] = []
    for raw_filename, content in files:
        safe_name = os.path.basename(raw_filename or "").strip()
        if not safe_name:
            raise ValueError("Document filename cannot be empty.")

        text = _extract_text_from_bytes(safe_name, content)
        chunks = chunk_profile_document(text)
        if not chunks:
            raise ValueError(f"No chunks generated for '{safe_name}'.")

        count = upsert_master_chunks(
            source_file=safe_name,
            doc_type=doc_type,
            chunks=chunks,
        )
        uploaded.append(
            ProfileDocumentInfo(
                source_file=safe_name,
                doc_type=doc_type,
                chunk_count=count,
            )
        )

    return uploaded


def get_master_documents() -> ProfileDocumentListResponse:
    """List all files currently indexed in master_profile."""
    docs = [ProfileDocumentInfo(**item) for item in list_master_documents()]
    return ProfileDocumentListResponse(documents=docs)


def remove_master_document(source_file: str) -> str:
    """Remove all indexed chunks for a specific source file."""
    safe_name = os.path.basename(source_file).strip()
    if not safe_name:
        raise ValueError("Filename cannot be empty.")
    delete_master_file_chunks(safe_name)
    return safe_name
