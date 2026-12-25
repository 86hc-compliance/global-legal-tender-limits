# Data Dictionary & Compliance Statement (`Global Legal Tender Limits v1.0.0`)

- **Dataset**: Global Legal Tender Limits (ISO 3166 × ISO 4217 Statutory Dataset), `v1.0.0`
- **Publisher**: HC BUSINESS LIMITED (86HC Research), Hong Kong SAR, China (CR No. `2442486`, BRN `66820292`, TCSP Licence No. `TC006431`, Wikidata [`Q141959265`](https://www.wikidata.org/wiki/Q141959265))
- **Licence**: **CC-BY-4.0** (data, schemas, compiled artifacts, documentation) · **MIT** (scripts, examples, tests, CI workflows)
- **Repository**: https://github.com/86hc-compliance/global-legal-tender-limits

---

## 1. Zero Personal Data Declaration (PDPO, Cap. 486)

This dataset compiles **exclusively public statutory legislation, monetary treaties, official government gazettes, and central bank publications**. It contains **zero personal data** within the meaning of the **Personal Data (Privacy) Ordinance (Cap. 486)** of the Laws of Hong Kong (no names, identity card numbers, residential addresses, bank account numbers, telephone numbers, or email addresses of private individuals). Field `reviewed_by` is reserved solely for voluntary, explicitly consented attribution of public peer reviewers and is currently `null` across all rows (`0 / 1,961`).

## 2. DATA.GOV.HK Terms of Use Compatibility

Released under **Creative Commons Attribution 4.0 International (CC-BY-4.0)** (`LICENSE-DATA`), permitting free-of-charge downloading, reproduction, distribution, adaptation, and **both commercial and non-commercial re-use** subject to source attribution—fully compatible with the **DATA.GOV.HK Terms and Conditions of Use**.

## 3. Technical & Encoding Conformance

- **CSV Format**: RFC 4180 compliant, **single header row**, LF line endings, comma-delimited, UTF-8 **without BOM**.
- **Character Set**: Full **ISO/IEC 10646 / Unicode UTF-8** (compatible with HKSCS for Hong Kong Traditional Chinese companion documentation).
- **Numeric Precision**: Monetary amounts and thresholds are evaluated with exact Python `decimal.Decimal` arithmetic (zero binary floating-point rounding in `examples/check_payment.py`).
- **Integrity**: Draft 2020-12 JSON Schemas (`schema/*.schema.json`), Frictionless Data Package (`datapackage.json`), and SHA-256 checksums (`dist/SHA256SUMS.txt`).

---

## 4. `dist/legal_tender_full.csv` (`1,961` rows, 37 columns)

| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | integer | Surrogate primary key |
| `jurisdiction_code` | string | ISO 3166-1/2 or monetary union code (`HK`, `GB-ENG`, `EU`, `XU-XOF`, etc.) |
| `jurisdiction_name_en` | string | English statistical jurisdiction name |
| `jurisdiction_name_zh` | string | Chinese statistical jurisdiction name |
| `jurisdiction_alpha3` | string\|null | ISO 3166-1 alpha-3 code |
| `jurisdiction_numeric_code` | string\|null | ISO 3166-1 numeric code |
| `parent_country_code` | string\|null | Parent ISO 3166-1 code (`CN` for `HK`, `MO`, `TW`; `null` for sovereign/disputed) |
| `parent_country_name_en` | string\|null | Parent English name |
| `parent_country_name_zh` | string\|null | Parent Chinese name |
| `is_subdivision` | integer (`0`/`1`) | `1` for sub-national rule units (`GB-ENG`, `GB-SCT`, etc.) |
| `currency_code` | string | ISO 4217 alpha-3 currency code |
| `currency_numeric_code` | string | ISO 4217 3-digit numeric code |
| `currency_name_en` | string | English currency name |
| `currency_name_zh` | string | Chinese currency name |
| `currency_symbol` | string | Standard currency symbol |
| `currency_minor_unit` | integer (`0–4`) | Minor-unit decimal digits (ISO 4217) |
| `is_primary_currency` | integer (`0`/`1`) | `1` if primary currency of jurisdiction |
| `tender_status` | enum | `legal_tender`, `customary_tender`, or `subdivision_divergent` |
| `instrument_type` | enum | `banknote` or `coin` |
| `denomination` | number | Numeric face value in major currency unit |
| `denomination_label` | string | Standardized display label (`HK$10`, `50¢`, `1 jiao`, etc.) |
| `circulation_status` | enum | `circulating`, `withdrawn_still_legal_tender`, `commemorative_legal_tender`, or `demonetized` |
| `limit_type` | enum | `unlimited`, `max_amount`, `max_count`, `not_legal_tender`, or `delegated_to_authority` |
| `limit_scope` | enum | `per_denomination`, `per_transaction_total`, or `none` |
| `limit_group` | string\|null | Shared cap group identifier when `limit_scope = per_transaction_total` |
| `limit_value` | number\|null | Numeric cap threshold |
| `limit_unit` | string\|null | ISO 4217 code (`max_amount`) or `coins`/`banknotes` (`max_count`) |
| `legal_basis` | string | Cited primary statute, regulation, or treaty |
| `verification_tier` | enum | `primary_statute_verbatim`, `monetary_treaty`, `central_bank_official`, or `secondary_compilation` |
| `effective_date` | date\|null | Statutory commencement date (`YYYY-MM-DD`) |
| `legal_excerpt` | string\|null | Verbatim statutory quotation (inner quoted span required for primary-statute/treaty tiers) |
| `source_url` | uri | Deep official legislative, gazette, or central-bank URL |
| `last_verified` | date | Latest verification date (`YYYY-MM-DD`) |
| `notes` | string\|null | Statutory context and edge-case notes |
| `archive_url` | uri\|null | Confirmed HTTP 200 permanent snapshot URL (`web.archive.org`, etc.) |
| `reviewed_by` | string\|null | Optional external peer reviewer attribution (currently `null`) |
| `review_date` | date\|null | External peer review date (`YYYY-MM-DD`) |

---

## 5. Additional Columns — `dist/legal_tender_effective.csv` (`3,435` rows, 31 columns)

Expands `legal_tender_rules` with `rule_inheritance` (`105` links across monetary unions and dollarized jurisdictions). Additional columns:

| Column | Type | Description |
| :--- | :--- | :--- |
| `rule_origin` | enum | `direct` or `inherited` |
| `inherited_from_code` | string\|null | Source jurisdiction/union code (`EU`, `US`, `XU-XOF`, etc.) |
| `inheritance_basis` | string\|null | Legal basis for rule inheritance |
| `inheritance_source_url` | uri\|null | Official URL verifying inheritance relationship |

---

## 6. `dist/cash_acceptance_policies.csv` (`46` rows, 22 columns, 100% G20)

| Column | Type | Description |
| :--- | :--- | :--- |
| `jurisdiction_code` | string | ISO 3166-1/2 or union code |
| `jurisdiction_name_en` | string | English jurisdiction name |
| `jurisdiction_name_zh` | string | Chinese jurisdiction name |
| `currency_code` | string | ISO 4217 currency code |
| `currency_name_en` | string | English currency name |
| `currency_symbol` | string | Currency symbol |
| `policy_status` | enum | `in_force` or `enacted_pending` (e.g., EU AMLR `2027-07-10`) |
| `retail_cash_mandatory` | enum | `mandatory`, `mandatory_with_exemptions`, `contractual_opt_out_allowed`, or `sector_specific` |
| `retail_cash_mandatory_cap_amount` | number\|null | Consumer mandatory cash-acceptance ceiling (e.g., `AUD 500`, `SEK 5,920`, `NOK 20,000`) |
| `retail_cash_mandatory_cap_currency` | string\|null | ISO 4217 currency of mandatory cap |
| `aml_cash_limit_amount` | number\|null | Statutory AML/tax cash payment ceiling |
| `aml_cash_limit_currency` | string\|null | ISO 4217 currency of AML ceiling |
| `aml_cash_limit_operator` | enum\|null | `lt` (strictly below) or `lte` (up to and including) |
| `aml_cash_limit_scope` | enum | `b2c_and_b2b`, `b2c_only`, `b2b_only`, `p2p_and_business`, `sector_specific`, or `none` |
| `effective_date` | date\|null | Policy commencement date (`YYYY-MM-DD`) |
| `legal_basis` | string | Official statute, circular, or parliamentary reply |
| `source_url` | uri | Deep official government/central-bank URL (`100.0%` deep URLs) |
| `last_verified` | date | Latest verification date (`YYYY-MM-DD`) |
| `notes` | string\|null | Policy nuances and exemptions |
| `archive_url` | uri\|null | Confirmed HTTP 200 permanent snapshot URL |
| `reviewed_by` | string\|null | Optional external peer reviewer attribution |
| `review_date` | date\|null | External peer review date |

---

## 7. SQLite Views (`dist/legal_tender.sqlite`)

1. `v_legal_tender_full` — Joined direct rules (`1,961` rows) with jurisdiction & currency metadata.
2. `v_legal_tender_effective` — Direct + inherited effective rules (`3,435` rows across `257` jurisdictions).
3. `v_cash_policies_full` — Joined retail cash acceptance & AML cash-ceiling policies (`46` rows, 100% G20).
4. `v_jurisdiction_coverage` — Coverage and highest effective `verification_tier` rollup across all `259` jurisdictions.
