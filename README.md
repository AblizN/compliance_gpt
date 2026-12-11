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

Options: `--k 3` retrieves 3 passages instead of 5, and `--show-scores` prints each source's similarity score.
