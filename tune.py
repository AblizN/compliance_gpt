"""Compare k and search type on five questions: which pages come back?"""
import config
from rag_chain import get_vectorstore

KS = [3, 5, 8]
SEARCH_TYPES = ["similarity", "mmr"]

# (question, regulation, expected page): the page that holds the answer
QUESTIONS = [
    ("What is a data protection impact assessment and when is it required?", "gdpr", 53),  # Art. 35
    ("What rights do data subjects have?", "gdpr", 43),  # broad; Art. 15 starts the rights
    (
        "How quickly must a covered entity notify individuals after a breach of unsecured PHI?",
        "hipaa",
        13,
    ),  # 164.404, 60 days
    ("What does unsecured protected health information mean?", "hipaa", 12),  # 164.402
    ("Which AI practices are prohibited?", "ai_act", 51),  # Art. 5
]


def retrieved_pages(question, k, search_type):
    """The (regulation, page) of each chunk returned for one search_type and k."""
    search_kwargs = {"k": k}
    if search_type == "mmr":
        search_kwargs["fetch_k"] = config.MMR_FETCH_K
    retriever = get_vectorstore().as_retriever(search_type=search_type, search_kwargs=search_kwargs)
    docs = retriever.invoke(question)
    return [(doc.metadata["regulation"], doc.metadata["page"]) for doc in docs]


if __name__ == "__main__":
    for question, regulation, expected in QUESTIONS:
        print(f"### {question}  (expected {regulation} p.{expected})")
        for search_type in SEARCH_TYPES:
            for k in KS:
                pages = retrieved_pages(question, k, search_type)
                hit = (regulation, expected) in pages

                # count the chunks that came from a different regulation
                other_reg = 0
                for reg, page in pages:
                    if reg != regulation:
                        other_reg += 1

                # keep only the page numbers for printing
                page_numbers = []
                for reg, page in pages:
                    page_numbers.append(page)

                hit_text = "Y" if hit else "N"
                print(f"  {search_type:<10} k={k}  hit={hit_text}  "
                      f"other-reg={other_reg}  pages={page_numbers}")
        print()
