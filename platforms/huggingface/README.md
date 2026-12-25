---
license: cc-by-4.0
language:
  - en
  - zh
pretty_name: "Global Legal Tender Limits (ISO 3166 × ISO 4217)"
size_categories:
  - 1K<n<10K
task_categories:
  - tabular-classification
  - question-answering
  - text-retrieval
tags:
  - legal-tender
  - iso-3166
  - iso-4217
  - central-bank
  - currency-law
  - aml
  - g20
  - compliance
  - statutory-provenance
configs:
  - config_name: legal_tender_direct
    data_files:
      - split: train
        path: dist/legal_tender_full.csv
  - config_name: legal_tender_effective
    data_files:
      - split: train
        path: dist/legal_tender_effective.csv
  - config_name: cash_acceptance_policies
    data_files:
      - split: train
        path: dist/cash_acceptance_policies.csv
---

# Global Legal Tender Limits (`v1.0.0`)

Relationally normalized open-source reference dataset of denomination-level statutory legal tender acceptance limits across all **249 ISO 3166-1 countries/territories** (+10 subdivisions and monetary unions = **259 jurisdictions**) and all **155 active circulating ISO 4217 fiat currencies** (`1,961` direct rules; `3,435` effective rows), with monetary union inheritance (`tender_status`) and a separate retail cash acceptance / AML cash ceiling layer covering **46 economies (100% of G20)**.

![Global Legal Tender Limits v1.0.0 Coverage and Provenance Overview](assets/global-overview.svg)

## Quick Load (`datasets` / `pandas`)

```python
from datasets import load_dataset

# Direct statutory denomination rules (1,961 rows)
direct = load_dataset("86hc/global-legal-tender-limits", "legal_tender_direct", split="train")

# Effective rules expanding union inheritance (3,435 rows across 257 jurisdictions)
effective = load_dataset("86hc/global-legal-tender-limits", "legal_tender_effective", split="train")

# Retail cash acceptance & AML cash-ceiling policies (46 rows, 100% G20)
policies = load_dataset("86hc/global-legal-tender-limits", "cash_acceptance_policies", split="train")
```

## Sample Preview (`cash_acceptance_policies`)

| `jurisdiction_code` | `currency_code` | `retail_cash_mandatory` | `retail_cash_mandatory_cap_amount` | `aml_cash_limit_operator` | `aml_cash_limit_amount` | `policy_status` | `effective_date` |
| :--- | :--- | :--- | ---: | :--- | ---: | :--- | :--- |
| `AU` | `AUD` | `mandatory_with_exemptions` | `500` | — | — | `in_force` | `2026-01-01` |
| `SE` | `SEK` | `mandatory_with_exemptions` | `5920` | — | — | `in_force` | `2026-07-01` |
| `NO` | `NOK` | `mandatory_with_exemptions` | `20000` | `lt` | `40000` | `in_force` | `2024-10-01` |
| `FR` | `EUR` | `mandatory_with_exemptions` | — | `lte` | `1000` | `in_force` | `2015-09-01` |
| `EU` | `EUR` | `mandatory_with_exemptions` | — | `lte` | `10000` | `enacted_pending` | `2027-07-10` |

## Provenance & Transparency

Every rule carries an auditable `verification_tier` (`primary_statute_verbatim`: `1,856`, `monetary_treaty`: `79`, `central_bank_official`: `0`, `secondary_compilation`: `26`) and explicit `circulation_status`, validated automatically with `0` unverified numeric caps (`156/158` primary-statute/treaty files, `1,961/1,961` deep URLs, `1,961/1,961` effective dates, `100%` deep URLs in `cash_acceptance_policies`, `1,399/1,961` verified Wayback HTTP 200 snapshots, `35/46` policies archived, `peer_reviewed = 0/1,961`). Full taxonomy, conflict-of-interest statement, and peer-review SLA are documented in `METHODOLOGY.md`.

## Files

- `dist/legal_tender_full.csv` — Direct statutory denomination rules (`1,961` rows, UTF-8 without BOM)
- `dist/legal_tender_effective.csv` — Direct + union-inherited effective rules (`3,435` rows, UTF-8 without BOM)
- `dist/cash_acceptance_policies.csv` — Retail cash acceptance and AML cash ceiling layer (`46` rows, 100% G20)
- `dist/legal_tender.sqlite` — Full normalized SQLite database (6 tables, 4 views)
- `dist/coverage_matrix.json` — Coverage and provenance tier breakdown
- `dist/legal_tender_full.json` — Merged JSON bundle (includes `v_legal_tender_effective`)
- `dist/SHA256SUMS.txt` — SHA-256 integrity manifest
- `datapackage.json` — Trimmed, self-contained Frictionless manifest referencing bundled `dist/*` files

## Licence & Citation

Dual-licensed: **CC-BY-4.0** for data, schemas, compiled artifacts, and docs (`LICENSE-DATA`); **MIT** for scripts, examples, tests, and CI (`LICENSE-CODE`). Permanent Concept DOI: [`10.5281/zenodo.25626666`](https://doi.org/10.5281/zenodo.25626666) (v1.0.0 record: [`10.5281/zenodo.25626667`](https://zenodo.org/records/25626667)). Published independently by **86HC Research (HC BUSINESS LIMITED)** (Hong Kong SAR, China; Wikidata: `Q141959265`). See `CITATION.cff` for full citation metadata.
