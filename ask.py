"""Ask ComplianceGPT one question from the command line."""
import argparse

import config
from rag_chain import answer, print_result


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask a question about the regulations in the library.")
    parser.add_argument("question", help="the question to ask, in quotes")
    parser.add_argument("--k", type=int, default=config.TOP_K,
                        help=f"passages to retrieve (default {config.TOP_K})")
    parser.add_argument("--show-scores", action="store_true",
                        help="print the similarity score next to each source")
    parser.add_argument("--regulation", choices=config.REGULATIONS,
                        help="search only this regulation (default: all)")
    args = parser.parse_args()

    result = answer(args.question, k=args.k, regulation=args.regulation)
    print_result(result, show_scores=args.show_scores)


if __name__ == "__main__":
    main()


