# 全球法定偿付上限数据集

[English](README.md) · [繁體中文（香港）](README.zh-HK.md) · [简体中文](README.zh-CN.md) · [方法论与独立性声明](METHODOLOGY.md)

[![版本](https://img.shields.io/badge/%E7%89%88%E6%9C%AC-1.0.0-1d6ff2.svg)](CHANGELOG.md)
[![覆盖范围](https://img.shields.io/badge/%E8%A6%86%E7%9B%96%E8%8C%83%E5%9B%B4-259%20%E6%B3%95%E5%9F%9F%20%C2%B7%20155%20%E6%B3%95%E5%B8%81-059669.svg)](dist/coverage_matrix.json)
[![一手成文法](https://img.shields.io/badge/%E4%B8%80%E6%89%8B%E6%88%90%E6%96%87%E6%B3%95-156%2F158%20%E6%96%87%E4%BB%B6-1d6ff2.svg)](dist/coverage_matrix.json)
[![自动校验](https://img.shields.io/badge/%E8%87%AA%E5%8A%A8%E6%A0%A1%E9%AA%8C-%E9%80%9A%E8%BF%87-059669.svg)](.github/workflows/ci.yml)
[![许可协议](https://img.shields.io/badge/%E8%AE%B8%E5%8F%AF%E5%8D%8F%E8%AE%AE-CC--BY--4.0%20%7C%20MIT-334155.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25626666.svg)](https://doi.org/10.5281/zenodo.25626666)

面向全球支付工程、合规风控、学术研究与人工智能代理的**开源关系型货币法基础数据集**：完整覆盖 **249/249 个 ISO 3166-1 国家/地区**（含子法域及货币联盟共 **259** 个法域）与 **155/155 种现行流通 ISO 4217 法定货币**，并将**面额级法定偿付上限**、**货币联盟规则继承**与**零售强制收现/反洗钱大额现金限额（覆盖 100% 二十国集团经济体）**物理分层。

![全球法定偿付上限数据集 v1.0.0 覆盖与证据溯源概览](assets/global-overview.zh-CN.svg)

---

## 10 秒上手（按角色直达）

| 目标读者 | 最快接入方式 | 核心入口 |
| :--- | :--- | :--- |
| **支付与收银系统工程师** | 使用精确十进制引擎校验混合面额支付（支持联动提示反洗钱/零售现金限额） | `python examples/check_payment.py --jurisdiction FR --currency EUR --banknote 500:10 --include-policy` · [dist/legal_tender.sqlite](dist/legal_tender.sqlite) |
| **合规与反洗钱团队** | 检索 **46 个经济体（100% 二十国集团）** 的强制收现义务、生效状态与严格小于 `<` / 不超过 `≤` 现金限额边界 | [dist/cash_acceptance_policies.csv](dist/cash_acceptance_policies.csv) · [dist/legal_tender_effective.csv](dist/legal_tender_effective.csv) |
| **研究者、媒体与人工智能代理** | 浏览器免安装直接执行结构化查询，或查阅规范引用元数据与简体中文数据字典 | [在线数据库查询](https://lite.datasette.io/?url=https://raw.githubusercontent.com/86hc-compliance/global-legal-tender-limits/main/dist/legal_tender.sqlite) · [简体中文数据字典](platforms/data-gov-hk/DATA_DICTIONARY.zh-CN.md) · [CITATION.cff](CITATION.cff) |

### 无需克隆仓库：一行命令远程直查

```sql
SELECT jurisdiction_code, currency_code, denomination_label, limit_type, limit_value, limit_unit, legal_basis
FROM read_csv_auto('https://raw.githubusercontent.com/86hc-compliance/global-legal-tender-limits/main/dist/legal_tender_effective.csv')
WHERE jurisdiction_code IN ('DE', 'GB-SCT', 'IN', 'JP', 'AU', 'HK')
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

## 最易导致跨境支付踩坑的 6 条真实法定规则

1. **2026 年强制收现立法潮（`AU`、`SE`、`NO`）**：澳大利亚（`F2025L01580`，`2026-01-01` 起）规定大型商超与加油站须在 7:00–21:00 接收 **`≤ AUD 500`** 的面对面现金支付；瑞典（`Lag 2026:769`，`2026-07-01` 起）规定有人值守收银台的杂货店与药店须接收 **`≤ SEK 5,920`**（0.1 倍瑞典年度价格基数）且最多 **`25` 枚硬币**的现金——与挪威 **`NOK 20,000`** 消费者现金权呼应。
2. **保加利亚 `2026-01-01` 启用欧元（`BG`）**：由 `BGN` 切换至 `EUR`，继承欧元区 50 枚硬币上限，本国大额现金限额法定折算为 **`< €5,112.92`**（对应原 `BGN 10,000`）。
3. **英国四地区纸币法定差异（`GB-ENG` 与 `GB-SCT` / `GB-NIR`）**：英格兰银行纸币仅在英格兰与威尔士具备无限法偿地位；**苏格兰与北爱尔兰发行纸币**虽有法定准备金担保，但在英国全境（含当地）均**不具备法定货币地位**。
4. **印度 `₹1` 纸币的法律归类（`IN`）**：依《2011 年铸币法》第 2(a) 条，印度政府发行的 `₹1` 纸币在法律上归为**硬币**，与 `₹1` 及以上硬币共享 **`₹1,000`** 合并上限。
5. **“按每种面额”与“按总枚数”（`JP` 与 `EU`）**：日本硬币上限为**每种面额各 20 枚**；欧元区则为单笔交易**所有面额硬币合计 50 枚**。
6. **欧盟反洗钱条例 `€10,000` 倒计时（`2027-07-10`）**：欧盟 `(EU) 2024/1624` 第 80 条属于“已颁布待生效”（`enacted_pending`），需与已生效的更严成员国上限区分（如法国 `≤ €1,000`、希腊 `≤ €500`、西班牙 `≤ €1,000`、荷兰 `< €3,000`）。

---

## 主要经济体速查表（二十国集团与核心金融中心）

| 法域 | 币种 | 纸币 | 流通硬币上限 | 零售收现义务与反洗钱/税务现金限额 |
| :--- | :--- | :--- | :--- | :--- |
| **`US`** 美国 | `USD` | 无限法偿（含已停发大额钞） | 无限法偿 | 允许事前约定拒收 · 无联邦零售现金禁令 |
| **`DE`** 德国（欧盟） | `EUR` | 无限法偿 | **合计 50 枚**（欧盟条例） | 原则必收（设豁免）· **`≤ €10,000`**（`2027-07-10` 生效） |
| **`FR`** 法国（欧盟） | `EUR` | 无限法偿 | **合计 50 枚**（欧盟条例） | 原则必收（设豁免）· **`≤ €1,000`**（已生效） |
| **`GB-ENG`** 英格兰及威尔士 | `GBP` | 无限法偿（英格兰银行纸币） | `1p/2p`：`20p` · `5p/10p`：`£5` · `20p/50p`：`£10` · `£1/£2`：无限 | 分区规则存在差异 |
| **`GB-SCT`** 苏格兰 | `GBP` | **非法定货币** | 同英国硬币分档 | 当地银行券系习惯流通而非法定货币 |
| **`CN`** 中国内地 | `CNY` | 无限法偿 | 无限法偿 | 法定必收 · 无零售现金支付禁令 |
| **`HK`** 中国香港 | `HKD` | 无限法偿 | `< HK$1`：**`HK$2`** · `≥ HK$1`：**`HK$100`** | 允许事前约定拒收 · 无零售现金禁令 |
| **`JP`** 日本 | `JPY` | 无限法偿 | **每种面额各 20 枚** | 允许事前约定拒收 · 无零售现金禁令 |
| **`IN`** 印度 | `INR` | 无限（`₹1` 钞计入硬币） | `50p`：**`₹10`** · `₹1` 及以上与 `₹1` 钞：**`₹1,000`** | 原则必收（设豁免）· 税务 **`< ₹200,000`** |
| **`AU`** 澳大利亚 | `AUD` | 无限法偿 | `5¢–50¢`：**`$5`** · `$1`：**`$10`** · `$2`：**`$20`** | **强制 `≤ AUD 500`**（商超/加油站，`2026-01-01`） |
| **`CA`** 加拿大 | `CAD` | 无限（5 种旧钞已废止） | `5¢`：`$5` · `10¢–50¢`：`$10` · `$1`：`$25` · `$2`：`$40` | 允许事前约定拒收 · 无联邦零售现金禁令 |
| **`CH`** 瑞士 | `CHF` | 无限法偿 | **合计 100 枚** | 允许事前约定拒收 · 无现金禁令（仅客户尽职审查门槛） |
| **`SG`** 新加坡 | `SGD` | 无限法偿 | **每种面额各 20 枚** | 允许事前约定拒收 · 无零售现金禁令 |
| **`SE`** 瑞典 | `SEK` | 无限法偿 | 无限（央行法） | **强制 `≤ SEK 5,920` / 25 枚硬币**（杂货/药店，`2026-07-01`） |
| **`NO`** 挪威 | `NOK` | 无限法偿 | **每种面额各 25 枚** | **强制 `≤ NOK 20,000`** · 反洗钱 **`< NOK 40,000`** |
| **`BR`** 巴西 | `BRL` | 无限法偿 | 无限法偿 | 原则必收（设豁免）· 无零售现金禁令 |
| **`ZA`** 南非 | `ZAR` | 无限法偿 | `10¢–50¢`：**`R5`** · `R1` 及以上：**`R50`** | 允许事前约定拒收 · `≥ R50,000` 须作大额现金交易报告 |

> 完整 **259 个法域** 与 **46 项现金及反洗钱政策**（含 `AR`、`MX`、`RU`、`TR`、`BG`、`NL`、`DK`、`PL`、`RO`、`QA`、`SA`、`AE`、`IL`、`KR`、`ID`）详见 [dist/legal_tender_effective.csv](dist/legal_tender_effective.csv) 与 [dist/cash_acceptance_policies.csv](dist/cash_acceptance_policies.csv)。

---

## 全球覆盖与数据架构

| 指标 | 数量 | 说明 |
| :--- | ---: | :--- |
| **法域总数**（`data/countries.json`） | **259** | 249 个 ISO 3166-1 + 10 个子法域/货币联盟（`161` 直接规则、`96` 联盟继承、`1` 分区规则、`1` 无通用货币） |
| **现行流通法定货币**（`data/currencies.json`） | **155 / 155** | 同步至瑞士 SIX 集团官方名单（`2026-09-17`，含 `BG→EUR`、`XCG`、`ZWG`、`SLE`） |
| **法域–币种映射** | **270** | `267` 法定货币 + `2` 习惯通用（`BN`/`SGD`、`SG`/`BND`）+ `1` 分区差异（`GB`/`GBP`） |
| **直接法定规则**（`data/rules/*.json`） | **1,961** | `158` 份文件 · `105` 条继承关系 → 展开为 **`3,435` 条有效规则** |
| **零售收现与反洗钱政策** | **46** | **100% 二十国集团**覆盖 · **100.0%** 官方深链 · 区分已生效/待生效与 `<`/`≤` 运算符 |

```mermaid
erDiagram
    countries ||--o{ countries : "parent_code -> code"
    countries ||--o{ country_currencies : "jurisdiction_code -> code"
    currencies ||--o{ country_currencies : "currency_code -> code"
    country_currencies ||--o{ legal_tender_rules : "(jurisdiction_code, currency_code)"
    country_currencies ||--o{ rule_inheritance : "(jurisdiction_code, currency_code)"
    country_currencies ||--o{ cash_acceptance_policies : "(jurisdiction_code, currency_code)"
```

### 核心编译产物（`dist/`）

| 文件 | 说明 |
| :--- | :--- |
| [dist/legal_tender.sqlite](dist/legal_tender.sqlite) | 6 张规范化数据表（含外键、约束与索引）及 4 个查询视图 |
| [dist/legal_tender_full.csv](dist/legal_tender_full.csv) | 直接法定规则明细（`1,961` 行，无 BOM 的 UTF-8，LF 换行） |
| [dist/legal_tender_effective.csv](dist/legal_tender_effective.csv) | 直接规则 + 货币联盟继承展开后的有效规则（`3,435` 行，覆盖 `257` 个法域） |
| [dist/cash_acceptance_policies.csv](dist/cash_acceptance_policies.csv) | 零售收现义务、强制收现金额上限与反洗钱现金上限（`46` 行，100% 二十国集团） |
| [dist/coverage_matrix.json](dist/coverage_matrix.json) | 全量 `259` 个法域覆盖率与四级证据统计矩阵 |
| [dist/legal_tender_full.json](dist/legal_tender_full.json) | 包含全部表及有效视图的合并数据包 |
| [dist/SHA256SUMS.txt](dist/SHA256SUMS.txt) | 全部 6 份编译产物的 SHA-256 完整性校验清单 |
| [datapackage.json](datapackage.json) | 标准化数据包清单（共 `170` 项带哈希资源） |

---

## 证据透明分层与开放同行复核

每条规则均显式标注证据等级（`verification_tier`）与流通状态（现行流通 `circulating`：`1,909`；已停发仍具法偿地位 `withdrawn_still_legal_tender`：`28`；纪念法偿币 `commemorative_legal_tender`：`7`；已废止退出流通 `demonetized`：`17`），并由自动校验门禁保证**零未核验数值上限或废止宣告**。

| 证据等级 (`verification_tier`) | 规则条数 | 占比 | 最高有效等级法域 | 核验门槛 |
| :--- | ---: | ---: | ---: | :--- |
| **`primary_statute_verbatim`** | **1,856** | **94.65%** | **190** | 国内官方成文法/PDF 深链 + 生效日期 + 逐字内层引文（非中日韩 ≥ 30 字符 / 中日韩 ≥ 12 字符） |
| **`monetary_treaty`** | **79** | **4.03%** | **66** | 欧盟/区域货币联盟条约深链 + 生效日期 + 逐字内层引文（含 `EU`、`XOF`、`XAF`、`XCD`、`XCG`） |
| **`central_bank_official`** | **0** | **0.00%** | **0** | 央行通告、指引或官方立法入口深链（已清零） |
| **`secondary_compilation`** | **26** | **1.33%** | **2** | 仅限无限偿付规则（`ER`、`KP`）— **零数值上限或废止宣告** |

- **一手成文法/条约文件占比**：**`156 / 158`（`98.7%`）** · **未核验数值上限**：**`0`**
- **深链率**：规则 **`1,961 / 1,961`（`100.0%`）** · 现金政策 **`46 / 46`（`100.0%`）**
- **生效日期覆盖**：**`1,961 / 1,961`（`100.0%`）**
- **永久网页快照（HTTP 200）**：规则 **`1,399 / 1,961`（`71.34%`，`115` 文件）** · 现金政策 **`35 / 46`（`76.09%`）**
- **外部同行复核（`reviewed_by`）**：**`0 / 1,961`** — **诚邀法律与央行研究者参与**：欢迎通过 [同行复核模板](.github/ISSUE_TEMPLATE/peer-review.yml) 核验任意重点法域（`US`、`EU`、`GB`、`CN`、`JP`、`IN`、`AU`、`CA`、`CH`、`SG`、`HK`、`BR`、`MX`、`ZA`），核实后将在规则字段与发行元数据永久署名致谢。

### 本地校验与命令行用法

```bash
pip install -r requirements.txt
python scripts/validate.py
python scripts/build.py
python -m unittest discover -s tests -v
python scripts/package_release.py

# 校验面额法定偿付上限，并联动输出独立反洗钱政策提示
python examples/check_payment.py --jurisdiction FR --currency EUR --banknote 500:10 --include-policy
python examples/check_payment.py --jurisdiction IN --currency INR --banknote 1:100 --coin 10:91
python examples/check_payment.py --jurisdiction GB-ENG --currency GBP --coin 5:1 --circulating-only
```

---

### 安装为 Agent Skills（ClawHub 与 skills.sh · 三语版本）

可在兼容 `SKILL.md` 的智能体环境中直接安装 100% 离线、零联网的法定货币与反洗钱现金限额校验器（纯 Python 3 标准库 `scripts/check_legal_tender.py`），提供**英文、简体中文、香港繁体中文**三语版本：

```bash
# 通过 skills.sh 从 GitHub 一键安装全部 3 个三语技能
npx skills add 86hc-compliance/global-legal-tender-limits

# 通过 ClawHub 按语种安装
clawhub install global-legal-tender-limits     # English
clawhub install global-legal-tender-limits-zh  # 简体中文
clawhub install global-legal-tender-limits-tc  # 繁體中文（香港）
```

- **ClawHub 列表**：[`global-legal-tender-limits`](https://clawhub.ai/86hc/skills/global-legal-tender-limits) · [`global-legal-tender-limits-zh`](https://clawhub.ai/86hc/skills/global-legal-tender-limits-zh) · [`global-legal-tender-limits-tc`](https://clawhub.ai/86hc/skills/global-legal-tender-limits-tc)

---

## 引用、中立性声明与双许可

由 **恒诚商务有限公司（HC BUSINESS LIMITED，中国香港 · 86HC Research）**（维基数据：[`Q141959265`](https://www.wikidata.org/wiki/Q141959265)）独立出资维护，未接受卡组织、造币游说团体或任何单一央行资助，仓库内保持零广告、零商业导流。法定机构披露与利益冲突声明详见 [METHODOLOGY.md](METHODOLOGY.md)。

> **ISO 3166 命名与中立性声明**：`data/countries.json` 严格采用权威 **ISO 3166-1** 统计与货币法域代码（涵盖主权国家、特别行政区及独立货币管辖区），并按国际标准化组织与联合国统计规范标注：**中国香港（`HK`）**、**中国澳门（`MO`）** 与 **中国台湾（`TW`，英文 `Taiwan, Province of China`）** 均设 `parent_code: "CN"`；双边或联合国争议领土条目（`FK`、`GS`、`IO`、`EH`、`PS`）统一设 `parent_code: null`，仅作货币法域统计参考，不代表政治立场。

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

- 引用元数据：[CITATION.cff](CITATION.cff) · 归档元数据：[.zenodo.json](.zenodo.json) · 数据字典：[DATA_DICTIONARY.zh-CN.md](platforms/data-gov-hk/DATA_DICTIONARY.zh-CN.md)
- 治理文档：[METHODOLOGY.md](METHODOLOGY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)
- **双许可**：数据集、数据结构定义、编译产物与文档采用 **[CC-BY-4.0 (`LICENSE-DATA`)](LICENSE-DATA)**；脚本、示例、测试与持续集成配置采用 **[MIT (`LICENSE-CODE`)](LICENSE-CODE)**（总览 [LICENSE](LICENSE)）。
