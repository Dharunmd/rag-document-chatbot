"""Score document retrieval on a fixed synthetic dataset; no LLM is called."""
import argparse
import csv
from pathlib import Path

from config import SAMPLE_DOCS_DIR
from src.lexical_embeddings import LexicalEmbeddings
from src.pipeline import index_documents, search_documents

CASES = [
    ("What date was the April pilot launch?", {"april_pilot.txt"}),
    ("Who leads the May rollout?", {"may_rollout.txt"}),
    ("Who is the Atlas data steward?", {"privacy_note.txt"}),
    ("How many support agents does the pilot serve?", {"april_pilot.txt"}),
    ("Where is the 12-hour feedback window described?", {"may_rollout.txt"}),
    ("What were the launch dates for April and May?", {"april_pilot.txt", "may_rollout.txt"}),
    ("How many staff members can use the second release?", {"may_rollout.txt"}),
    ("What is the target for weekend account recovery?", {"operations_faq.txt"}),
    ("When is the Nimbus launch, not the Atlas rollout?", {"june_trial.txt"}),
    ("Which two Atlas documents show the change in the feedback window?", {"april_pilot.txt", "may_rollout.txt"}),
]


def evaluate(rows: list[tuple[set[str], list[str]]]) -> tuple[float, float, float]:
    """Hit@1, all expected sources in top 3, and mean reciprocal rank."""
    hit_at_one = all_at_three = mrr = 0.0
    for expected, ranked in rows:
        hit_at_one += bool(ranked and ranked[0] in expected)
        all_at_three += expected.issubset(ranked[:3])
        mrr += next((1 / rank for rank, source in enumerate(ranked, start=1) if source in expected), 0)
    n = len(rows)
    return hit_at_one / n, all_at_three / n, mrr / n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--semantic", action="store_true", help="Use MiniLM (first run downloads model)")
    parser.add_argument("--csv", type=Path, help="Write per-question rankings to this file")
    args = parser.parse_args()
    inputs = sorted((SAMPLE_DOCS_DIR / "compare").glob("*.txt"))
    index = index_documents(
        [str(path) for path in inputs],
        embeddings=None if args.semantic else LexicalEmbeddings(),
    )
    rows, details = [], []
    try:
        for question, expected in CASES:
            ranked = list(dict.fromkeys(
                passage["metadata"]["source"] for passage in search_documents(question, index)
            ))
            rows.append((expected, ranked))
            details.append((question, ";".join(sorted(expected)), ";".join(ranked)))
    finally:
        index.close()
    hit, all_sources, mrr = evaluate(rows)
    print(f"{'MiniLM' if args.semantic else 'Offline lexical baseline'} | {len(rows)} synthetic cases")
    print(f"Hit@1 {hit:.1%} | All expected sources@3 {all_sources:.1%} | MRR {mrr:.3f}")
    if args.csv:
        with args.csv.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["question", "expected_sources", "ranked_sources"])
            writer.writerows(details)


if __name__ == "__main__":
    main()
