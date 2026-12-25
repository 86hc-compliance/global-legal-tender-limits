# Trilingual Data Dictionary & DATA.GOV.HK Compliance Package
# 三語數據字典與 DATA.GOV.HK 合規說明 / 三语数据字典与 DATA.GOV.HK 合规说明

- **Dataset / 數據集 / 数据集**: `Global Legal Tender Limits (ISO 3166 × ISO 4217 Statutory Dataset)` (`v1.0.0`)
- **Publisher / 發佈機構 / 发布机构**: HC BUSINESS LIMITED (恒誠商務有限公司 · 86HC Research), Hong Kong SAR, China (CR No. `2442486`, BRN `66820292`, TCSP Licence No. `TC006431`, Wikidata [`Q141959265`](https://www.wikidata.org/wiki/Q141959265))
- **Licence / 授權條款 / 许可协议**: **CC-BY-4.0** (data, schemas, compiled artifacts, documentation) · **MIT** (scripts, examples, tests, CI workflows)
- **Source Repository / 源代碼庫**: https://github.com/86hc-compliance/global-legal-tender-limits

---

## 1. Zero Personal Data Compliance Declaration (PDPO, Cap. 486)
### 《個人資料（私隱）條例》（第486章）零個人資料合規聲明

- **EN**: This dataset compiles **exclusively public statutory legislation, monetary treaties, official government gazettes, and central bank publications**. It contains **no personal data (`Zero PII`)** within the meaning of the **Personal Data (Privacy) Ordinance (Cap. 486)** of the Laws of Hong Kong (no names, identity card numbers, residential addresses, bank account numbers, telephone numbers, or email addresses of private individuals). Note that `reviewed_by` is reserved strictly for voluntary, explicitly consented attribution of public peer reviewers and is currently `null` across all rows (`0 / 1,961`).
- **繁體中文（香港）**：本數據集 **100% 輯錄自公開成文法例、貨幣聯盟條約、官方憲報／公報及央行公開文件**，**絕不含任何《個人資料（私隱）條例》（第486章）所指的個人資料（Zero PII）**（不含任何自然人姓名、身份證號碼、住址、銀行戶口號碼、電話號碼或電郵地址）。`reviewed_by` 欄位僅預留予自願並明確同意署名的公開同行覆核者，目前所有紀錄均為空值（`0 / 1,961`）。
- **简体中文**：本数据集 **100% 辑录自公开成文法例、货币联盟条约、官方宪报/公报及央行公开文件**，**不含任何香港《个人资料（私隐）条例》（第486章）所指的个人资料（Zero PII）**；`reviewed_by` 字段仅预留给自愿且明确同意署名的公开同行复核者，当前所有记录均为空值（`0 / 1,961`）。

---

## 2. DATA.GOV.HK Terms of Use Compatibility Statement
### 與 `DATA.GOV.HK` 使用條款兼容性聲明

- **EN**: Licensed under **Creative Commons Attribution 4.0 International (CC-BY-4.0)** (`LICENSE-DATA`), which permits free-of-charge downloading, reproduction, distribution, adaptation, and **both commercial and non-commercial re-use** subject to source attribution—fully compatible with the **DATA.GOV.HK Terms and Conditions of Use** (free re-use for commercial and non-commercial purposes with proper attribution to the data provider).
- **繁體中文（香港）**：數據部分採用 **CC-BY-4.0** 開放授權，允許免費下載、複製、分發、改編，並准許**商業及非商業用途免費重複使用**（須註明數據來源），完全兼容 **`DATA.GOV.HK` 資料一線通使用條款**。
- **简体中文**：数据部分采用 **CC-BY-4.0** 开放许可，允许免费下载、复制、分发、改编及**商业与非商业用途免费再利用**（须注明出处），完全兼容 **`DATA.GOV.HK` 使用条款**。

---

## 3. Technical & Encoding Conformance (DPO Best Practices)
### 技術及字符編碼規範

- **CSV Format**: RFC 4180 compliant, **single header row** (no decorative title/footer rows), LF line endings, comma-delimited, UTF-8 **without BOM**.
- **Character Set**: Full **ISO/IEC 10646 / Unicode UTF-8** (compatible with Hong Kong Supplementary Character Set **HKSCS** for Traditional Chinese documentation).
- **Numeric Precision**: Monetary amounts and thresholds are evaluated with exact Python `decimal.Decimal` arithmetic (zero binary floating-point rounding in `examples/check_payment.py`).
- **Integrity & Validation**: Draft 2020-12 JSON Schemas (`schema/*.schema.json`), Frictionless Data Package manifest (`datapackage.json`), and SHA-256 checksums (`dist/SHA256SUMS.txt`).
- **Note on `jurisdiction_name_zh` / `currency_name_zh`**: Values stored in the core compiled CSV tables (`dist/*.csv`) use ISO/UN-aligned Simplified Chinese for compatibility with existing schema consumers; Hong Kong Traditional Chinese equivalents are provided in `README.zh-HK.md` and this compliance package.

---

## 4. Field Dictionary — `dist/legal_tender_full.csv` (`1,961` rows, 37 columns)

| Column | Type | English Description | 繁體中文（香港）說明 | 简体中文说明 |
| :--- | :--- | :--- | :--- | :--- |
| `id` | integer | Surrogate primary key | 代理主鍵編號 | 代理主键编号 |
| `jurisdiction_code` | string | ISO 3166-1/2 or union code (`HK`, `GB-ENG`, `EU`, `XU-XOF`, etc.) | ISO 3166-1/2 或貨幣聯盟代碼 | ISO 3166-1/2 或货币联盟代码 |
| `jurisdiction_name_en` | string | English statistical jurisdiction name | 法域英文統計名稱 | 法域英文统计名称 |
| `jurisdiction_name_zh` | string | Chinese statistical jurisdiction name | 法域中文統計名稱 | 法域中文统计名称 |
| `jurisdiction_alpha3` | string\|null | ISO 3166-1 alpha-3 code | ISO 3166-1 三位字母代碼 | ISO 3166-1 三位字母代码 |
| `jurisdiction_numeric_code` | string\|null | ISO 3166-1 numeric code | ISO 3166-1 數字代碼 | ISO 3166-1 数字代码 |
| `parent_country_code` | string\|null | Parent ISO 3166-1 code (`CN` for `HK`, `MO`, `TW`; `null` for sovereign/disputed) | 上級法域代碼（`HK`/`MO`/`TW` 為 `CN`） | 上级法域代码（`HK`/`MO`/`TW` 为 `CN`） |
| `parent_country_name_en` | string\|null | Parent English name | 上級法域英文名稱 | 上级法域英文名称 |
| `parent_country_name_zh` | string\|null | Parent Chinese name | 上級法域中文名稱 | 上级法域中文名称 |
| `is_subdivision` | integer (`0`/`1`) | `1` for sub-national rule units (`GB-ENG`, `GB-SCT`, etc.) | `1` 表示次國家級子法域 | `1` 表示次国家级子法域 |
| `currency_code` | string | ISO 4217 alpha-3 currency code | ISO 4217 三位字母幣種代碼 | ISO 4217 三位字母币种代码 |
| `currency_numeric_code` | string | ISO 4217 3-digit numeric code | ISO 4217 三位數字代碼 | ISO 4217 三位数字代码 |
| `currency_name_en` | string | English currency name | 貨幣英文名稱 | 货币英文名称 |
| `currency_name_zh` | string | Chinese currency name | 貨幣中文名稱 | 货币中文名称 |
| `currency_symbol` | string | Standard currency symbol | 常見貨幣符號 | 常见货币符号 |
| `currency_minor_unit` | integer (`0–4`) | Minor-unit decimal digits (ISO 4217) | 輔幣小數位數（ISO 4217） | 辅币小数位数（ISO 4217） |
| `is_primary_currency` | integer (`0`/`1`) | `1` if primary currency of jurisdiction | `1` 表示該法域主要法定貨幣 | `1` 表示该法域主要法定货币 |
| `tender_status` | enum | `legal_tender`, `customary_tender`, or `subdivision_divergent` | 法定地位分類 | 法定地位分类 |
| `instrument_type` | enum | `banknote` or `coin` | 載體類型（紙幣／硬幣） | 载体类型（纸币/硬币） |
| `denomination` | number | Numeric face value in major currency unit | 以主單位計的面額數值 | 以主单位计的面额数值 |
| `denomination_label` | string | Local display label (`HK$10`, `50¢`, etc.) | 本地化顯示面額標籤 | 本地化显示面额标签 |
| `circulation_status` | enum | `circulating`, `withdrawn_still_legal_tender`, `commemorative_legal_tender`, or `demonetized` | 流通狀態 | 流通状态 |
| `limit_type` | enum | `unlimited`, `max_amount`, `max_count`, `not_legal_tender`, or `delegated_to_authority` | 法定償付上限類型 | 法定偿付上限类型 |
| `limit_scope` | enum | `per_denomination`, `per_transaction_total`, or `none` | 上限計算口徑（單一面額／合併合計） | 上限计算口径（单一面额/合并合计） |
| `limit_group` | string\|null | Shared cap group identifier when `limit_scope = per_transaction_total` | 合併上限群組識別碼 | 合并上限组标识 |
| `limit_value` | number\|null | Numeric cap threshold | 數值上限門檻 | 数值上限门槛 |
| `limit_unit` | string\|null | ISO 4217 code (for `max_amount`) or `coins`/`banknotes` (for `max_count`) | 上限單位 | 上限单位 |
| `legal_basis` | string | Cited primary statute, regulation, or treaty | 法定條文／條約依據 | 法定条文/条约依据 |
| `verification_tier` | enum | `primary_statute_verbatim`, `monetary_treaty`, `central_bank_official`, or `secondary_compilation` | 四級證據溯源等級 | 四级证据溯源等级 |
| `effective_date` | date\|null | Statutory commencement date (`YYYY-MM-DD`) | 法例生效日期（`YYYY-MM-DD`） | 法例生效日期（`YYYY-MM-DD`） |
| `legal_excerpt` | string\|null | Verbatim statutory quotation (Gold Tier requires inner quoted span) | 法例原文摘錄 | 法例原文摘录 |
| `source_url` | uri | Deep official legislative/gazette/central-bank URL | 一手官方深層連結 | 一手官方深层链接 |
| `last_verified` | date | Latest verification date (`YYYY-MM-DD`) | 最近核驗日期 | 最近核验日期 |
| `notes` | string\|null | Statutory context and edge-case notes | 實務及條文補充備註 | 实务及条文补充备注 |
| `archive_url` | uri\|null | Confirmed HTTP 200 permanent snapshot URL (`web.archive.org`, etc.) | 已驗證之永久網頁存檔連結 | 已验证的永久网页存档链接 |
| `reviewed_by` | string\|null | Optional external peer reviewer attribution (currently `null`) | 外部同行覆核署名（目前為空） | 外部同行复核署名（当前为空） |
| `review_date` | date\|null | External peer review date (`YYYY-MM-DD`) | 外部同行覆核日期 | 外部同行复核日期 |

---

## 5. Additional Columns — `dist/legal_tender_effective.csv` (`3,435` rows, 31 columns)

Expands `legal_tender_rules` with `rule_inheritance` (`105` links across monetary unions and dollarized jurisdictions). Shares the core rule fields above plus:

| Column | Type | English Description | 繁體中文（香港）說明 | 简体中文说明 |
| :--- | :--- | :--- | :--- | :--- |
| `rule_origin` | enum | `direct` or `inherited` | 規則來源（直接／繼承） | 规则来源（直接/继承） |
| `inherited_from_code` | string\|null | Source jurisdiction/union code (`EU`, `US`, `XU-XOF`, etc.) | 被繼承法域或貨幣聯盟代碼 | 被继承法域或货币联盟代码 |
| `inheritance_basis` | string\|null | Legal basis for rule inheritance | 規則繼承法定依據 | 规则继承法定依据 |
| `inheritance_source_url` | uri\|null | Official URL verifying inheritance relationship | 繼承依據官方連結 | 继承依据官方链接 |

---

## 6. Field Dictionary — `dist/cash_acceptance_policies.csv` (`46` rows, 22 columns, 100% G20)

| Column | Type | English Description | 繁體中文（香港）說明 | 简体中文说明 |
| :--- | :--- | :--- | :--- | :--- |
| `jurisdiction_code` | string | ISO 3166-1/2 or union code | 法域代碼 | 法域代码 |
| `jurisdiction_name_en` | string | English jurisdiction name | 法域英文名稱 | 法域英文名称 |
| `jurisdiction_name_zh` | string | Chinese jurisdiction name | 法域中文名稱 | 法域中文名称 |
| `currency_code` | string | ISO 4217 currency code | ISO 4217 幣種代碼 | ISO 4217 币种代码 |
| `currency_name_en` | string | English currency name | 貨幣英文名稱 | 货币英文名称 |
| `currency_symbol` | string | Currency symbol | 貨幣符號 | 货币符号 |
| `policy_status` | enum | `in_force` or `enacted_pending` (e.g., EU AMLR `2027-07-10`) | 政策狀態（現行生效／已頒布待生效） | 政策状态（现行生效/已颁布待生效） |
| `retail_cash_mandatory` | enum | `mandatory`, `mandatory_with_exemptions`, `contractual_opt_out_allowed`, or `sector_specific` | 零售商戶強制收現規則 | 零售商户强制收现规则 |
| `retail_cash_mandatory_cap_amount` | number\|null | Consumer mandatory cash-acceptance ceiling (e.g., `AUD 500`, `SEK 5,920`, `NOK 20,000`) | 零售強制收現金額上限 | 零售强制收现金额上限 |
| `retail_cash_mandatory_cap_currency` | string\|null | ISO 4217 currency of mandatory cap | 強制收現上限幣種 | 强制收现上限币种 |
| `aml_cash_limit_amount` | number\|null | Statutory AML/tax cash payment ceiling | 打擊洗錢／稅務現金上限 | 反洗钱/税务现金上限 |
| `aml_cash_limit_currency` | string\|null | ISO 4217 currency of AML ceiling | 現金上限幣種 | 现金上限币种 |
| `aml_cash_limit_operator` | enum\|null | `lt` (strictly below) or `lte` (up to and including) | 邊界運算符（嚴格小於 `<`／小於或等於 `≤`） | 边界运算符（严格小于 `<`/小于或等于 `≤`） |
| `aml_cash_limit_scope` | enum | `b2c_and_b2b`, `b2c_only`, `b2b_only`, `p2p_and_business`, `sector_specific`, or `none` | 適用交易範圍 | 适用交易范围 |
| `effective_date` | date\|null | Policy commencement date (`YYYY-MM-DD`) | 生效日期 | 生效日期 |
| `legal_basis` | string | Official statute/circular/parliamentary reply | 法例／通告／立法會回覆依據 | 法例/通告/立法会回复依据 |
| `source_url` | uri | Deep official government/central-bank URL (`100.0%` deep URLs) | 一手官方深層連結 | 一手官方深层链接 |
| `last_verified` | date | Latest verification date (`YYYY-MM-DD`) | 最近核驗日期 | 最近核验日期 |
| `notes` | string\|null | Policy nuances and exemptions | 豁免及實務備註 | 豁免及实务备注 |
| `archive_url` | uri\|null | Confirmed HTTP 200 permanent snapshot URL | 已驗證之永久存檔連結 | 已验证的永久存档链接 |
| `reviewed_by` | string\|null | Optional external peer reviewer attribution | 外部同行覆核署名 | 外部同行复核署名 |
| `review_date` | date\|null | External peer review date | 外部同行覆核日期 | 外部同行复核日期 |

---

## 7. SQLite Views (`dist/legal_tender.sqlite`)

1. `v_legal_tender_full` — Joined direct rules (`1,961` rows) with country & currency metadata.
2. `v_legal_tender_effective` — Direct + inherited effective rules (`3,435` rows across `257` jurisdictions).
3. `v_cash_policies_full` — Joined retail cash acceptance & AML cash-ceiling policies (`46` rows, 100% G20).
4. `v_jurisdiction_coverage` — Coverage and highest effective `verification_tier` rollup across all `259` jurisdictions.
