"""Score retrieval on the golden set: how many of the top-k passages are relevant?"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so "python eval/retrieval_eval.py" finds the modules in the root

import config
from tune import retrieved_pages

GOLDEN_PATH = ROOT / "eval" / "golden.json"
K = 5


def load_in_scope() -> list[dict]:
    """The golden questions that have an answer in the sources; refusals have no relevant pages."""
    questions = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    return [question for question in questions if question["in_scope"]]


def mark_relevant(retrieved: list[tuple[str, int]], regulation: str, expected_pages: list[int]) -> list[bool]:
    """One True/False per passage, in rank order.

    The regulation must match too: page 53 exists in all three PDFs.
    """
    relevant = []
    for retrieved_regulation, retrieved_page in retrieved:
        if retrieved_regulation == regulation and retrieved_page in expected_pages:
            relevant.append(True)
        else:
            relevant.append(False)
    return relevant


def precision_at_k(relevant: list[bool], k: int) -> float:
    """Share of the top k passages that are relevant."""
    return sum(relevant[:k]) / k


def evaluate(k: int = K) -> list[dict]:
    """Retrieve once per question, with no regulation filter, and score the passages."""
    rows = []
    for question in load_in_scope():
        retrieved = retrieved_pages(question["question"], k, config.SEARCH_TYPE)
        relevant = mark_relevant(retrieved, question["regulation"], question["expected_pages"])
        rows.append({
            "id": question["id"],
            "regulation": question["regulation"],
            "expected_pages": question["expected_pages"],
            "retrieved": retrieved,
            "relevant": relevant,
            "precision": precision_at_k(relevant, k),
        })
    return rows


def format_retrieved(row: dict) -> str:
    """Page numbers in rank order: * marks a relevant one, a prefix marks another regulation."""
    pages = []
    for (regulation, page), is_relevant in zip(row["retrieved"], row["relevant"]):
        text = str(page) if regulation == row["regulation"] else f"{regulation}:{page}"
        pages.append(text + "*" if is_relevant else text)
    return ", ".join(pages)


def print_table(rows: list[dict], k: int = K) -> None:
    """One line per question, then the mean."""
    print(f"{'id':<5} {'regulation':<11} {f'precision@{k}':<12} {'retrieved (* = relevant)':<42} expected")
    for row in rows:
        expected = ", ".join(str(page) for page in row["expected_pages"])
        print(f"{row['id']:<5} {row['regulation']:<11} {row['precision']:<12.2f} "
              f"{format_retrieved(row):<42} {expected}")

    mean = sum(row["precision"] for row in rows) / len(rows)
    print(f"\nmean precision@{k}: {mean:.3f}  ({len(rows)} questions)")


if __name__ == "__main__":
    print_table(evaluate())
