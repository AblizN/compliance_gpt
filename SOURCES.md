# Sources

This document records the provenance of every regulatory text used by ComplianceGPT. Each entry identifies the exact version of the source document so that ingestion, embeddings, and answers can be traced back to a specific, verifiable text.

## Regulatory Documents

Files live in `data/raw/`.

| Regulation | Source | Version | Downloaded | File |
|------------|--------|---------|------------|------|
| GDPR (EU) 2016/679 | [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj) | OJ L 119, 2016-05-04 | 2026-10-05 | `gdpr.pdf` |
| HIPAA, 45 CFR Part 164 | [govinfo](https://www.govinfo.gov/content/pkg/CFR-2025-title45-vol2/pdf/CFR-2025-title45-vol2-part164.pdf) | CFR edition of 2025-10-01 | 2026-12-19 | `hipaa.pdf` |
| EU AI Act (EU) 2024/1689 | [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) | OJ L 2024/1689, 2024-07-12 | 2026-12-19 | `ai_act.pdf` |

## Notes on the HIPAA source

HHS used to publish one combined PDF of the HIPAA Administrative Simplification rules (45 CFR Parts 160, 162 and 164, unofficial, amended through 2013-03-26). It is no longer served: the file returns 404 and its guidance page denies access.

The HIPAA text here comes instead from the official annual Code of Federal Regulations on govinfo.gov, published by the U.S. Government Publishing Office:

- Part 164 is the one used. It holds the Security Rule (Subpart C), the Breach Notification Rule (Subpart D) and the Privacy Rule (Subpart E), which are the obligations a compliance question asks about.
- Part 160 (general definitions, preemption and enforcement) is left out. Part 164 defines its own key terms, such as breach and unsecured protected health information.
- Part 162 (transaction and code set standards for billing) is left out. It holds no privacy or security obligations.

The file starts with the last lines of section 162.1902, because the CFR prints parts back to back on shared pages.

## Notes on the EU AI Act source

The file is the original text published in the Official Journal. EUR-Lex also offers a consolidated version that includes later amendments. If answers need the amended text, replace the file and revise its row.

## Conventions

- All dates use ISO 8601 format (`YYYY-MM-DD`).
- Only official publishers are used as sources (EUR-Lex for EU legislation, govinfo.gov for U.S. federal regulations).
- When a source is updated, the existing row is revised and the new version is re-ingested.

## Storage Decision

Source PDFs are committed to git under `data/raw/`, not downloaded by script.

- Reproducibility: the ingested file is pinned to a commit.
- Size: all three files together are about 4 MB, the largest being the EU AI Act at 2.6 MB.
- Simplicity: no download step is needed to re-run ingestion. The official sites also block scripted downloads, so a download script would not be reliable.
