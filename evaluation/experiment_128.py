import json
import sys
import hashlib
import uuid
from pathlib import Path
from datetime import date

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient, models
from tqdm import tqdm

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from app.config import MODEL_NAME
from app.ingestion import extract_document, TOKENIZER

PROJECT_ROOT = PROJECT_DIR.parents[1]

DATA_DIR = (
    PROJECT_ROOT
    / "Week6-Day4"
    / "Task1_Document_Collection_Extraction"
    / "data"
)

EVALUATION_DIR = Path(__file__).resolve().parent
DB_PATH = EVALUATION_DIR / "qdrant_128"

COLLECTION_NAME = "semantic_documents_128"

QUERIES_FILE = EVALUATION_DIR / "evaluation_queries.json"
RESULTS_FILE = EVALUATION_DIR / "experiment_128_results.json"

CHUNK_SIZE = 128
CHUNK_OVERLAP = 32
VECTOR_SIZE = 384
BATCH_SIZE = 64
TOP_K = 20


def create_experiment_chunks(sections, source):
    all_chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP

    for section_data in sections:
        text = section_data["text"]
        tokens = TOKENIZER.encode(text)

        for index, start in enumerate(range(0, len(tokens), step)):
            chunk_tokens = tokens[start:start + CHUNK_SIZE]

            if not chunk_tokens:
                break

            chunk_text = TOKENIZER.decode(chunk_tokens)

            hash_value = hashlib.sha256(
                f"{source}|{section_data['section']}|{index}|{chunk_text}".encode("utf-8")
            ).hexdigest()

            chunk_id = str(uuid.UUID(hex=hash_value[:32]))

            all_chunks.append({
                "id": chunk_id,
                "text": chunk_text,
                "source_file": source,
                "doc_type": Path(source).suffix.lower().replace(".", ""),
                "page_number": section_data.get("page_number"),
                "section": section_data["section"],
                "section_heading": section_data["section"],
                "chunk_index": index,
                "created_date": date.today().isoformat(),
                "word_count": len(chunk_text.split()),
                "token_count": len(chunk_tokens)
            })

            if start + CHUNK_SIZE >= len(tokens):
                break

    return all_chunks


def build_collection(client, model):
    if client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(
            size=VECTOR_SIZE,
            distance=models.Distance.COSINE
        )
    )

    files = [
        path
        for folder in ("pdf", "docx", "txt")
        for path in (DATA_DIR / folder).glob("*")
        if path.is_file()
    ]

    print(f"Documents found: {len(files)}")

    total_chunks = 0

    for path in tqdm(files, desc="Processing documents"):
        sections = extract_document(path)

        chunks = create_experiment_chunks(
            sections,
            path.name
        )

        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start:start + BATCH_SIZE]

            vectors = model.encode(
                [chunk["text"] for chunk in batch],
                normalize_embeddings=True,
                show_progress_bar=False
            )

            points = []

            for chunk, vector in zip(batch, vectors):
                payload = {
                    key: value
                    for key, value in chunk.items()
                    if key not in ("id", "text")
                }

                payload["text"] = chunk["text"]

                points.append(
                    models.PointStruct(
                        id=chunk["id"],
                        vector=vector.tolist(),
                        payload=payload
                    )
                )

            client.upsert(
                collection_name=COLLECTION_NAME,
                points=points
            )

        total_chunks += len(chunks)

    print(f"\nTotal chunks created: {total_chunks}")

    return total_chunks


def evaluate(client, model):
    with QUERIES_FILE.open("r", encoding="utf-8") as file:
        queries = json.load(file)

    results = []
    hit_counts = {1: 0, 3: 0, 5: 0}
    reciprocal_ranks = []

    for index, item in enumerate(queries, start=1):
        vector = model.encode(
            item["query"],
            normalize_embeddings=True
        ).tolist()

        response = client.query_points(
            collection_name=COLLECTION_NAME,
            query=vector,
            limit=TOP_K,
            with_payload=True
        )

        matches = []

        for rank, point in enumerate(response.points, start=1):
            payload = point.payload or {}

            correct = (
                payload.get("source_file") == item["expected_source"]
                and payload.get("page_number") == item["expected_page"]
            )

            matches.append({
                "rank": rank,
                "source": payload.get("source_file"),
                "page": payload.get("page_number"),
                "score": point.score,
                "correct": correct
            })

        correct_ranks = [
            match["rank"]
            for match in matches
            if match["correct"]
        ]

        first_rank = (
            correct_ranks[0]
            if correct_ranks
            else None
        )

        for k in (1, 3, 5):
            if first_rank is not None and first_rank <= k:
                hit_counts[k] += 1

        reciprocal_ranks.append(
            1 / first_rank if first_rank else 0
        )

        results.append({
            "query": item["query"],
            "expected_source": item["expected_source"],
            "expected_page": item["expected_page"],
            "first_correct_rank": first_rank,
            "matches": matches
        })

        print(
            f"Query {index}/20: "
            f"first correct rank = {first_rank}"
        )

    total = len(queries)

    metrics = {
        "total_queries": total,
        "hit_rate_at_1": hit_counts[1] / total,
        "hit_rate_at_3": hit_counts[3] / total,
        "hit_rate_at_5": hit_counts[5] / total,
        "mrr": sum(reciprocal_ranks) / total,
        "mrr_ranking_depth": TOP_K
    }

    output = {
        "configuration": {
            "model": MODEL_NAME,
            "chunk_size": CHUNK_SIZE,
            "chunk_overlap": CHUNK_OVERLAP,
            "total_chunks": client.count(
                collection_name=COLLECTION_NAME,
                exact=True
            ).count
        },
        "metrics": metrics,
        "query_results": results
    }

    with RESULTS_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 50)
    print("CONFIGURATION B — 128 TOKEN CHUNKS")
    print("=" * 50)

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print(f"\nResults saved: {RESULTS_FILE}")


def main():
    print("Loading embedding model...")
    model = SentenceTransformer(MODEL_NAME)

    print("Creating separate Qdrant database...")
    client = QdrantClient(path=str(DB_PATH))

    try:
        build_collection(client, model)
        evaluate(client, model)

    finally:
        client.close()


if __name__ == "__main__":
    main()