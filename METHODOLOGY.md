# Methodology & Provenance Standard (`v1.0.0`)

This document specifies the legal taxonomy, evidence-tier rules, automated CI gates, coding conventions, independence disclosures, and peer-review SLA governing **`global-legal-tender-limits`**.

---

## 1. Three-Layer Legal Taxonomy

Legal rules governing physical cash are frequently conflated in informal sources. This dataset strictly separates three distinct legal concepts into normalized relational layers:

1. **Statutory Legal Tender Limits (`data/rules/*.json`)**
   Denomination-level rules governing whether a banknote or coin legally discharges a monetary obligation when tendered for payment, and up to what statutory cap (piece count or monetary value, per denomination or across a combined `limit_group`).
2. **Monetary Union & Territory Inheritance (`data/rule_inheritance.json`)**
   Declarative links mapping member states, territories, and dollarized jurisdictions to their governing supranational or sovereign statutory source (e.g., Eurozone members → `EU`, WAEMU → `XU-XOF`, CEMAC → `XU-XAF`, ECCU → `XU-XCD`, CFP Franc → `XU-XPF`, Caribbean Guilder → `XU-XCG`, dollarized economies → `US`). Rules are never manually duplicated across member states; the SQL view `v_legal_tender_effective` expands them deterministically (with `NULL` self-inheritance fields on `direct` rows, plus `inheritance_source_url` and `currency_minor_unit`).
3. **Retail Cash Acceptance & AML Cash Payment Caps (`data/cash_acceptance_policies.json`)**
   Separate policy layer recording (a) `policy_status` (`in_force` vs. `enacted_pending`, distinguishing active national bans from future EU AMLR applicability on `2027-07-10`), (b) whether merchants may lawfully decline cash by prior notice or contract, (c) any statutory consumer **mandatory cash-acceptance ceiling** (`retail_cash_mandatory_cap_amount` / `retail_cash_mandatory_cap_currency`, e.g., Norway *Finansavtaleloven* § 2-1 `NOK 20,000`), and (d) statutory anti-money-laundering (AML) or tax ceilings on large cash payments (`aml_cash_limit_amount` / `aml_cash_limit_currency`, `aml_cash_limit_operator`: `lt` = strictly below threshold allowed, `lte` = up to and including threshold allowed). Examples: EU AMLR `(EU) 2024/1624` Art. 80 (`lte €10,000`, `enacted_pending`), Netherlands *Wwft* Art. 1f (`lt €3,000`, goods traders only, eff. `2026-01-01`), Denmark *Hvidvaskloven* § 5 (`lt DKK 15,000`), Norway *Hvitvaskingsloven* § 5 (`lt NOK 40,000`), Croatia NN 151/22 (`lt €10,000`), Poland *Entrepreneurs' Law* Art. 19 (`lte PLN 15,000`, B2B only), and Qatar Law No. 4/2022 (`lte QAR 50,000`, `sector_specific`). Neither policy layer alters a denomination's underlying legal tender status.

Additionally, `data/country_currencies.json` explicitly labels `tender_status` on every mapping:
- `legal_tender`: Formal statutory legal tender (must be covered by direct or inherited rules).
- `customary_tender`: Bilateral customary acceptance at par without domestic statutory legal tender caps (e.g., `BN`/`SGD` and `SG`/`BND` under the 1967 Currency Interchangeability Agreement).
- `subdivision_divergent`: Parent state entry whose statutory rules diverge at subdivision level (`GB`/`GBP`, resolved via `GB-ENG`, `GB-WLS`, `GB-SCT`, `GB-NIR`).

---

## 2. Four-Tier Provenance Standard & CI Anti-Inflation Gates

Coverage alone does not establish authority. Every rule in `data/rules/*.json` carries a `verification_tier` strictly enforced by **`scripts/validate.py`** to prevent inflating summaries into "primary statutes":

| Tier (`verification_tier`) | Meaning | Automated CI Requirements (`scripts/validate.py`) |
| :--- | :--- | :--- |
| **`primary_statute_verbatim`** | Sovereign or sub-national primary legislation verified directly against an official legislative text, gazette, statutory PDF, or official central bank statutory reproduction | Deep non-homepage official `source_url` **+** non-null `effective_date` **+** inner quoted span inside `"..."`, `“...”`, `「...」`, or `«...»` (`>= 30` chars non-CJK / `>= 12` chars CJK) |
| **`monetary_treaty`** | Supranational monetary union treaty, council regulation, or binding bilateral currency treaty | Deep non-homepage official treaty `source_url` **+** non-null `effective_date` **+** inner quoted span (`>= 30` chars non-CJK / `>= 12` chars CJK) |
| **`central_bank_official`** | Official central bank explainer, legal tender FAQ, regulatory circular, or legislation index page (not a verbatim primary-statute quotation) | Deep non-homepage `source_url` |
| **`secondary_compilation`** | Compiled from secondary legal references, central bank homepages, or summaries pending verbatim primary-statute extraction | Allowed only when labelled honestly as `secondary_compilation`; **never** permitted for `max_amount`, `max_count`, or `not_legal_tender` |

Hard gates enforced on every CI run (`v1.0.0` Gates A–G + completeness):
- **Gate A — Zero unverified numeric caps or demonetizations**: No rule with `limit_type` in `{"max_amount", "max_count", "not_legal_tender"}` may carry `verification_tier="secondary_compilation"` (`unverified_numeric_caps = 0`).
- **Gate B — Mirror, NGO, FAQ & object-storage host bans**: `lawphil.net`, `elischolar.library.yale.edu`, `suseso.gob.cl`, `lac.org.na`, `decree.om`, `rwandalii.org`, `tile.loc.gov`, non-KR `world.moleg.go.kr`, provincial `safe.gov.cn`, and `/faqs.aspx` paths are banned from Gold Tier (`primary_statute_verbatim` and `monetary_treaty`). Anonymous `*.r2.dev` object-storage mirrors are banned across **all tiers**.
- **Gate C — Row-level Gold Tier excerpt granularity & delegated purity**: Active and `not_legal_tender`/`demonetized` rows may not share identical `legal_excerpt` text, nor may banknotes and capped/delegated coins (whether under differing or identical `legal_basis`). Rows with `limit_type="delegated_to_authority"` may not assert concrete numeric caps (`capped at`, `not exceeding`, `up to <N>`) in `legal_excerpt` or `notes`.
- **Gate D — Statute-date anachronism check**: `effective_date` may never precede the earliest primary enactment year in `legal_basis` (universal 4-digit year parser ignoring `Rev. Ed.`, `Revision`, `Consolidated`, and `Amendment` suffixes; applied to both Gold Tier rules and `cash_acceptance_policies.json`).
- **Gate E — Explicit `circulation_status` consistency**: Every denomination specifies `circulating`, `withdrawn_still_legal_tender`, `commemorative_legal_tender`, or `demonetized` (`demonetized` requires `limit_type="not_legal_tender"`; `circulating` forbids `"withdrawn from active circulation"` in `legal_excerpt`).
- **Gate F — 100% deep URLs in `cash_acceptance_policies.json`**: Shallow root homepages are rejected.
- **Gate G — Anti-contradiction `notes` guard**: Gold Tier rows (`primary_statute_verbatim` / `monetary_treaty`) may not retain contradictory legacy tier labels (`secondary_compilation` / `central_bank_official`) in `notes`.
- **Completeness gate**: Every `(jurisdiction_code, currency_code)` pair marked `tender_status="legal_tender"` in `country_currencies.json` must resolve in direct rules or `rule_inheritance.json`.
- **Zero placeholder/wiki sources**: `wikipedia.org`, `example.com`, `example.org`, `localhost`, `127.0.0.1`, and bare `https://www.un.org/` are rejected.
- **Archive host validation & zero-fabrication policy**: When present, `archive_url` must belong to a recognized permanent snapshot service (`web.archive.org`, `perma.cc`, `archive.ph`, or `archive.today`). No archive URL is ever fabricated. `scripts/archive_urls.py` and the manual GitHub Actions workflow `.github/workflows/archive-snapshots.yml` query the Wayback Machine CDX API (with Availability API fallback and HTTP `429`/`503` backoff) and persist **only** confirmed HTTP 200 snapshots (`1,399 / 1,961` rule rows across `115` files and `35 / 46` cash policies archived in `v1.0.0`).
- **Peer-review consistency**: Setting `review_date` requires a non-null `reviewed_by` attribution.
- **Deterministic artifact integrity**: `scripts/build.py` outputs UTF-8 (no BOM) CSVs, aligns `circulation_status` column order across `v_legal_tender_full` and `v_legal_tender_effective`, embeds `v_legal_tender_effective` inside `dist/legal_tender_full.json`, writes `dist/SHA256SUMS.txt`, and generates Frictionless-compliant `datapackage.json` (`profile: "data-package"`, `homepage`, resource `title`/`description`, CSV Table Schemas, `jsonSchema` pointers, and `sha256:` hashes across all 170 resources). Because SQLite writes the runtime `libsqlite3` `SQLITE_VERSION_NUMBER` at header offset `96:100`, cross-OS/Python CI verifies byte-level determinism across all CSV/JSON text artifacts and validates SQLite schema, foreign keys, views, and statutory behaviour via unit tests. Standalone platform bundles (`build/huggingface`, `build/kaggle`) receive a trimmed self-contained `datapackage.json` containing only bundled `dist/*` resources (`0` dangling paths).

---

## 3. Coding Conventions

- **ISO 3166-1 / 3166-2 + Supranational Codes**: `data/countries.json` includes all 249 ISO 3166-1 countries/territories plus 10 subdivisions/monetary unions (`EU`, `GB-ENG`, `GB-WLS`, `GB-SCT`, `GB-NIR`, `XU-XOF`, `XU-XAF`, `XU-XCD`, `XU-XPF`, `XU-XCG`).
- **ISO 4217 Synchronization**: `data/currencies.json` tracks all 155 active circulating fiat currencies synchronized with SIX Group List One (`2026-09-17`, Amendment No. 180, including `BG → EUR`, `XCG`, `ZWG`, `SLE`, `VED`, and `VES`). Precious metals, unit-of-account funds, and test codes are excluded.
- **Five-Value `limit_type` Taxonomy (Zero-Guesswork Rule)**:
  - `unlimited` — Legal tender with no statutory piece-count or amount cap.
  - `max_amount` — Monetary cap (per denomination or shared `limit_group`).
  - `max_count` — Piece-count cap (per denomination or shared `limit_group`).
  - `not_legal_tender` — Statutorily non-legal-tender or retired/demonetized instrument.
  - `delegated_to_authority` — Primary statute explicitly delegates coin limits to subordinate central bank directives/orders. No speculative numeric cap is invented; `examples/check_payment.py` raises `DELEGATED_STATUTORY_LIMIT`.
- **Shared Caps (`limit_group`)**: Combined caps across multiple denominations (e.g., `EU` 50-coin cap, `GB` bronze `1p`+`2p` 20p cap, `HK` sub-dollar `10¢`+`20¢`+`50¢` HK$2 cap, `IN` `₹1` note + `₹1+` coins `₹1,000` cap) use deterministic `limit_group` identifiers validated for cross-row consistency.
- **Exact Arithmetic & Display Labels**: `examples/check_payment.py` evaluates all monetary sums, thresholds, and JSON output fields using Python `decimal.Decimal` formatted as exact decimal strings (zero binary floating-point rounding or `float` output serialization). Note that `denomination_label` is display-only (preserving local phrasing such as `1p`, `100 Kč`, or `50 dirhams`); programmatic joins should always key on `(currency_code, instrument_type, denomination)`. Pass `--include-policy` to receive a separate `policy_advisory` block from `v_cash_policies_full` without conflating AML/retail caps with statutory denomination legal tender status.

---

## 4. Independence & Conflict-of-Interest Statement

- **Publisher**: **HC BUSINESS LIMITED (86HC Research)**, an independent Hong Kong SAR, China Trust or Company Service Provider (**TCSP Licence No. `TC006431`**, Companies Registry No. `2442486`, Wikidata entity [`Q141959265`](https://www.wikidata.org/wiki/Q141959265)).
- **Funding Independence**: This dataset is self-funded and receives **zero** funding, sponsorship, or editorial direction from payment card networks, cash-processing/minting industry lobbies, or any sovereign central bank.
- **Strict Non-Commercial Repository Policy**: This repository contains **zero** advertisements, commercial service quotes, lead-generation CTAs, or affiliate links. Institutional attribution is provided solely for accountability, licensing, and scholarly citability.
- **Non-Legal-Advice Notice**: This dataset is an informational and engineering reference resource, not legal advice. For binding compliance opinions in a specific jurisdiction, consult qualified local counsel and the latest official gazette.

---

## 5. Peer Review & Error-Correction SLA

1. **Submitting Statutory Corrections**: Use the [Law Update Issue Template](.github/ISSUE_TEMPLATE/law-update.yml) or open a pull request citing a deep official legislative/central-bank URL and effective date (verbatim quote required for Gold Tier updates).
2. **Independent Peer Review**: Local legal practitioners, central bank staff, and researchers may attest to a jurisdiction's rules using the [Peer Review Issue Template](.github/ISSUE_TEMPLATE/peer-review.yml), recording `reviewed_by` (name, affiliation, ORCID, or GitHub handle) and `review_date` (`YYYY-MM-DD`).
3. **Response Targets**:
   - Confirmed statutory errors (wrong cap, wrong article citation, demonetized instrument): **triaged within 7 business days**, patched and released in the next patch version (`v1.x.y`).
   - Major monetary reforms (new currency, union accession, AML ceiling entry into force): tracked upon official gazette publication with updated `effective_date` and `policy_status`.
   - Monthly automated link health audits run via `.github/workflows/link-check.yml` using `scripts/audit_urls.py` (with `certifi` CA bundle, retries, per-tier breakdown, and plain `http://` warnings).

---

## 6. Versioning, Licensing & Archival Reproducibility

Releases follow Semantic Versioning (`MAJOR.MINOR.PATCH`):
- `MAJOR`: breaking schema or relational view changes.
- `MINOR`: new jurisdictions, Gold Tier provenance upgrades, or new data layers.
- `PATCH`: statutory corrections, URL updates, archive snapshots, or typo fixes.

Dual licensing is physically separated:
- **MIT License** ([`LICENSE-CODE`](LICENSE-CODE)) for `scripts/`, `examples/`, `tests/`, and `.github/`.
- **CC-BY-4.0** ([`LICENSE-DATA`](LICENSE-DATA)) for `data/`, `dist/`, `schema/`, `datapackage.json`, and documentation.

Each release publishes compiled artifacts accompanied by `dist/SHA256SUMS.txt` and Frictionless metadata (`datapackage.json`), designed for immutable Zenodo DOI archiving via `scripts/package_release.py` and GitHub Releases.

---

## 7. ISO 3166 Nomenclature & Neutrality Notice

Table `countries.json` adopts authoritative **ISO 3166-1** statistical and monetary-jurisdiction codes (spanning sovereign states, special administrative regions, and separate currency territories), alongside ISO 3166-2 subdivisions and supranational monetary unions. In alignment with official ISO 3166-1 designations and UN statistical practice, **`HK` (`Hong Kong SAR, China`)**, **`MO` (`Macao SAR, China`)**, and **`TW` (`Taiwan, Province of China`)** all carry `parent_code: "CN"`. Bilaterally or UN-disputed territories (`FK`, `GS`, `IO`, `EH`, `PS`) carry `parent_code: null` and use standard ISO/UN statistical designations solely for monetary-law reference without expressing political positions.
