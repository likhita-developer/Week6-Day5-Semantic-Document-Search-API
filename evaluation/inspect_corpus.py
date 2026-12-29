import json
import sys
from pathlib import Path
from collections import defaultdict

# Project paths
PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from qdrant_client import QdrantClient
from app.config import COLLECTION_NAME

# Correct parent directory
PROJECT_ROOT = PROJECT_DIR.parents[1]

DB_PATH = (
    PROJECT_ROOT
    / "Week6-Day4"
    / "Task2_Qdrant_Storage_Search"
    / "qdrant_storage"
)


def main():
    print("=" * 60)
    print("SEMANTIC DOCUMENT CORPUS INSPECTION")
    print("=" * 60)

    print("Database path:", DB_PATH)
    print("Database exists:", DB_PATH.exists())

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Qdrant database not found: {DB_PATH}"
        )

    client = QdrantClient(path=str(DB_PATH))

    try:
        print("Available collections:", client.get_collections())

        samples = defaultdict(list)
        total_chunks = 0
        offset = None

        while True:
            points, offset = client.scroll(
                collection_name=COLLECTION_NAME,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False
            )

            for point in points:
                total_chunks += 1
                payload = point.payload or {}

                source = payload.get(
                    "source_file", "Unknown"
                )

                if len(samples[source]) < 3:
                    samples[source].append({
                        "source": source,
                        "page": payload.get("page_number"),
                        "section": payload.get("section"),
                        "text": payload.get("text", "")
                    })

            if offset is None:
                break

        output_path = (
            Path(__file__).resolve().parent
            / "corpus_samples.json"
        )

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(
                dict(samples),
                file,
                indent=2,
                ensure_ascii=False
            )

        print("\nINSPECTION COMPLETE")
        print("-" * 60)
        print("Total chunks:", total_chunks)
        print("Total documents:", len(samples))
        print("Collection:", COLLECTION_NAME)
        print("Saved samples:", output_path)

        for source, chunks in samples.items():
            print("\nDOCUMENT:", source)

            chunk = chunks[0]
            print("Page:", chunk["page"])
            print("Section:", chunk["section"])
            print("Text:", chunk["text"][:500])

    finally:
        client.close()


if __name__ == "__main__":
    main()