# Global Legal Tender Limits（全球法定償付上限數據集）

[English](README.md) · [繁體中文（香港）](README.zh-HK.md) · [简体中文](README.zh-CN.md) · [方法論與獨立性聲明](METHODOLOGY.md)

[![Version](https://img.shields.io/badge/version-1.0.0-1d6ff2.svg)](CHANGELOG.md)
[![Coverage](https://img.shields.io/badge/coverage-259%20%E6%B3%95%E5%9F%9F%20%C2%B7%20155%20%E6%B3%95%E5%B9%A3-059669.svg)](dist/coverage_matrix.json)
[![Primary Sources](https://img.shields.io/badge/%E4%B8%80%E6%89%8B%E6%88%90%E6%96%87%E6%B3%95-156%2F158%20%E6%AA%94%E6%A1%88-1d6ff2.svg)](dist/coverage_matrix.json)
[![CI](https://img.shields.io/badge/%E8%87%AA%E5%8B%95%E6%A0%A1%E9%A9%97-%E9%80%9A%E9%81%8E-059669.svg)](.github/workflows/ci.yml)
[![License: CC-BY-4.0 / MIT](https://img.shields.io/badge/license-CC--BY--4.0%20%7C%20MIT-334155.svg)](LICENSE)

面向全球支付工程、合規風險管理、學術研究及 AI Agent 的**開源關係型貨幣法基礎數據集**：完整涵蓋 **249/249 個 ISO 3166-1 國家／地區**（含子法域及貨幣聯盟共 **259** 個法域）與 **155/155 種現行流通 ISO 4217 法定貨幣**，並將**面額級法定償付上限**、**貨幣聯盟規則繼承**與**零售強制收現／打擊洗錢大額現金上限（涵蓋 100% G20 經濟體）**物理分層。

![Global Legal Tender Limits v1.0.0 全球覆蓋與證據分佈概覽](assets/global-overview.svg)

---

## 10 秒上手（按角色直達）

| 目標讀者 | 最快接入方式 | 核心入口 |
| :--- | :--- | :--- |
| **支付與 POS 工程師** | 使用精確 `Decimal` 引擎校驗混合面額支付（支援 `--include-policy` 聯動提示打擊洗錢／零售限額） | `python examples/check_payment.py --jurisdiction FR --currency EUR --banknote 500:10 --include-policy` · [dist/legal_tender.sqlite](dist/legal_tender.sqlite) |
| **合規與打擊洗錢團隊** | 檢索 **46 個經濟體（100% G20）** 的強制收現義務、生效狀態（`in_force` / `enacted_pending`）與嚴格 `<` / `≤` 現金限額邊界 | [dist/cash_acceptance_policies.csv](dist/cash_acceptance_policies.csv) · [dist/legal_tender_effective.csv](dist/legal_tender_effective.csv) |
| **研究者、傳媒與 AI Agent** | 瀏覽器免安裝直接執行 SQL 查表，或引用規範 BibTeX / `CITATION.cff` / 三語數據字典 | [Datasette Lite 網上查詢](https://lite.datasette.io/?url=https://raw.githubusercontent.com/86hc-compliance/global-legal-tender-limits/main/dist/legal_tender.sqlite) · [三語數據字典與 DATA.GOV.HK 合規套件](platforms/data-gov-hk/DATA_DICTIONARY_TRILINGUAL.md) · [METHODOLOGY.md](METHODOLOGY.md) |

### 無須複製儲存庫：一行 DuckDB / pandas 遠程直查

```sql
SELECT jurisdiction_code, currency_code, denomination_label, limit_type, limit_value, limit_unit, legal_basis
FROM read_csv_auto('https://raw.githubusercontent.com/86hc-compliance/global-legal-tender-limits/main/dist/legal_tender_effective.csv')
WHERE jurisdiction_code IN ('DE', 'GB-SCT', 'IN', 'JP', 'AU', 'HK')
ORDER BY jurisdiction_code, instrument_type, denomination;
```

---

## 香港本埠法例核驗摘要（`HK` / `HKD`）

本數據集所有香港條目均直接核對電子版香港法例（`elegislation.gov.hk`）及香港特別行政區政府新聞公報原文：

| 法例／官方依據 | 生效日期 | 核心規定 |
| :--- | :--- | :--- |
| **《法定貨幣紙幣發行條例》（第65章）** 第 2、3(1) 及 4 條 | `1996-06-03` | 財政司司長經行政長官會同行政會議批准發行的 **HK$10 政府紙幣**屬無限法定貨幣（舊有銀行發行 10 元紙幣按第 2(b) 條仍具法定貨幣地位）。 |
| **《法定貨幣紙幣發行條例》（第65章）** 第 2、3(2)、4 條及附表 | `1996-06-03` | 由附表所列三家發鈔銀行（中國銀行（香港）有限公司、渣打銀行（香港）有限公司、香港上海滙豐銀行有限公司）發行的 **HK$20、$50、$100、$500、$1,000** 銀行紙幣，均為無限法定貨幣。 |
| **《硬幣條例》（第454章）** 第 2(1)(b) 及 2(1)(a) 條 | `1994-12-30` | 面額 **少於 HK$1 的硬幣（10¢、20¢、50¢）** 每次交易合計法定償付上限為 **HK$2**；面額 **HK$1 或以上的硬幣（$1、$2、$5、$10）** 每次交易合計上限為 **HK$100**。 |
| **立法會質詢 `LCQ20` 政府回覆**（`2023-12-13`） | 現正生效 | 第 65 章及第 454 章並無賦權政府強制商戶接受法定貨幣；是否接受現金或特定面額屬買賣雙方商業協議（`contractual_opt_out_allowed`），香港並無零售現金禁令。 |

- **三語數據字典與 `DATA.GOV.HK` 合規套件**：[DATA_DICTIONARY_TRILINGUAL.md](platforms/data-gov-hk/DATA_DICTIONARY_TRILINGUAL.md) · [ckan-metadata.json](platforms/data-gov-hk/ckan-metadata.json) · [致數字政策辦公室雙語函件草稿](platforms/data-gov-hk/SUBMISSION_LETTER_DPO_BILINGUAL.md)
- **《個人資料（私隱）條例》（第486章）零個人資料聲明**：本數據集 **100% 源自公開成文法例及官方公報，不含任何個人資料（Zero PII）**，符合香港第 486 章要求。

---

## 最易導致跨境支付出錯的 6 條真實法定規則

1. **2026 全球「強制收現」法例潮（`AU`、`SE`、`NO`）**：澳洲（`F2025L01580`，`2026-01-01` 起）規定大型超市與加油站須於 7:00–21:00 接受 **`≤ AUD 500`** 的面對面現金支付；瑞典（`Lag 2026:769`，`2026-07-01` 起）規定設有人手收銀櫃檯的雜貨店與藥房須接受 **`≤ SEK 5,920`**（`0.1 prisbasbelopp`）及最多 **`25` 枚硬幣**的現金——與挪威 **`NOK 20,000`** 消費者現金權相呼應。
2. **保加利亞 `2026-01-01` 轉用歐元（`BG`）**：由 `BGN` 轉為 `EUR`，繼承歐元區 50 枚硬幣上限，本國大額現金限額法定折算為 **`< €5,112.92`**（相當於原 `BGN 10,000`）。
3. **英國四地區紙幣法定差異（`GB-ENG` vs `GB-SCT` / `GB-NIR`）**：英倫銀行紙幣僅在英格蘭及威爾斯屬無限法定貨幣；**蘇格蘭與北愛爾蘭發行紙幣**雖有法定準備金支持，但在英國全境（包括當地）均**不具法定貨幣地位（not legal tender）**。
4. **印度 `₹1` 紙幣的法律歸類（`IN`）**：依《2011 年鑄幣法》第 2(a) 條，印度政府發行的 `₹1` 紙幣在法律上歸類為**「硬幣」**，與 `₹1+` 硬幣共用 **`₹1,000`** 合併上限。
5. **「按每種面額」與「按總枚數」（`JP` vs `EU`）**：日本硬幣上限為**每種面額各 20 枚**；歐元區則為單筆交易**所有面額硬幣合計 50 枚**。
6. **歐盟 AMLR `€10,000` 倒數（`2027-07-10`）**：歐盟規例 `(EU) 2024/1624` 第 80 條屬「已頒布待生效」（`enacted_pending`），須與已生效的較嚴成員國上限區分（如法國 `≤ €1,000`、希臘 `≤ €500`、西班牙 `≤ €1,000`、荷蘭 `< €3,000`）。

---

## 主要經濟體速查表（G20 及國際金融中心）

| 法域 | 幣種 | 紙幣 | 流通硬幣上限 | 零售收現義務及打擊洗錢／稅務現金限額 |
| :--- | :--- | :--- | :--- | :--- |
| **`HK`** 中國香港 | `HKD` | 無限法定貨幣 | `< HK$1`: **`HK$2`** · `≥ HK$1`: **`HK$100`** | 允許事前約定拒收 · 無零售現金禁令 |
| **`US`** 美國 | `USD` | 無限 *(含已停發大額鈔)* | 無限法定貨幣 | 允許事前約定拒收 · 無聯邦零售現金禁令 |
| **`DE`** 德國 (`EU`) | `EUR` | 無限法定貨幣 | **合計 50 枚** *(歐盟規例)* | 原則必收（設豁免）· **`≤ €10,000`** *(`2027-07-10` 生效)* |
| **`FR`** 法國 (`EU`) | `EUR` | 無限法定貨幣 | **合計 50 枚** *(歐盟規例)* | 原則必收（設豁免）· **`≤ €1,000`** *(現正生效)* |
| **`GB-ENG`** 英格蘭及威爾斯 | `GBP` | 無限 *(BoE 紙幣)* | `1p/2p`: `20p` · `5p/10p`: `£5` · `20p/50p`: `£10` · `£1/£2`: 無限 | 分區規則存在差異 |
| **`GB-SCT`** 蘇格蘭 | `GBP` | **非法定貨幣** | 同英國硬幣分檔 | 當地銀行券屬習慣流通而非法定貨幣 |
| **`CN`** 中國內地 | `CNY` | 無限法定貨幣 | 無限法定貨幣 | 法定必收 · 無零售現金支付禁令 |
| **`JP`** 日本 | `JPY` | 無限法定貨幣 | **每種面額各 20 枚** | 允許事前約定拒收 · 無零售現金禁令 |
| **`IN`** 印度 | `INR` | 無限 *(`₹1` 鈔計入硬幣)* | `50p`: **`₹10`** · `₹1+` 及 `₹1` 鈔: **`₹1,000`** | 原則必收（設豁免）· 稅務 **`< ₹200,000`** |
| **`AU`** 澳洲 | `AUD` | 無限法定貨幣 | `5¢–50¢`: **`$5`** · `$1`: **`$10`** · `$2`: **`$20`** | **強制 `≤ AUD 500`** *(超市／油站，`2026-01-01`)* |
| **`CA`** 加拿大 | `CAD` | 無限 *(5 種舊鈔已廢止)* | `5¢`: `$5` · `10¢–50¢`: `$10` · `$1`: `$25` · `$2`: `$40` | 允許事前約定拒收 · 無聯邦零售現金禁令 |
| **`CH`** 瑞士 | `CHF` | 無限法定貨幣 | **合計 100 枚** | 允許事前約定拒收 · 無現金禁令 *(僅 CDD 門檻)* |
| **`SG`** 新加坡 | `SGD` | 無限法定貨幣 | **每種面額各 20 枚** | 允許事前約定拒收 · 無零售現金禁令 |
| **`SE`** 瑞典 | `SEK` | 無限法定貨幣 | 無限 *(央行法)* | **強制 `≤ SEK 5,920` / 25 枚硬幣** *(雜貨／藥房，`2026-07-01`)* |
| **`NO`** 挪威 | `NOK` | 無限法定貨幣 | **每種面額各 25 枚** | **強制 `≤ NOK 20,000`** · 打擊洗錢 **`< NOK 40,000`** |
| **`BR`** 巴西 | `BRL` | 無限法定貨幣 | 無限法定貨幣 | 原則必收（設豁免）· 無零售現金禁令 |
| **`ZA`** 南非 | `ZAR` | 無限法定貨幣 | `10¢–50¢`: **`R5`** · `R1+`: **`R50`** | 允許事前約定拒收 · `≥ R50,000` 須作現金交易報告（CTR） |

> 完整 **259 個法域** 與 **46 項現金／打擊洗錢政策** 詳見 [dist/legal_tender_effective.csv](dist/legal_tender_effective.csv) 及 [dist/cash_acceptance_policies.csv](dist/cash_acceptance_policies.csv)。

---

## 證據透明分層與開放同行覆核

每條規則均明確標註 `verification_tier`、`circulation_status`（`circulating`: `1,909`、`withdrawn_still_legal_tender`: `28`、`commemorative_legal_tender`: `7`、`demonetized`: `17`），並由自動化 CI 門禁確保**零未核驗數值上限或廢止宣告**。

| 證據等級 (`verification_tier`) | 規則條數 | 佔比 | 最高有效等級法域 | 核驗門檻 |
| :--- | ---: | ---: | ---: | :--- |
| **`primary_statute_verbatim`** | **1,856** | **94.65%** | **190** | 國內官方成文法／PDF 深鏈 + `effective_date` + 逐字內層引文（`≥ 30` / CJK `≥ 12` 字符） |
| **`monetary_treaty`** | **79** | **4.03%** | **66** | 歐盟／區域貨幣聯盟條約深鏈 + `effective_date` + 逐字內層引文 *(含 `EU`、`XOF`、`XAF`、`XCD`、`XCG`)* |
| **`central_bank_official`** | **0** | **0.00%** | **0** | 央行通告、指引或官方立法入口深鏈 *(已清零)* |
| **`secondary_compilation`** | **26** | **1.33%** | **2** | 僅限無限償付規則（`ER`、`KP`）— **零數值上限或廢止宣告** |

- **一手成文法／條約檔案佔比**：**`156 / 158`（`98.7%`）** · **未核驗數值上限**：**`0`**
- **深鏈覆蓋率**：規則 **`1,961 / 1,961`（`100.0%`）** · 現金政策 **`46 / 46`（`100.0%`）**
- **生效日期覆蓋率**：**`1,961 / 1,961`（`100.0%`）**
- **Wayback Machine HTTP 200 永久存檔**：規則 **`1,399 / 1,961`（`71.34%`，`115` 檔案）** · 現金政策 **`35 / 46`（`76.09%`）**
- **外部同行覆核（`reviewed_by`）**：**`0 / 1,961`** — **歡迎法律與央行研究者參與**：可透過 [同行覆核範本](.github/ISSUE_TEMPLATE/peer-review.yml) 核驗任意重點法域，確認後將於 `reviewed_by` 欄位及 Zenodo 發佈元數據永久署名致謝。

---

## 引用、中立性聲明與雙重授權

由 **86HC Research**（**恒誠商務有限公司 / HC BUSINESS LIMITED**，中國香港 · Wikidata: [`Q141959265`](https://www.wikidata.org/wiki/Q141959265)）獨立出資維護，未接受卡組織、鑄幣游說團體或任何單一央行資助，儲存庫內零廣告、零商業導流。法定機構披露與利益衝突聲明詳見 [METHODOLOGY.md](METHODOLOGY.md)。

> **ISO 3166 命名與中立性聲明**：`data/countries.json` 嚴格採用權威 **ISO 3166-1** 統計與貨幣法域代碼（涵蓋主權國家、特別行政區及獨立貨幣管轄區），並按 ISO／聯合國統計規範標註：**中國香港（`HK`）**、**中國澳門（`MO`）** 與 **中國台灣（`TW`，英文 `Taiwan, Province of China`）** 均設 `parent_code: "CN"`；爭議領土條目（`FK`、`GS`、`IO`、`EH`、`PS`）統一設 `parent_code: null`，僅作貨幣法域統計參考，不代表任何政治立場。

- 引用與發佈：[CITATION.cff](CITATION.cff) · [.zenodo.json](.zenodo.json) · [platforms/RELEASE_CHECKLIST.md](platforms/RELEASE_CHECKLIST.md) · [DATA.GOV.HK 套件](platforms/data-gov-hk/DATA_DICTIONARY_TRILINGUAL.md)
- 治理文件：[METHODOLOGY.md](METHODOLOGY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)
- **雙重授權**：數據集、Schema、編譯產物及文件採用 **[CC-BY-4.0 (`LICENSE-DATA`)](LICENSE-DATA)**；腳本、範例、測試及 CI 採用 **[MIT (`LICENSE-CODE`)](LICENSE-CODE)**（總覽 [LICENSE](LICENSE)）。
