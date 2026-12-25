"""Retrieve, prompt, model and parse as one LangChain (LCEL) chain."""
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableParallel, RunnablePassthrough
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

import config


PROMPT_PATH = Path(__file__).parent / "prompts" / "answer.txt"  # works from any folder
COLLECTION_NAME = "regulations"  # not regulations_lc: "What is a DPIA?" sits on the 0.44 threshold there

PROMPT = ChatPromptTemplate.from_template(PROMPT_PATH.read_text())

REFUSAL = {"answer": "Not in my sources.", "sources": [], "refused": True}


def refusal() -> dict:
    """A fresh copy, so a caller changing its sources list cannot change the constant."""
    return {**REFUSAL, "sources": []}


def regulation_filter(regulation: str | None) -> dict | None:
    """Chroma metadata filter for one regulation, or None to search all of them."""
    return {"regulation": regulation} if regulation else None


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    """The collection ingest.py built, opened through LangChain."""
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=OpenAIEmbeddings(model=config.EMBED_MODEL),
        persist_directory=config.CHROMA_DIR,
    )


def format_docs(docs: list[Document]) -> str:
    """Number the passages as '[n] (regulation, p. page) text', one per line."""
    lines = []
    for n, doc in enumerate(docs, start=1):
        text = " ".join(doc.page_content.split())
        lines.append(f"[{n}] ({doc.metadata['regulation']}, p. {doc.metadata['page']}) {text}")
    return "\n".join(lines)


@lru_cache(maxsize=8)
def build_chain(k: int = config.TOP_K, regulation: str | None = None) -> Runnable:
    """question -> {"docs": top-k passages, "question": ..., "answer": text}."""
    search_kwargs: dict[str, Any] = {"k": k}
    if regulation:
        search_kwargs["filter"] = regulation_filter(regulation)
    if config.SEARCH_TYPE == "mmr":
        search_kwargs["fetch_k"] = config.MMR_FETCH_K
    retriever = get_vectorstore().as_retriever(
        search_type=config.SEARCH_TYPE, search_kwargs=search_kwargs
    )
    llm = ChatOpenAI(model=config.CHAT_MODEL, temperature=0)
    generate = PROMPT | llm | StrOutputParser()

    # keep the retrieved docs next to the answer, so the sources can be built from them
    return (
        RunnableParallel(docs=retriever, question=RunnablePassthrough())
        | RunnablePassthrough.assign(
            answer=(lambda x: {"context": format_docs(x["docs"]), "question": x["question"]}) | generate
        )
    )


def build_sources(docs: list[Document], scores: dict[str, float]) -> list[dict]:
    """Same order as the context, so [n] in the answer is sources[n-1]."""
    sources = []
    for n, doc in enumerate(docs, start=1):
        text = " ".join(doc.page_content.split())
        score = scores.get(doc.id or "")
        sources.append({
            "n": n,
            "regulation": doc.metadata["regulation"],
            "page": doc.metadata["page"],
            "score": round(score, 3) if score is not None else None,
            "snippet": text[:200],
        })
    return sources


def answer(question: str, k: int = config.TOP_K, regulation: str | None = None) -> dict:
    """Answer one question from the retrieved passages, with its sources; regulation=None searches all."""
    # guardrail: a weak best match means the question is outside the library, so skip the chat call
    # same filter as the retriever, so the scores and the sources come from the same search;
    # mmr picks its chunks from the top MMR_FETCH_K matches, so score that many to cover them all
    score_k = config.MMR_FETCH_K if config.SEARCH_TYPE == "mmr" else k
    scored = get_vectorstore().similarity_search_with_relevance_scores(
        question, k=score_k, filter=regulation_filter(regulation)
    )
    if not scored or scored[0][1] < config.SIMILARITY_THRESHOLD:
        return refusal()

    result = build_chain(k, regulation).invoke(question)

    # the model can still refuse when the passages scored well but do not answer the question
    if result["answer"].strip() == REFUSAL["answer"]:
        return refusal()

    scores = {doc.id: score for doc, score in scored if doc.id}
    return {
        "answer": result["answer"],
        "sources": build_sources(result["docs"], scores),
        "model": config.CHAT_MODEL,
        "k": k,
        "regulation": regulation,
    }


def print_result(result: dict, show_scores: bool = False) -> None:
    """The answer, then the numbered source list."""
    print(result["answer"])
    print()
    for source in result["sources"]:
        score = f"  (score {source['score']})" if show_scores else ""
        print(f"[{source['n']}] {source['regulation']} p.{source['page']}{score}  {source['snippet']}")


QUESTIONS = [
    "What is a DPIA?",
    "What is the right to erasure?",
    "What does Chinese law say about DPIAs?",  # out of scope, should be refused
    "What is Fish?",  # out of scope, should be refused
]


if __name__ == "__main__":
    # rag_chain.py "question", or no arguments for the demo run
    questions = sys.argv[1:2] or QUESTIONS
    for question in questions:
        print(f"### {question}")
        print_result(answer(question), show_scores=True)
        print()
