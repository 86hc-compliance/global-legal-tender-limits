# Global Legal Tender Limits

[English](README.md) · [繁體中文（香港）](README.zh-HK.md) · [简体中文](README.zh-CN.md) · [Methodology & COI](METHODOLOGY.md)

[![Version](https://img.shields.io/badge/version-1.0.0-1d6ff2.svg)](CHANGELOG.md)
[![Coverage](https://img.shields.io/badge/coverage-259%20jurisdictions%20%C2%B7%20155%20currencies-059669.svg)](dist/coverage_matrix.json)
[![Primary Sources](https://img.shields.io/badge/primary%20statutes-156%2F158%20files-1d6ff2.svg)](dist/coverage_matrix.json)
[![CI](https://img.shields.io/badge/validation-passing-059669.svg)](.github/workflows/ci.yml)
[![License: CC-BY-4.0 / MIT](https://img.shields.io/badge/license-CC--BY--4.0%20%7C%20MIT-334155.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25626666.svg)](https://doi.org/10.5281/zenodo.25626666)

An open, relationally normalized reference dataset of **statutory legal tender acceptance limits**, **monetary union rule inheritance**, and **retail cash-acceptance & AML cash ceilings** covering **all 249 ISO 3166-1 countries/territories** (+10 subdivisions & monetary unions = **259 jurisdictions**) and **all 155 active circulating ISO 4217 fiat currencies** — including **100% of G20 economies** for retail cash and AML policy limits.

![Global Legal Tender Limits v1.0.0 Coverage and Provenance Overview](assets/global-overview.svg)

---

## Start in 10 Seconds (Choose Your Workflow)

| Audience | Fastest Path | Key Artifact / Tool |
| :--- | :--- | :--- |
| **Payment & POS Engineers** | Validate a cash payment with exact `Decimal` arithmetic (optionally surfacing AML/retail policy caps) | `python examples/check_payment.py --jurisdiction FR --currency EUR --banknote 500:10 --include-policy` · [dist/legal_tender.sqlite](dist/legal_tender.sqlite) |
| **Compliance & AML Teams** | Query consumer cash-acceptance rights, `in_force` vs. `enacted_pending` status, and strict `<` / `≤` AML thresholds across **46 economies (100% G20)** | [dist/cash_acceptance_policies.csv](dist/cash_acceptance_policies.csv) · [dist/legal_tender_effective.csv](dist/legal_tender_effective.csv) |
| **Researchers, Journalists & AI Agents** | Browse & run SQL directly in your browser (zero install), cite via concept DOI / BibTeX, or audit statutory sources | [Open in Datasette Lite](https://lite.datasette.io/?url=https://raw.githubusercontent.com/86hc-compliance/global-legal-tender-limits/main/dist/legal_tender.sqlite) · [CITATION.cff](CITATION.cff) · [METHODOLOGY.md](METHODOLOGY.md) |

### Zero-Clone Remote Queries (DuckDB & pandas)

```sql
-- DuckDB: inspect effective legal tender caps without cloning the repo
SELECT jurisdiction_code, currency_code, denomination_label, limit_type, limit_value, limit_unit, legal_basis
FROM read_csv_auto('https://raw.githubusercontent.com/86hc-compliance/global-legal-tender-limits/main/dist/legal_tender_effective.csv')
WHERE jurisdiction_code IN ('DE', 'GB-SCT', 'IN', 'JP', 'AU')
ORDER BY jurisdiction_code, instrument_type, denomination;
```

```python
import pandas as pd
url = "https://raw.githubusercontent.com/86hc-compliance/global-legal-tender-limits/main/dist/cash_acceptance_policies.csv"
policies = pd.read_csv(url)
print(policies[policies["retail_cash_mandatory_cap_amount"].notna()][
    ["jurisdiction_code", "retail_cash_mandatory_cap_amount", "retail_cash_mandatory_cap_currency", "effective_date"]
])
```

---

## Six Real-World Edge Cases That Break Payment Systems

1. **The 2026 Mandatory Cash-Acceptance Wave (`AU`, `SE`, `NO`)**: Australia (`F2025L01580`, eff. `2026-01-01`) mandates cash acceptance up to **`AUD 500`** at major supermarkets & fuel stations (7 am–9 pm); Sweden (`Lag 2026:769`, eff. `2026-07-01`) mandates cash up to **`SEK 5,920`** (`0.1 prisbasbelopp`) and **25 coins** at staffed grocery stores & pharmacies — echoing Norway's **`NOK 20,000`** consumer cash right.
2. **Bulgaria's 2026 Euro Accession (`BG`)**: Effective `2026-01-01`, Bulgaria switched from `BGN` to `EUR`, inherits the Eurozone 50-coin statutory cap, and converted its national cash-payment ceiling to **`< €5,112.92`** (equivalent to `BGN 10,000`).
3. **UK Four-Nation Banknote Divergence (`GB-ENG` vs. `GB-SCT` / `GB-NIR`)**: Bank of England notes are unlimited legal tender in England & Wales only; **Scottish and Northern Ireland banknotes** carry statutory backing but are **not legal tender** anywhere in the UK, even within Scotland and Northern Ireland.
4. **India's `₹1` Banknote Trap (`IN`)**: Under Section 2(a) of the *Coinage Act, 2011*, the Government of India `₹1` note is legally classified as a **coin** and shares the **`₹1,000`** combined cap with `₹1+` coins under Section 6(1)(a).
5. **Per-Denomination vs. Combined Coin Caps (`JP` vs. `EU`)**: Japan caps coins at **20 pieces of each denomination** (`¥1`–`¥500`), whereas the Eurozone caps a single payment at **50 coins combined** across all euro coin denominations.
6. **EU AMLR `€10,000` Countdown (`2027-07-10`)**: EU Regulation `(EU) 2024/1624` Art. 80 is **enacted but pending** (`policy_status = "enacted_pending"`), distinct from active lower national caps such as France (`≤ €1,000`), Greece (`< €500`), Spain (`< €1,000`), and the Netherlands (`< €3,000`, eff. `2026-01-01`).

---

## Major Economies Quick Reference (G20 & Financial Hubs)

| Jurisdiction | Currency | Banknotes | Circulating Coins | Retail Cash Rule & AML Cash Ceiling |
| :--- | :--- | :--- | :--- | :--- |
| **`US`** United States | `USD` | Unlimited *(incl. withdrawn high-denom)* | Unlimited | Opt-out allowed · No federal retail cash ban |
| **`DE`** Germany (`EU`) | `EUR` | Unlimited | **50 coins total** *(EU Reg.)* | Mandatory w/ exemptions · AML **`≤ €10,000`** *(pending `2027-07-10`)* |
| **`FR`** France (`EU`) | `EUR` | Unlimited | **50 coins total** *(EU Reg.)* | Mandatory w/ exemptions · AML **`≤ €1,000`** *(in force)* |
| **`GB-ENG`** England & Wales | `GBP` | Unlimited *(BoE notes)* | `1p/2p`: `20p` · `5p/10p`: `£5` · `20p/50p`: `£10` · `£1/£2`: unlimited | See UK guidance *(subdivision rules diverge)* |
| **`GB-SCT`** Scotland | `GBP` | **Not legal tender** | Same UK coin tiers | Scottish notes accepted by custom, not statutory tender |
| **`CN`** China | `CNY` | Unlimited | Unlimited | Mandatory · No retail cash cap |
| **`HK`** Hong Kong SAR | `HKD` | Unlimited | `< HK$1`: **`HK$2`** · `≥ HK$1`: **`HK$100`** | Opt-out allowed · No retail cash ban |
| **`JP`** Japan | `JPY` | Unlimited | **20 coins per denom** | Opt-out allowed · No retail cash ban |
| **`IN`** India | `INR` | Unlimited *(`₹1` note capped w/ coins)* | `50p`: **`₹10`** · `₹1+` & `₹1` note: **`₹1,000`** | Mandatory w/ exemptions · Tax **`< ₹200,000`** |
| **`AU`** Australia | `AUD` | Unlimited | `5¢–50¢`: **`$5`** · `$1`: **`$10`** · `$2`: **`$20`** | **Mandatory `≤ AUD 500`** *(supermarkets/fuel, `2026-01-01`)* |
| **`CA`** Canada | `CAD` | Unlimited *(5 retired notes NLT)* | `5¢`: `$5` · `10¢–50¢`: `$10` · `$1`: `$25` · `$2`: `$40` | Opt-out allowed · No federal retail cash ban |
| **`CH`** Switzerland | `CHF` | Unlimited | **100 coins total** | Opt-out allowed · No retail cash ban *(CDD threshold only)* |
| **`SG`** Singapore | `SGD` | Unlimited | **20 coins per denom** | Opt-out allowed · No retail cash ban |
| **`SE`** Sweden | `SEK` | Unlimited | Unlimited *(Riksbank Act)* | **Mandatory `≤ SEK 5,920` / 25 coins** *(groceries/pharmacies, `2026-07-01`)* |
| **`NO`** Norway | `NOK` | Unlimited | **25 coins per denom** | **Mandatory `≤ NOK 20,000`** · AML **`< NOK 40,000`** |
| **`BR`** Brazil | `BRL` | Unlimited | Unlimited | Mandatory w/ exemptions · No retail cash ban |
| **`ZA`** South Africa | `ZAR` | Unlimited | `10¢–50¢`: **`R5`** · `R1+`: **`R50`** | Opt-out allowed · CTR reporting `≥ R50,000` *(no cash ban)* |

> Query all **259 jurisdictions** and **46 cash/AML policies** (including `AR`, `MX`, `RU`, `TR`, `BG`, `NL`, `DK`, `PL`, `RO`, `QA`, `SA`, `AE`, `IL`, `KR`, `ID`) in [dist/legal_tender_effective.csv](dist/legal_tender_effective.csv) and [dist/cash_acceptance_policies.csv](dist/cash_acceptance_policies.csv).

---

## Global Coverage & Data Architecture

| Metric | Count | Details |
| :--- | ---: | :--- |
| **Jurisdictions** (`data/countries.json`) | **259** | 249 ISO 3166-1 + 10 subdivisions/monetary unions (`161` direct, `96` inherited, `GB` split, `AQ` no currency) |
| **Active Fiat Currencies** (`data/currencies.json`) | **155 / 155** | Synced to SIX Group List One (`2026-09-17`, incl. `BG→EUR`, `XCG`, `ZWG`, `SLE`) |
| **Jurisdiction–Currency Mappings** | **270** | `267 legal_tender` + `2 customary_tender` (`BN`/`SGD`, `SG`/`BND`) + `1 subdivision_divergent` (`GB`/`GBP`) |
| **Direct Statutory Rules** (`data/rules/*.json`) | **1,961** | `158` files · `105` inheritance links → **`3,435` effective rows** |
| **Cash Acceptance & AML Policies** | **46** | **100% G20** coverage · **100.0%** deep official URLs · `in_force` vs. `enacted_pending` · `<` / `≤` operators |

```mermaid
erDiagram
    countries ||--o{ countries : "parent_code -> code"
    countries ||--o{ country_currencies : "jurisdiction_code -> code"
    currencies ||--o{ country_currencies : "currency_code -> code"
    country_currencies ||--o{ legal_tender_rules : "(jurisdiction_code, currency_code)"
    country_currencies ||--o{ rule_inheritance : "(jurisdiction_code, currency_code)"
    country_currencies ||--o{ cash_acceptance_policies : "(jurisdiction_code, currency_code)"
```

### Key Compiled Artifacts (`dist/`)

| File | Description |
| :--- | :--- |
| [dist/legal_tender.sqlite](dist/legal_tender.sqlite) | 6 normalized tables (FKs + CHECKs + indexes) + 4 views (`v_legal_tender_full`, `v_legal_tender_effective`, `v_cash_policies_full`, `v_jurisdiction_coverage`) |
| [dist/legal_tender_full.csv](dist/legal_tender_full.csv) | Direct statutory rules (`1,961` rows, UTF-8 without BOM, LF) |
| [dist/legal_tender_effective.csv](dist/legal_tender_effective.csv) | Direct + union-inherited effective rules (`3,435` rows across `257` jurisdictions, aligned column order) |
| [dist/cash_acceptance_policies.csv](dist/cash_acceptance_policies.csv) | Retail cash acceptance rights, mandatory consumer caps, and AML cash ceilings (`46` rows, **100% G20**) |
| [dist/coverage_matrix.json](dist/coverage_matrix.json) | Coverage and provenance metrics across all `259` jurisdictions |
| [dist/legal_tender_full.json](dist/legal_tender_full.json) | Complete merged JSON bundle including `v_legal_tender_effective` |
| [dist/SHA256SUMS.txt](dist/SHA256SUMS.txt) | SHA-256 checksums for all 6 compiled artifacts |
| [datapackage.json](datapackage.json) | Frictionless Data Package (`profile: "data-package"`, CSV Table Schemas, `jsonSchema` pointers, `sha256:` hashes across `170` resources) |

---

## Provenance Transparency & Open Peer Review

Every rule carries an explicit `verification_tier`, `circulation_status` (`circulating`: `1,909`, `withdrawn_still_legal_tender`: `28`, `commemorative_legal_tender`: `7`, `demonetized`: `17`), and automated validation enforcing **zero unverified numeric caps or demonetizations**.

| Evidence Tier (`verification_tier`) | Rules | Share | Jurisdictions (Highest Tier) | Verification Requirement |
| :--- | ---: | ---: | ---: | :--- |
| **`primary_statute_verbatim`** | **1,856** | **94.65%** | **190** | Official domestic statute/PDF deep link + `effective_date` + verbatim quote (`≥ 30` chars / `≥ 12` CJK) |
| **`monetary_treaty`** | **79** | **4.03%** | **66** | Official EU/union/treaty deep link + `effective_date` + verbatim quote *(incl. `EU`, `XOF`, `XAF`, `XCD`, `XCG`)* |
| **`central_bank_official`** | **0** | **0.00%** | **0** | Official central bank circular, guidance, or legislation portal deep link *(none remaining)* |
| **`secondary_compilation`** | **26** | **1.33%** | **2** | Unlimited rules only (`ER`, `KP`) — **0 numeric caps or demonetizations** |

- **Primary-source rule files**: **`156 / 158`** (`98.7%`) · **Unverified numeric caps**: **`0`**
- **Deep official URLs**: **`1,961 / 1,961` (`100.0%`)** rules · **`46 / 46` (`100.0%`)** cash policies
- **Verified `effective_date`**: **`1,961 / 1,961` (`100.0%`)**
- **Archived Wayback Machine HTTP 200 snapshots**: **`1,399 / 1,961` (`71.34%`)** rules (`115` files) · **`35 / 46` (`76.09%`)** cash policies
- **External legal peer reviews**: **`0 / 1,961`** — **Call for Reviewers**: Practitioners, academics, and central bank specialists are warmly invited to verify any priority jurisdiction (`US`, `EU`, `GB`, `CN`, `JP`, `IN`, `AU`, `CA`, `CH`, `SG`, `HK`, `BR`, `MX`, `ZA`) via the [Peer Review Issue Template](.github/ISSUE_TEMPLATE/peer-review.yml). Confirmed reviewers receive permanent attribution via `reviewed_by` and Zenodo release contributor metadata.

### Local Verification & CLI Usage

```bash
pip install -r requirements.txt
python scripts/validate.py
python scripts/build.py
python -m unittest discover -s tests -v
python scripts/package_release.py

# Validate legal tender + separate AML policy advisory (--include-policy)
python examples/check_payment.py --jurisdiction FR --currency EUR --banknote 500:10 --include-policy
python examples/check_payment.py --jurisdiction IN --currency INR --banknote 1:100 --coin 10:91
python examples/check_payment.py --jurisdiction GB-ENG --currency GBP --coin 5:1 --circulating-only
```

---

### Install as Agent Skills (ClawHub & skills.sh · EN / SC / TC)

Use the 100% offline statutory legal tender & cash/AML limit checker (`scripts/check_legal_tender.py`, pure Python 3 stdlib, zero network calls) directly inside compatible agent runtimes — available in **English**, **Simplified Chinese**, and **Hong Kong Traditional Chinese**:

```bash
# Install all 3 trilingual skills via skills.sh (GitHub source)
npx skills add 86hc-compliance/global-legal-tender-limits

# Install via ClawHub by language
clawhub install global-legal-tender-limits     # English
clawhub install global-legal-tender-limits-zh  # 简体中文
clawhub install global-legal-tender-limits-tc  # 繁體中文（香港）
```

- **ClawHub Listings**: [`global-legal-tender-limits`](https://clawhub.ai/86hc/skills/global-legal-tender-limits) · [`global-legal-tender-limits-zh`](https://clawhub.ai/86hc/skills/global-legal-tender-limits-zh) · [`global-legal-tender-limits-tc`](https://clawhub.ai/86hc/skills/global-legal-tender-limits-tc)

---

## Citation, Independence & Licensing

Published independently by **86HC Research** (**HC BUSINESS LIMITED**, Hong Kong SAR, China · Wikidata: [`Q141959265`](https://www.wikidata.org/wiki/Q141959265)) with **zero** card-network, mint-lobby, or central-bank sponsorship and zero advertising or commercial calls-to-action in this repository. Legal entity disclosures and conflict-of-interest statement appear in [METHODOLOGY.md](METHODOLOGY.md).

> **ISO 3166 Nomenclature Notice**: `data/countries.json` follows ISO 3166-1 statistical monetary jurisdiction codes (sovereign states, special administrative regions, and separate currency territories). In accordance with ISO 3166-1 and UN statistical practice, `HK` (`Hong Kong SAR, China`), `MO` (`Macao SAR, China`), and `TW` (`Taiwan, Province of China`) carry `parent_code: "CN"`; disputed territories (`FK`, `GS`, `IO`, `EH`, `PS`) carry `parent_code: null` strictly for neutral monetary-law reference.

```bibtex
@dataset{86hc_research_global_legal_tender_limits_2026,
  author       = {{HC BUSINESS LIMITED (86HC Research)}},
  title        = {Global Legal Tender Limits},
  year         = {2026},
  version      = {1.0.0},
  publisher    = {GitHub / Zenodo},
  doi          = {10.5281/zenodo.25626666},
  url          = {https://github.com/86hc-compliance/global-legal-tender-limits},
  license      = {CC-BY-4.0}
}
```

- Citation metadata: [CITATION.cff](CITATION.cff) · Zenodo metadata: [.zenodo.json](.zenodo.json) · Data dictionary: [DATA_DICTIONARY.en.md](platforms/data-gov-hk/DATA_DICTIONARY.en.md)
- Governance: [METHODOLOGY.md](METHODOLOGY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)
- **Dual Licence**: Data, schemas, compiled artifacts & docs under **[CC-BY-4.0 (`LICENSE-DATA`)](LICENSE-DATA)**; scripts, examples, tests & CI under **[MIT (`LICENSE-CODE`)](LICENSE-CODE)** ([LICENSE](LICENSE)).

Official non-commercial Open Data Portal & trilingual documentation: [86HC Open Data](https://www.86hc.com/en/open-data#global-legal-tender-limits) (published independently by [HC BUSINESS LIMITED / 86HC](https://www.86hc.com/en/)).
