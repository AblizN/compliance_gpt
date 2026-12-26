# ComplianceGPT

## What it is
A retrieval-augmented generation (RAG) system that answers questions over GDPR, HIPAA and the EU AI Act.

## Who it is for
Compliance teams who need answers they can cite, not just answers that sound right.

## Why this approach
Every answer is traced back to the official regulation text, and when the text doesn't cover a question, it says so instead of guessing.

## Quickstart

Requires Python 3.13 and an OpenAI API key.

```bash
git clone https://github.com/AblizN/compliance_gpt.git
cd compliance_gpt
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then put your OpenAI key in .env
python ingest.py
python ask.py "What is a DPIA?"
```

Options:

- `--regulation gdpr|hipaa|ai_act` searches only that regulation. Without it, all three are searched.
- `--k 3` retrieves 3 passages instead of 5.
- `--show-scores` prints each source's similarity score.

```bash
python ask.py "What counts as a breach notification deadline?" --regulation gdpr
```

The chunked text of all three regulations is committed under `data/processed/`, so `python ingest.py` is enough. To rebuild it from the PDFs in `data/raw/`, run `python load.py` and `python chunk.py` first. See [SOURCES.md](SOURCES.md) for where each PDF comes from.

## Evaluation

[eval/golden.json](eval/golden.json) is a golden set of 20 questions: 10 on GDPR, 5 on HIPAA and 5 on the EU AI Act. 18 have an answer in the sources, and 2 do not and should be refused.

- How it was built: expected pages were chosen by reading the regulation PDFs, not from search results. `expected_pages` lists every page that states all or part of the answer.
- Page numbers are 1-based PDF pages, the same as in the answers' source list. For HIPAA they differ from the printed page numbers.
