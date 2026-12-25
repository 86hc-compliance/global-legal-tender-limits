# 数据字典与合规声明（全球法定偿付上限数据集 `v1.0.0`）

- **数据集**：全球法定偿付上限数据集（`v1.0.0`）
- **发布机构**：恒诚商务有限公司（HC BUSINESS LIMITED · 86HC Research），中国香港（公司注册编号：`2442486`；商业登记号码：`66820292`；TCSP 牌照编号：`TC006431`；维基数据：[`Q141959265`](https://www.wikidata.org/wiki/Q141959265)）
- **许可协议**：**CC-BY-4.0**（数据、数据结构定义、编译产物与文档）· **MIT**（脚本、示例、测试与持续集成配置）
- **源代码库**：https://github.com/86hc-compliance/global-legal-tender-limits

---

## 1. 零个人资料合规声明（香港第 486 章）

本数据集 **100% 辑录自公开成文法例、货币联盟条约、官方宪报/公报及央行公开文件**，**不含任何香港《个人资料（私隐）条例》（第 486 章）所指的个人资料**（不含自然人姓名、身份证号、住址、银行账户号、电话或电邮）。`reviewed_by` 字段仅预留给自愿且明确同意署名的公开同行复核者，当前全部记录为空值（`0 / 1,961`）。

## 2. 开放许可与复用兼容性声明

数据部分采用 **CC-BY-4.0** 开放许可，允许免费下载、复制、分发、改编及**商业与非商业用途免费再利用**（须注明数据来源），兼容香港特区政府 **`DATA.GOV.HK` 使用条款**。

## 3. 技术与字符编码规范

- **表格格式**：符合 RFC 4180，**单行表头**，LF 换行，无 BOM 的 UTF-8。
- **字符集**：完整支持 **ISO/IEC 10646 / Unicode UTF-8**。
- **数值精度**：`examples/check_payment.py` 全部采用精确十进制运算，避免浮点误差。
- **校验机制**：附 JSON Schema、标准化数据包清单（`datapackage.json`）及 SHA-256 校验清单（`dist/SHA256SUMS.txt`）。

---

## 4. `dist/legal_tender_full.csv`（`1,961` 行，37 列）

| 字段名 | 数据类型 | 简体中文说明 |
| :--- | :--- | :--- |
| `id` | 整数 | 代理主键编号 |
| `jurisdiction_code` | 字符串 | ISO 3166-1/2 或货币联盟代码（如 `HK`、`GB-ENG`、`EU`、`XU-XOF`） |
| `jurisdiction_name_en` | 字符串 | 法域英文统计名称 |
| `jurisdiction_name_zh` | 字符串 | 法域中文统计名称 |
| `jurisdiction_alpha3` | 字符串/空 | ISO 3166-1 三位字母代码 |
| `jurisdiction_numeric_code` | 字符串/空 | ISO 3166-1 数字代码 |
| `parent_country_code` | 字符串/空 | 上级法域代码（`HK`/`MO`/`TW` 为 `CN`；主权国或争议地区为空） |
| `parent_country_name_en` | 字符串/空 | 上级法域英文名称 |
| `parent_country_name_zh` | 字符串/空 | 上级法域中文名称 |
| `is_subdivision` | 整数（`0`/`1`） | `1` 表示次国家级子法域（如 `GB-ENG`、`GB-SCT`） |
| `currency_code` | 字符串 | ISO 4217 三位字母币种代码 |
| `currency_numeric_code` | 字符串 | ISO 4217 三位数字代码 |
| `currency_name_en` | 字符串 | 货币英文名称 |
| `currency_name_zh` | 字符串 | 货币中文名称 |
| `currency_symbol` | 字符串 | 常见货币符号 |
| `currency_minor_unit` | 整数（`0–4`） | 辅币小数位数（ISO 4217） |
| `is_primary_currency` | 整数（`0`/`1`） | `1` 表示该法域主要法定货币 |
| `tender_status` | 枚举 | 法定地位分类（法定货币/习惯通用/分区差异） |
| `instrument_type` | 枚举 | 载体类型（纸币/硬币） |
| `denomination` | 数值 | 以主单位计的面额数值 |
| `denomination_label` | 字符串 | 标准化面额标签（如 `HK$10`、`50¢`、`1 jiao`） |
| `circulation_status` | 枚举 | 流通状态（现行流通/停发仍具法偿地位/纪念币/已废止） |
| `limit_type` | 枚举 | 法定偿付上限类型（无限/金额上限/枚数上限/非法定货币/授权央行） |
| `limit_scope` | 枚举 | 上限计算口径（单一面额/合并合计/不适用） |
| `limit_group` | 字符串/空 | 合并上限组标识 |
| `limit_value` | 数值/空 | 数值上限门槛 |
| `limit_unit` | 字符串/空 | 上限单位（ISO 4217 币种代码或枚数单位） |
| `legal_basis` | 字符串 | 法定条文/条例/条约依据 |
| `verification_tier` | 枚举 | 四级证据溯源等级 |
| `effective_date` | 日期/空 | 法例生效日期（`YYYY-MM-DD`） |
| `legal_excerpt` | 字符串/空 | 法例原文摘录 |
| `source_url` | 网址 | 一手官方深层链接 |
| `last_verified` | 日期 | 最近核验日期（`YYYY-MM-DD`） |
| `notes` | 字符串/空 | 实务及条文补充备注 |
| `archive_url` | 网址/空 | 已验证的永久网页存档链接 |
| `reviewed_by` | 字符串/空 | 外部同行复核署名（当前为空） |
| `review_date` | 日期/空 | 外部同行复核日期（`YYYY-MM-DD`） |

---

## 5. `dist/legal_tender_effective.csv` 附加字段（`3,435` 行，31 列）

展开直接规则与 `rule_inheritance`（共 `105` 条货币联盟与美元化继承关系），附加以下 4 列：

| 字段名 | 数据类型 | 简体中文说明 |
| :--- | :--- | :--- |
| `rule_origin` | 枚举 | 规则来源（直接/继承） |
| `inherited_from_code` | 字符串/空 | 被继承法域或货币联盟代码（如 `EU`、`US`、`XU-XOF`） |
| `inheritance_basis` | 字符串/空 | 规则继承法定依据 |
| `inheritance_source_url` | 网址/空 | 继承依据官方链接 |

---

## 6. `dist/cash_acceptance_policies.csv`（`46` 行，22 列，100% 二十国集团）

| 字段名 | 数据类型 | 简体中文说明 |
| :--- | :--- | :--- |
| `jurisdiction_code` | 字符串 | 法域代码 |
| `jurisdiction_name_en` | 字符串 | 法域英文名称 |
| `jurisdiction_name_zh` | 字符串 | 法域中文名称 |
| `currency_code` | 字符串 | ISO 4217 币种代码 |
| `currency_name_en` | 字符串 | 货币英文名称 |
| `currency_symbol` | 字符串 | 货币符号 |
| `policy_status` | 枚举 | 政策状态（现行生效/已颁布待生效） |
| `retail_cash_mandatory` | 枚举 | 零售商户强制收现规则 |
| `retail_cash_mandatory_cap_amount` | 数值/空 | 零售强制收现金额上限 |
| `retail_cash_mandatory_cap_currency` | 字符串/空 | 强制收现上限币种 |
| `aml_cash_limit_amount` | 数值/空 | 反洗钱/税务现金上限 |
| `aml_cash_limit_currency` | 字符串/空 | 现金上限币种 |
| `aml_cash_limit_operator` | 枚举/空 | 边界运算符（严格小于 `<`/小于或等于 `≤`） |
| `aml_cash_limit_scope` | 枚举 | 适用交易范围 |
| `effective_date` | 日期/空 | 生效日期（`YYYY-MM-DD`） |
| `legal_basis` | 字符串 | 法例/通告/议会回复依据 |
| `source_url` | 网址 | 一手官方深层链接（100.0%） |
| `last_verified` | 日期 | 最近核验日期（`YYYY-MM-DD`） |
| `notes` | 字符串/空 | 豁免及实务备注 |
| `archive_url` | 网址/空 | 已验证的永久存档链接 |
| `reviewed_by` | 字符串/空 | 外部同行复核署名 |
| `review_date` | 日期/空 | 外部同行复核日期 |

---

## 7. SQLite 查询视图（`dist/legal_tender.sqlite`）

1. `v_legal_tender_full`：关联法域与货币元数据的直接规则表（`1,961` 行）。
2. `v_legal_tender_effective`：直接规则与联盟继承展开后的有效规则（`3,435` 行，覆盖 `257` 个法域）。
3. `v_cash_policies_full`：零售收现及反洗钱现金限额政策（`46` 行，100% 二十国集团）。
4. `v_jurisdiction_coverage`：全部 `259` 个法域的覆盖状态与最高证据等级汇总。
