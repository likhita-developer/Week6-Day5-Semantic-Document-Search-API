import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "corpus_samples.json"

with INPUT_FILE.open("r", encoding="utf-8") as file:
    samples = json.load(file)

print("=" * 70)
print("DOCUMENT EVALUATION SAMPLES")
print("=" * 70)

for source, chunks in samples.items():
    if not source.lower().endswith(".pdf"):
        continue

    print(f"\nSOURCE: {source}")

    for index, chunk in enumerate(chunks, start=1):
        print(f"\nSample {index}")
        print("Page:", chunk["page"])
        print("Text:")
        print(chunk["text"][:700])
        print("-" * 70)