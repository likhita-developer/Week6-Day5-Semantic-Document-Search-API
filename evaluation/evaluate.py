import json
import sys
from pathlib import Path

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from app.config import COLLECTION_NAME, MODEL_NAME

PROJECT_ROOT = PROJECT_DIR.parents[1]

DB_PATH = (
    PROJECT_ROOT
    / "Week6-Day4"
    / "Task2_Qdrant_Storage_Search"
    / "qdrant_storage"
)

EVALUATION_DIR = Path(__file__).resolve().parent
QUERIES_FILE = EVALUATION_DIR / "evaluation_queries.json"
RESULTS_FILE = EVALUATION_DIR / "baseline_results.json"

TOP_K = 20


def main():
    with QUERIES_FILE.open("r", encoding="utf-8") as file:
        queries = json.load(file)

    print("Loading embedding model...")
    model = SentenceTransformer(MODEL_NAME)

    print("Connecting to original Qdrant database...")
    client = QdrantClient(path=str(DB_PATH))

    results = []
    hit_counts = {1: 0, 3: 0, 5: 0}
    reciprocal_ranks = []

    try:
        for index, item in enumerate(queries, start=1):
            query = item["query"]
            expected_source = item["expected_source"]
            expected_page = item["expected_page"]

            vector = model.encode(
                query,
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

                source = payload.get("source_file")
                page = payload.get("page_number")

                is_correct = (
                    source == expected_source
                    and page == expected_page
                )

                matches.append({
                    "rank": rank,
                    "source": source,
                    "page": page,
                    "score": point.score,
                    "correct": is_correct
                })

            correct_ranks = [
                match["rank"]
                for match in matches
                if match["correct"]
            ]

            first_rank = correct_ranks[0] if correct_ranks else None

            for k in (1, 3, 5):
                if first_rank is not None and first_rank <= k:
                    hit_counts[k] += 1

            reciprocal_ranks.append(
                1 / first_rank if first_rank is not None else 0
            )

            results.append({
                "query": query,
                "expected_source": expected_source,
                "expected_page": expected_page,
                "first_correct_rank": first_rank,
                "matches": matches
            })

            print(f"\nQuery {index}/20: {query}")
            print(f"Expected: {expected_source}, page {expected_page}")
            print(f"First correct rank: {first_rank}")

            for match in matches[:5]:
                print(
                    f"  Rank {match['rank']}: "
                    f"{match['source']} | "
                    f"Page {match['page']} | "
                    f"Score {match['score']:.4f}"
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
                "chunk_size": 256,
                "chunk_overlap": 32,
                "top_k": TOP_K
            },
            "metrics": metrics,
            "query_results": results
        }

        with RESULTS_FILE.open("w", encoding="utf-8") as file:
            json.dump(output, file, indent=4, ensure_ascii=False)

        print("\n" + "=" * 55)
        print("BASELINE RETRIEVAL EVALUATION")
        print("=" * 55)
        print(f"Total queries: {total}")
        print(f"Hit Rate@1: {metrics['hit_rate_at_1']:.4f}")
        print(f"Hit Rate@3: {metrics['hit_rate_at_3']:.4f}")
        print(f"Hit Rate@5: {metrics['hit_rate_at_5']:.4f}")
        print(f"MRR@{TOP_K}: {metrics['mrr']:.4f}")
        print(f"\nResults saved to: {RESULTS_FILE}")

    finally:
        client.close()


if __name__ == "__main__":
    main()