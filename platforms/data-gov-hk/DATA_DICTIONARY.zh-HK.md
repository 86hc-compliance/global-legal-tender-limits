# 數據字典與合規聲明（全球法定償付上限數據集 `v1.0.0`）

- **數據集**：全球法定償付上限數據集（`v1.0.0`）
- **發佈機構**：恒誠商務有限公司（HC BUSINESS LIMITED · 86HC Research），中國香港（公司註冊編號：`2442486`；商業登記號碼：`66820292`；TCSP 牌照編號：`TC006431`；維基數據：[`Q141959265`](https://www.wikidata.org/wiki/Q141959265)）
- **授權條款**：**CC-BY-4.0**（數據、結構定義、編譯產物及文件）· **MIT**（腳本、範例、測試及持續整合配置）
- **源代碼庫**：https://github.com/86hc-compliance/global-legal-tender-limits

---

## 1. 《個人資料（私隱）條例》（第486章）零個人資料合規聲明

本數據集 **100% 輯錄自公開成文法例、貨幣聯盟條約、官方憲報／公報及央行公開文件**，**絕不含任何香港《個人資料（私隱）條例》（第486章）所指的個人資料**（不含任何自然人姓名、身份證號碼、住址、銀行戶口號碼、電話號碼或電郵地址）。`reviewed_by` 欄位僅預留予自願並明確同意署名的公開同行覆核者，目前所有紀錄均為空值（`0 / 1,961`）。

## 2. 與 `DATA.GOV.HK` 使用條款兼容性聲明

數據部分採用 **CC-BY-4.0** 開放授權，允許免費下載、複製、分發、改編，並准許**商業及非商業用途免費重複使用**（須註明數據來源），完全兼容 **`DATA.GOV.HK` 資料一線通使用條款**。

## 3. 技術及字符編碼規範

- **CSV 格式**：符合 RFC 4180，**單行表頭**（不含裝飾標題或頁腳），LF 換行，UTF-8 **無 BOM**。
- **字符集**：完整支援 **ISO/IEC 10646 / Unicode UTF-8**（香港繁體文件兼容香港增補字符集 HKSCS）。
- **數值精度**：`examples/check_payment.py` 全部採用精確十進制運算，避免浮點誤差。
- **校驗機制**：附 JSON Schema、數據包清單（`datapackage.json`）及 SHA-256 校驗清單（`dist/SHA256SUMS.txt`）。
- **中文字段說明**：核心 CSV 數據表內 `jurisdiction_name_zh`／`currency_name_zh` 沿用簡體統計譯名以保持跨系統兼容；香港繁體對照見 `README.zh-HK.md` 及本文件。

---

## 4. `dist/legal_tender_full.csv`（`1,961` 行，37 欄）

| 欄位名稱 | 數據類型 | 繁體中文（香港）說明 |
| :--- | :--- | :--- |
| `id` | 整數 | 代理主鍵編號 |
| `jurisdiction_code` | 字串 | ISO 3166-1/2 或貨幣聯盟代碼（如 `HK`、`GB-ENG`、`EU`、`XU-XOF`） |
| `jurisdiction_name_en` | 字串 | 法域英文統計名稱 |
| `jurisdiction_name_zh` | 字串 | 法域中文統計名稱 |
| `jurisdiction_alpha3` | 字串／空 | ISO 3166-1 三位字母代碼 |
| `jurisdiction_numeric_code` | 字串／空 | ISO 3166-1 數字代碼 |
| `parent_country_code` | 字串／空 | 上級法域代碼（`HK`／`MO`／`TW` 為 `CN`；主權國或爭議地區為空） |
| `parent_country_name_en` | 字串／空 | 上級法域英文名稱 |
| `parent_country_name_zh` | 字串／空 | 上級法域中文名稱 |
| `is_subdivision` | 整數（`0`/`1`） | `1` 表示次國家級子法域（如 `GB-ENG`、`GB-SCT`） |
| `currency_code` | 字串 | ISO 4217 三位字母幣種代碼 |
| `currency_numeric_code` | 字串 | ISO 4217 三位數字代碼 |
| `currency_name_en` | 字串 | 貨幣英文名稱 |
| `currency_name_zh` | 字串 | 貨幣中文名稱 |
| `currency_symbol` | 字串 | 常見貨幣符號 |
| `currency_minor_unit` | 整數（`0–4`） | 輔幣小數點位數（ISO 4217） |
| `is_primary_currency` | 整數（`0`/`1`） | `1` 表示該法域主要法定貨幣 |
| `tender_status` | 枚舉 | 法定地位分類（法定貨幣／習慣通用／分區差異） |
| `instrument_type` | 枚舉 | 載體類型（紙幣／硬幣） |
| `denomination` | 數值 | 以主單位計的面額數值 |
| `denomination_label` | 字串 | 標準化面額標籤（如 `HK$10`、`50¢`、`1 jiao`） |
| `circulation_status` | 枚舉 | 流通狀態（現行流通／停發仍具法定地位／紀念幣／已廢止） |
| `limit_type` | 枚舉 | 法定償付上限類型（無限／金額上限／枚數上限／非法定貨幣／授權央行） |
| `limit_scope` | 枚舉 | 上限計算口徑（單一面額／合併合計／不適用） |
| `limit_group` | 字串／空 | 合併上限群組識別碼 |
| `limit_value` | 數值／空 | 數值上限門檻 |
| `limit_unit` | 字串／空 | 上限單位（ISO 4217 幣種代碼或枚數單位） |
| `legal_basis` | 字串 | 法定條文／規例／條約依據 |
| `verification_tier` | 枚舉 | 四級證據溯源等級 |
| `effective_date` | 日期／空 | 法例生效日期（`YYYY-MM-DD`） |
| `legal_excerpt` | 字串／空 | 法例原文摘錄 |
| `source_url` | 網址 | 一手官方深層連結 |
| `last_verified` | 日期 | 最近核驗日期（`YYYY-MM-DD`） |
| `notes` | 字串／空 | 實務及條文補充備註 |
| `archive_url` | 網址／空 | 已驗證之永久網頁存檔連結 |
| `reviewed_by` | 字串／空 | 外部同行覆核署名（目前為空） |
| `review_date` | 日期／空 | 外部同行覆核日期（`YYYY-MM-DD`） |

---

## 5. `dist/legal_tender_effective.csv` 附加欄位（`3,435` 行，31 欄）

展開直接規則與 `rule_inheritance`（共 `105` 條貨幣聯盟及美元化繼承關係），附加以下 4 欄：

| 欄位名稱 | 數據類型 | 繁體中文（香港）說明 |
| :--- | :--- | :--- |
| `rule_origin` | 枚舉 | 規則來源（直接／繼承） |
| `inherited_from_code` | 字串／空 | 被繼承法域或貨幣聯盟代碼（如 `EU`、`US`、`XU-XOF`） |
| `inheritance_basis` | 字串／空 | 規則繼承法定依據 |
| `inheritance_source_url` | 網址／空 | 繼承依據官方連結 |

---

## 6. `dist/cash_acceptance_policies.csv`（`46` 行，22 欄，100% 二十國集團）

| 欄位名稱 | 數據類型 | 繁體中文（香港）說明 |
| :--- | :--- | :--- |
| `jurisdiction_code` | 字串 | 法域代碼 |
| `jurisdiction_name_en` | 字串 | 法域英文名稱 |
| `jurisdiction_name_zh` | 字串 | 法域中文名稱 |
| `currency_code` | 字串 | ISO 4217 幣種代碼 |
| `currency_name_en` | 字串 | 貨幣英文名稱 |
| `currency_symbol` | 字串 | 貨幣符號 |
| `policy_status` | 枚舉 | 政策狀態（現行生效／已頒布待生效） |
| `retail_cash_mandatory` | 枚舉 | 零售商戶強制收現規則 |
| `retail_cash_mandatory_cap_amount` | 數值／空 | 零售強制收現金額上限 |
| `retail_cash_mandatory_cap_currency` | 字串／空 | 強制收現上限幣種 |
| `aml_cash_limit_amount` | 數值／空 | 打擊洗錢／稅務現金上限 |
| `aml_cash_limit_currency` | 字串／空 | 現金上限幣種 |
| `aml_cash_limit_operator` | 枚舉／空 | 邊界運算符（嚴格小於 `<`／小於或等於 `≤`） |
| `aml_cash_limit_scope` | 枚舉 | 適用交易範圍 |
| `effective_date` | 日期／空 | 生效日期（`YYYY-MM-DD`） |
| `legal_basis` | 字串 | 法例／通告／立法會回覆依據 |
| `source_url` | 網址 | 一手官方深層連結（100.0%） |
| `last_verified` | 日期 | 最近核驗日期（`YYYY-MM-DD`） |
| `notes` | 字串／空 | 豁免及實務備註 |
| `archive_url` | 網址／空 | 已驗證之永久存檔連結 |
| `reviewed_by` | 字串／空 | 外部同行覆核署名 |
| `review_date` | 日期／空 | 外部同行覆核日期 |

---

## 7. SQLite 查詢視圖（`dist/legal_tender.sqlite`）

1. `v_legal_tender_full`：關聯法域及貨幣元數據的直接規則表（`1,961` 行）。
2. `v_legal_tender_effective`：直接規則與聯盟繼承展開後之有效規則（`3,435` 行，涵蓋 `257` 個法域）。
3. `v_cash_policies_full`：零售收現及打擊洗錢現金限額政策（`46` 行，100% 二十國集團）。
4. `v_jurisdiction_coverage`：全部 `259` 個法域的覆蓋狀態與最高證據等級匯總。
