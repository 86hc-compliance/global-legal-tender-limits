# Study Protocol & Data Methodology: Global Legal Tender Limits (ISO 3166 × ISO 4217 Statutory Dataset, `v1.0.0`)

- **Registration Type**: Open-Ended Registration (Retrospective / Ongoing Secondary-Data Statutory Coding Protocol)
- **Publisher / Compiling Institution**: HC BUSINESS LIMITED (86HC Research), Hong Kong SAR, China (CR No. `2442486`, BRN `66820292`, TCSP Licence No. `TC006431`, Wikidata [`Q141959265`](https://www.wikidata.org/wiki/Q141959265))
- **Licence**: CC-BY-4.0 (data, schemas, compiled artifacts, documentation) · MIT (scripts, examples, tests, CI workflows)
- **Source Repository**: https://github.com/86hc-compliance/global-legal-tender-limits
- **Zenodo Concept DOI**: `10.5281/zenodo.25626666` (v1.0.0 Version DOI: `10.5281/zenodo.25626667`, https://zenodo.org/records/25626667)
- **Personal Data Status**: Zero Personal Data (100% public statutory law and official gazettes; compliant with Hong Kong Personal Data (Privacy) Ordinance, Cap. 486)

---

## 1. Research Objective & Scope

This protocol documents the observational statutory-coding methodology, relational schema, evidence-tier standard, and automated validation gates governing **`global-legal-tender-limits` `v1.0.0`**. Informal payment references routinely conflate three legally distinct concepts: (a) denomination-level statutory legal tender acceptance limits, (b) supranational or territory-level monetary union rule inheritance, and (c) retail mandatory cash-acceptance duties or anti-money-laundering (AML) cash-payment ceilings. This study constructs a single normalized, machine-readable, auditable baseline separating all three layers across:

- **259 jurisdictions**: all 249 ISO 3166-1 countries/territories plus 10 ISO 3166-2 subdivisions and supranational monetary unions (`EU`, `GB-ENG`, `GB-WLS`, `GB-SCT`, `GB-NIR`, `XU-XOF`, `XU-XAF`, `XU-XCD`, `XU-XPF`, `XU-XCG`).
- **155 active circulating ISO 4217 fiat currencies**: synchronized to SIX Group List One (`2026-09-17`, Amendment No. 180).
- **270 jurisdiction–currency mappings** (`267 legal_tender`, `2 customary_tender`, `1 subdivision_divergent`).
- **1,961 direct statutory denomination rules** across **158 rule files** (`105` inheritance links → **`3,435` effective rows** across `257` jurisdictions).
- **46 retail cash-acceptance & AML cash-ceiling policies** covering **100% of G20 economies** (including 2026 mandates in Australia `F2025L01580` and Sweden `Lag 2026:769`).

---

## 2. Four-Tier Provenance Standard & Automated CI Anti-Inflation Gates (Gates A–G)

Every statutory rule carries an explicit `verification_tier` and `circulation_status` (`circulating`: `1,909`, `withdrawn_still_legal_tender`: `28`, `commemorative_legal_tender`: `7`, `demonetized`: `17`). Automated validation (`scripts/validate.py`) enforces:

- **Primary Statute Verbatim (`primary_statute_verbatim`)**: `1,856` rules (`94.65%`, `190` jurisdictions by highest tier) — deep official domestic statute/PDF URL + non-null `effective_date` + verbatim inner quoted span (`>= 30` chars non-CJK / `>= 12` chars CJK).
- **Monetary Treaty (`monetary_treaty`)**: `79` rules (`4.03%`, `66` jurisdictions) — deep official union/treaty URL + `effective_date` + verbatim quote (`EU`, `XU-XOF`, `XU-XAF`, `XU-XCD`, `XU-XCG`).
- **Central Bank Official (`central_bank_official`)**: `0` rules (`0.00%`, `0` jurisdictions).
- **Secondary Compilation (`secondary_compilation`)**: `26` rules (`1.33%`, `2` jurisdictions: `ER` `12` rules, `KP` `14` rules) — honestly retained where no accessible sovereign legislative portal publishes the operative primary text; **zero numeric caps or demonetizations** permitted.

Key summary provenance metrics (`v1.0.0`):
- Primary-source/treaty files: **`156 / 158` (`98.7%`)**
- Deep official URLs: **`1,961 / 1,961` (`100.0%`)** rules · **`46 / 46` (`100.0%`)** policies
- Verified `effective_date`: **`1,961 / 1,961` (`100.0%`)**
- Confirmed Wayback Machine HTTP 200 snapshots: **`1,399 / 1,961` (`71.34%`, `115` files)** · **`35 / 46` (`76.09%`)** policies
- Unverified numeric caps: **`0`**
- External legal peer reviews (`reviewed_by`): **`0 / 1,961`** (open call via GitHub Issue Template `peer-review.yml`)

Automated hard gates (`scripts/validate.py`):
- **Gate A**: Zero `max_amount`, `max_count`, or `not_legal_tender` rules at `secondary_compilation`.
- **Gate B**: Banned non-primary mirror, NGO, FAQ, and object-storage hosts (`lawphil.net`, `tile.loc.gov`, `decree.om`, `rwandalii.org`, non-KR `world.moleg.go.kr`, provincial `safe.gov.cn`, `/faqs.aspx`, `*.r2.dev`).
- **Gate C**: Row-level excerpt separation between active vs. demonetized/not-legal-tender rows and between unlimited banknotes vs. capped/delegated coins; purity check preventing numeric claims inside `delegated_to_authority` excerpts/notes.
- **Gate D**: Statute-date anachronism guard ensuring `effective_date` never precedes the earliest enactment year cited in `legal_basis`.
- **Gate E**: `circulation_status` semantic consistency.
- **Gate F**: 100% deep official URLs across `cash_acceptance_policies.json`.
- **Gate G**: Anti-contradiction guard barring legacy lower-tier labels inside primary-statute/treaty `notes`.

---

## 3. Reproducibility & Archival Integrity

All raw JSON tables validate against Draft 2020-12 JSON Schemas (`schema/*.schema.json`) and compile via `scripts/build.py` into:
- `dist/legal_tender.sqlite` (6 normalized tables + FK/CHECK constraints + 4 views)
- `dist/legal_tender_full.csv`, `dist/legal_tender_effective.csv`, `dist/cash_acceptance_policies.csv` (UTF-8 without BOM, LF, RFC 4180)
- `dist/coverage_matrix.json`, `dist/legal_tender_full.json`
- `dist/SHA256SUMS.txt` and Frictionless `datapackage.json` (`170` hashed resources)

All payment validation calculations (`examples/check_payment.py`) use exact `decimal.Decimal` arithmetic. Deterministic unit tests (`tests/test_dataset.py`, `40` tests) pass locally and in GitHub Actions CI.

---

## 4. Funding, Neutrality & Non-Commercial Disclosure

This study is self-funded by **HC BUSINESS LIMITED (86HC Research)** with **zero** funding, sponsorship, or editorial direction from payment card networks, cash-processing/minting lobbies, or any sovereign central bank. No personal data is collected or processed. All code and compiled tables are openly licensed for academic, regulatory, and commercial re-use with attribution.
