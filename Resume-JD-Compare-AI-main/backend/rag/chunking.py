
import re


SECTION_HEADINGS = {
    "summary": "professional_summary",
    "professional summary": "professional_summary",
    "profile": "professional_summary",
    "skills": "skills",
    "technical skills": "skills",
    "core competencies": "skills",
    "experience": "experience",
    "work experience": "experience",
    "professional experience": "experience",
    "employment history": "experience",
    "projects": "projects",
    "personal projects": "projects",
    "education": "education",
    "academic background": "education",
    "certifications": "certifications",
    "certificates": "certifications",
}

def clean_text(text: str) -> str:
    """Normalize whitespace in extracted resume text."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def identify_section(line: str) -> str | None:
    """Identify whether a line represents a resume section heading."""
    heading = line.strip().lower()
    heading = re.sub(r"[:\s]+$", "", heading)
    return SECTION_HEADINGS.get(heading)


def split_into_sections(text: str) -> list[dict]:
    """Separate resume text using recognized section headings."""
    sections = []
    current_section = "general"
    current_lines = []

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        detected_section = identify_section(line)

        if detected_section:
            if current_lines:
                sections.append({
                    "section": current_section,
                    "content": "\n".join(current_lines),
                })

            current_section = detected_section
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        sections.append({
            "section": current_section,
            "content": "\n".join(current_lines),
        })

    return sections


def split_section_content(
    content: str,
    chunk_size: int,
    overlap: int,
) -> list[str]:
    """Split one section into smaller chunks without mixing sections."""
    paragraphs = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:
        # Handle paragraphs larger than the chunk size.
        if len(paragraph) > chunk_size:
            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""

            start = 0
            while start < len(paragraph):
                piece = paragraph[start:start + chunk_size]
                chunks.append(piece.strip())
                start += chunk_size - overlap

            continue

        proposed = (
            f"{current_chunk}\n{paragraph}"
            if current_chunk
            else paragraph
        )

        if len(proposed) <= chunk_size:
            current_chunk = proposed
        else:
            if current_chunk:
                chunks.append(current_chunk)

            previous_context = (
                current_chunk[-overlap:]
                if overlap and current_chunk
                else ""
            )

            current_chunk = (
                f"{previous_context}\n{paragraph}"
                if previous_context
                else paragraph
            )

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def chunk_resume(
    text: str,
    chunk_size: int = 800,
    overlap: int = 120,
) -> list[dict]:
    """
    Split resume text into section-aware overlapping chunks.

    Each chunk contains:
    - chunk_index
    - section
    - content
    """
    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size."
        )

    text = clean_text(text)
    sections = split_into_sections(text)

    chunks = []

    for section_data in sections:
        section = section_data["section"]
        content = section_data["content"]

        section_chunks = split_section_content(
            content=content,
            chunk_size=chunk_size,
            overlap=overlap,
        )

        for chunk in section_chunks:
            if chunk.strip():
                chunks.append({
                    "chunk_index": len(chunks),
                    "section": section,
                    "content": chunk,
                })

    return chunks
