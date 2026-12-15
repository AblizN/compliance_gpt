import os
import time

import config

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

COLLECTION_NAME = "regulations_lc"
REGULATION = "gdpr"


if __name__ == "__main__":
    t0 = time.perf_counter()

    pages = PyPDFLoader(os.path.join(config.RAW_DIR, "gdpr.pdf")).load()
    pages = [p for p in pages if p.page_content.strip()]  # skip empty pages
    for p in pages:
        p.metadata["page"] += 1  # PyPDFLoader is 0-based; match ingest.py's 1-based pages

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents(pages)

    # keep only the fields we use, number chunks within each page, build stable ids
    ids = []
    chunk_index = 0
    previous_page = None
    for chunk in chunks:
        page = chunk.metadata["page"]
        chunk_index = chunk_index + 1 if page == previous_page else 0
        previous_page = page
        chunk.metadata = {
            "regulation": REGULATION,
            "page": page,
            "chunk_index": chunk_index
        }
        ids.append(f"{REGULATION}-p{page}-c{chunk_index}")
    assert len(set(ids)) == len(ids)

    # same ids on a rerun means upsert, not duplicates
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=OpenAIEmbeddings(model=config.EMBED_MODEL),
        ids=ids,
        collection_name=COLLECTION_NAME,
        persist_directory=config.CHROMA_DIR,
        collection_metadata={"hnsw:space": "cosine"},
    )

    print("pages", len(pages))
    print("chunks", len(chunks))
    print("time consumed", f"{time.perf_counter() - t0:.2f}s")
    print("collection count", vectorstore._collection.count())
