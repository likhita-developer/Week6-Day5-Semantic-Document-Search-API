import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

FILES = {
    "Configuration A (256 tokens)": BASE_DIR / "baseline_results.json",
    "Configuration B (128 tokens)": BASE_DIR / "experiment_128_results.json"
}


def load_results(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def main():
    for configuration, path in FILES.items():
        data = load_results(path)

        print("\n" + "=" * 75)
        print(configuration)
        print("=" * 75)

        query_results = data["query_results"]

        # Queries with no correct result rank first.
        worst_queries = sorted(
            query_results,
            key=lambda item: (
                item["first_correct_rank"] is not None,
                item["first_correct_rank"] or float("inf")
            ),
            reverse=False
        )

        print("\nTHREE WORST QUERIES")
        print("-" * 75)

        for index, item in enumerate(worst_queries[:3], start=1):
            print(f"\n{index}. Query: {item['query']}")
            print(
                f"Expected: {item['expected_source']} "
                f"| Page: {item['expected_page']}"
            )
            print(
                f"First correct rank: "
                f"{item['first_correct_rank']}"
            )

            print("\nTop 5 retrieved results:")

            for match in item["matches"][:5]:
                status = "CORRECT" if match["correct"] else "WRONG"

                print(
                    f"Rank {match['rank']} | "
                    f"{match['source']} | "
                    f"Page {match['page']} | "
                    f"Score {match['score']:.4f} | "
                    f"{status}"
                )

    print("\nAnalysis completed.")


if __name__ == "__main__":
    main()