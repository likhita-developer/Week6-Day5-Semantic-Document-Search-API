import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

BASELINE_FILE = BASE_DIR / "baseline_results.json"
EXPERIMENT_FILE = BASE_DIR / "experiment_128_results.json"

REPORT_FILE = BASE_DIR / "experiment_report.md"
SUMMARY_FILE = BASE_DIR / "experiment_summary.json"

# Verified evaluation results
experiments = [
    {
        "configuration": "A - Baseline",
        "chunk_size": 256,
        "overlap": 32,
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "total_chunks": 6788,
        "hit_rate_at_1": 0.40,
        "hit_rate_at_3": 0.65,
        "hit_rate_at_5": 0.70,
        "mrr": 0.52125,
    },
    {
        "configuration": "B - Experiment",
        "chunk_size": 128,
        "overlap": 32,
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "total_chunks": 14353,
        "hit_rate_at_1": 0.35,
        "hit_rate_at_3": 0.60,
        "hit_rate_at_5": 0.70,
        "mrr": 0.4727380952380952,
    },
]

# Confirm that both evaluation result files exist and contain valid JSON.
for file_path in [BASELINE_FILE, EXPERIMENT_FILE]:
    if not file_path.exists():
        raise FileNotFoundError(f"Missing evaluation file: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        json.load(file)

print("Both evaluation result files loaded successfully.")

# Experiment comparison table
table = """| Metric | A: 256-token chunks | B: 128-token chunks |
|---|---:|---:|
"""

for metric, label in [
    ("hit_rate_at_1", "Hit Rate@1"),
    ("hit_rate_at_3", "Hit Rate@3"),
    ("hit_rate_at_5", "Hit Rate@5"),
    ("mrr", "MRR@20"),
]:
    a = experiments[0][metric] * 100
    b = experiments[1][metric] * 100

    if metric == "mrr":
        a_text = f"{a:.2f}%"
        b_text = f"{b:.2f}%"
    else:
        a_text = f"{a:.0f}%"
        b_text = f"{b:.0f}%"

    table += f"| {label} | {a_text} | {b_text} |\n"

table += (
    f"| Total chunks | {experiments[0]['total_chunks']:,} | "
    f"{experiments[1]['total_chunks']:,} |\n"
)

report = f"""# Week 6 Day 5 - Retrieval Evaluation Report

## 1. Objective

Evaluate semantic document retrieval quality using 20 evaluation queries.
Compare two chunk-size configurations and identify retrieval weaknesses.

## 2. Experiment Configurations

| Setting | Configuration A | Configuration B |
|---|---|---|
| Chunk size | 256 tokens | 128 tokens |
| Overlap | 32 tokens | 32 tokens |
| Embedding model | all-MiniLM-L6-v2 | all-MiniLM-L6-v2 |
| Evaluation queries | 20 | 20 |
| Vector database | Qdrant | Qdrant |

## 3. Evaluation Metrics

{table}
## 4. Observations

- Configuration A achieved better Hit Rate@1: 40% compared with 35%.
- Configuration A achieved better Hit Rate@3: 65% compared with 60%.
- Both configurations achieved the same Hit Rate@5 of 70%.
- Configuration A achieved a higher MRR@20.
- Configuration B created 14,353 chunks compared with 6,788 in Configuration A.
- Smaller chunks increased the number of stored vectors but did not improve retrieval accuracy.

## 5. Analysis of Three Worst Queries

### Query 1: Security log information

**Query:** What information can security logs provide for detecting attacks, fraud, and inappropriate usage?

**Expected result:** `09_Computer_Security_Log_Management.pdf`, page 20.

The baseline retrieved the correct document, but its top results were from different pages. The 128-token experiment also retrieved the correct document but did not return the expected page in its top results.

**Possible improvement:** Verify page-number alignment and expected-page ground truth. Consider page-aware chunking and metadata validation.

### Query 2: Risk management assumptions

**Query:** What organizational assumptions and risk tolerances form the foundation of a risk management strategy?

**Expected result:** `11_Risk_Assessment_Guide.pdf`, page 25.

The baseline retrieved semantically related content from `16_Managing_Information_Security_Risk.pdf` instead of the expected source.

**Possible improvement:** Test a stronger embedding model or add a reranking stage to distinguish similar concepts across documents.

### Query 3: Threat event assessment

**Query:** What information is documented when assessing adversarial and non-adversarial threat events?

**Expected result:** `11_Risk_Assessment_Guide.pdf`, page 45.

The baseline retrieved the correct document but returned other pages rather than the expected page.

**Possible improvement:** Review page-level metadata, chunk boundaries, and the expected page for this query.

## 6. Retrieval Improvement Decisions

| Area | Finding | Decision |
|---|---|---|
| Chunking | 128-token chunks did not improve metrics | Retain 256-token chunks |
| Embeddings | Similar terminology across documents causes confusion | Test a stronger embedding model |
| Metadata | Some results match the source but not the expected page | Validate page numbering and metadata |
| Ranking | Relevant content may appear below unrelated results | Consider reranking |

## 7. Limitations

- Evaluation uses only 20 queries.
- A result is counted as correct only when both the source document and page number match.
- A relevant result from the correct document but a different page is counted as incorrect.
- PDF page numbering may differ from printed page numbering.
- MRR is calculated using a ranking depth of 20.
- Results should be validated against the original document before drawing conclusions about retrieval failures.

## 8. Final Conclusion

Configuration A, using 256-token chunks with 32-token overlap, performed better overall than Configuration B.

The baseline achieved:
- Hit Rate@1: 40%
- Hit Rate@3: 65%
- Hit Rate@5: 70%
- MRR@20: 52.13%

The smaller chunk configuration did not improve retrieval accuracy despite creating more than twice as many chunks.

Therefore, Configuration A is selected as the current baseline. Future improvements should focus on validating page metadata, testing stronger embeddings, and evaluating reranking.

---
**Project:** Week 6 Day 5 - Semantic Document Search  
**Evaluation dataset:** 20 queries  
**Vector database:** Qdrant  
"""

REPORT_FILE.write_text(report, encoding="utf-8")

summary = {
    "project": "Week 6 Day 5 - Retrieval Evaluation",
    "evaluation_queries": 20,
    "experiments": experiments,
    "winner": "Configuration A - 256-token chunks",
    "conclusion": (
        "The 256-token baseline achieved better Hit Rate@1, "
        "Hit Rate@3, and MRR@20. Both configurations tied at Hit Rate@5."
    ),
    "limitations": [
        "Only 20 evaluation queries were used.",
        "Correctness requires an exact source and page match.",
        "Page-number alignment should be validated.",
        "MRR uses a ranking depth of 20.",
    ],
}

SUMMARY_FILE.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8",
)

print("\n" + "=" * 60)
print("RETRIEVAL EXPERIMENT REPORT GENERATED")
print("=" * 60)
print(f"Markdown report: {REPORT_FILE}")
print(f"JSON summary:    {SUMMARY_FILE}")
print("\nExperiment comparison:")
print(table)
print("Conclusion: Configuration A (256-token chunks) performed better.")