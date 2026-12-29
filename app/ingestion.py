import hashlib
import uuid
from datetime import date
from pathlib import Path

import fitz
import tiktoken
from docx import Document
from qdrant_client import models


CHUNK_SIZE = 256
CHUNK_OVERLAP = 32
SUPPORTED_TYPES = {".pdf", ".docx", ".txt"}

TOKENIZER = tiktoken.get_encoding("cl100k_base")


def extract_document(path):
    """Extract text and section metadata from PDF, DOCX or TXT."""

    path = Path(path)
    extension = path.suffix.lower()
    sections = []

    if extension == ".pdf":
        with fitz.open(path) as pdf:
            if pdf.is_encrypted:
                raise ValueError("Password-protected PDFs are not supported.")

            for page_number, page in enumerate(pdf, start=1):
                text = page.get_text("text").strip()

                if text:
                    sections.append({
                        "section": f"Page {page_number}",
                        "page_number": page_number,
                        "text": text
                    })

    elif extension == ".docx":
        document = Document(path)
        current_section = "General"

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()

            if not text:
                continue

            if paragraph.style and paragraph.style.name.startswith("Heading"):
                current_section = text
            else:
                sections.append({
                    "section": current_section,
                    "page_number": None,
                    "text": text
                })

    elif extension == ".txt":
        content = None

        for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
            try:
                content = path.read_text(encoding=encoding)
                break
            except UnicodeDecodeError:
                continue

        if content:
            sections.append({
                "section": "Full Document",
                "page_number": None,
                "text": content.strip()
            })

    else:
        raise ValueError("Unsupported file type.")

    return sections


def chunk_text(text):
    """Create token-based chunks with overlap."""

    tokens = TOKENIZER.encode(text)

    if not tokens:
        return []

    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP

    for start in range(0, len(tokens), step):
        chunk_tokens = tokens[start:start + CHUNK_SIZE]

        if not chunk_tokens:
            break

        chunks.append(TOKENIZER.decode(chunk_tokens))

        if start + CHUNK_SIZE >= len(tokens):
            break

    return chunks


def create_chunks(sections, source):
    """Create chunks with metadata."""

    all_chunks = []

    for section_data in sections:
        section = section_data["section"]
        text = section_data["text"]
        page_number = section_data.get("page_number")

        chunks = chunk_text(text)

        for index, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(
                f"{source}|{section}|{index}|{chunk}".encode("utf-8")
            ).hexdigest()

            all_chunks.append({
                "chunk_id": chunk_id,
                "text": chunk,
                "source_file": source,
                "doc_type": Path(source).suffix.lower().replace(".", ""),
                "page_number": page_number,
                "section": section,
                "section_heading": section,
                "chunk_index": index,
                "created_date": date.today().isoformat(),
                "word_count": len(chunk.split()),
                "token_count": len(TOKENIZER.encode(chunk))
            })

    return all_chunks


def ingest_document(client, model, path, source):
    """Embed and store document chunks in Qdrant."""

    sections = extract_document(path)

    chunks = create_chunks(sections, source)

    if not chunks:
        raise ValueError("No readable text found in the uploaded document.")

    texts = [chunk["text"] for chunk in chunks]

    vectors = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    points = []

    for chunk, vector in zip(chunks, vectors):
        point_id = str(
            uuid.uuid5(uuid.NAMESPACE_URL, chunk["chunk_id"])
        )

        payload = {
            key: value
            for key, value in chunk.items()
            if key != "chunk_id"
        }

        points.append(
            models.PointStruct(
                id=point_id,
                vector=vector.tolist(),
                payload=payload
            )
        )

    client.upsert(
        collection_name="semantic_documents",
        points=points,
        wait=True
    )

    return len(points)


def delete_document(client, source):
    """Delete every chunk belonging to a document."""

    client.delete(
        collection_name="semantic_documents",
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="source_file",
                        match=models.MatchValue(value=source)
                    )
                ]
            )
        ),
        wait=True
    )