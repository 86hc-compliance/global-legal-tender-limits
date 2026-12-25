#!/usr/bin/env python3
"""Generate pure single-language overview SVGs from compiled dist/ artifacts (pure Python stdlib).

Outputs:
  - assets/global-overview.svg       (Hong Kong Oxford English)
  - assets/global-overview.zh-CN.svg (Mainland Simplified Chinese)
  - assets/global-overview.zh-HK.svg (Hong Kong Traditional Chinese)

Design: Swiss institutional minimalism — white canvas, full 1px closed borders,
symmetric 8px corners, restrained font weights (500/600), zero thick left accent strips.
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
ASSETS_DIR = ROOT / "assets"

LOCALES: dict[str, dict] = {
    "en": {
        "out": "global-overview.svg",
        "font": '-apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", Arial, sans-serif',
        "title": "Global Legal Tender Limits v{version} Coverage and Provenance Overview",
        "desc": (
            "Summary of {total_jur} jurisdictions, {cur_tot} ISO 4217 currencies, "
            "{total_rules:,} direct rules, {eff_rows:,} effective rows, {pol_cnt} cash and AML policies "
            "covering 100% of G20, four-tier provenance breakdown, coin limit regimes, and key 2026-2027 milestones."
        ),
        "header": "Global Legal Tender Limits",
        "badge_x": 330,
        "subtitle": "ISO 3166 × ISO 4217 statutory acceptance limits, monetary union inheritance & retail cash / AML policies",
        "kpis": [
            ("Jurisdictions Covered", "249/249 ISO 3166-1 + 10 unions/subs"),
            ("ISO 4217 Currencies", "100% active circulating fiat (SIX 2026)"),
            ("Direct Statutory Rules", "{eff_rows:,} effective rows via union inheritance"),
            ("Cash & AML Policies", "100% G20 · 100% deep official URLs"),
        ],
        "left_title": "Four-Tier Provenance Distribution",
        "tiers": [
            ("primary_statute_verbatim", "Primary Statute (Verbatim)", "#1d6ff2"),
            ("monetary_treaty", "Monetary Treaty", "#059669"),
            ("central_bank_official", "Central Bank Official", "#475569"),
            ("secondary_compilation", "Secondary Compilation", "#d97706"),
        ],
        "left_footer": "Primary-statute / treaty files: {gold_files}/{files_total} · Deep URLs: {deep_pct:.1f}% · Unverified caps: {unverified}",
        "right_title": "Circulating Coin Regimes & 2026–2027 Shifts",
        "right_sub": "Direct Currency Regimes ({coin_total} jurisdiction–currency pairs)",
        "coin_labels": [("capped", "Numeric Cap", "#1d6ff2"), ("unlimited", "Unlimited", "#059669"), ("delegated", "Delegated", "#64748b")],
        "milestones_sub": "Selected 2026–2027 Legislative Milestones",
        "shifts": [
            ("AU", "2026-01-01", "Supermarkets & fuel mandatory ≤ AUD 500", "In Force"),
            ("BG", "2026-01-01", "Euro adoption (BGN → EUR) · AML < €5,112.92", "In Force"),
            ("SE", "2026-07-01", "Groceries & pharmacies ≤ SEK 5,920 / 25 coins", "In Force"),
            ("EU", "2027-07-10", "EU AMLR 2024/1624 cash cap ≤ €10,000", "Enacted"),
        ],
        "pill_in_force": "In Force",
        "pill_enacted": "Enacted",
        "footer_left": "Published independently by 86HC Research (HC BUSINESS LIMITED, Hong Kong SAR · Wikidata Q141959265)",
        "footer_right": "CC-BY-4.0 (Data) · MIT (Code) · Zero sponsorship",
    },
    "zh-CN": {
        "out": "global-overview.zh-CN.svg",
        "font": '-apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", "Microsoft YaHei", Arial, sans-serif',
        "title": "全球法定偿付上限数据集 v{version} 覆盖与证据溯源概览",
        "desc": (
            "汇总 {total_jur} 个法域、{cur_tot} 种 ISO 4217 现行法币、{total_rules:,} 条直接规则、"
            "{eff_rows:,} 条有效规则及 {pol_cnt} 项零售收现与反洗钱政策（覆盖 100% G20）、四级证据溯源分布、"
            "流通硬币规管模式与 2026–2027 关键新法。"
        ),
        "header": "全球法定偿付上限数据集",
        "badge_x": 318,
        "subtitle": "ISO 3166 × ISO 4217 法定偿付上限、货币联盟规则继承与零售收现及反洗钱政策",
        "kpis": [
            ("覆盖法域", "249/249 个 ISO 3166-1 + 10 个子法域/联盟"),
            ("现行流通法币", "100% 现行流通法币（SIX 2026）"),
            ("直接法定规则", "经联盟继承展开共 {eff_rows:,} 条有效规则"),
            ("零售收现与反洗钱政策", "100% G20 · 100% 官方深链"),
        ],
        "left_title": "四级证据溯源分布",
        "tiers": [
            ("primary_statute_verbatim", "一手成文法原文", "#1d6ff2"),
            ("monetary_treaty", "货币联盟条约", "#059669"),
            ("central_bank_official", "央行官方指引", "#475569"),
            ("secondary_compilation", "二手汇编（仅无限法偿）", "#d97706"),
        ],
        "left_footer": "一手成文法/条约文件：{gold_files}/{files_total} · 官方深链：{deep_pct:.1f}% · 未核验上限：{unverified}",
        "right_title": "流通硬币规管模式与 2026–2027 关键新法",
        "right_sub": "直接规则币种规管模式（共 {coin_total} 组法域–币种）",
        "coin_labels": [("capped", "数值上限", "#1d6ff2"), ("unlimited", "无限法偿", "#059669"), ("delegated", "授权央行", "#64748b")],
        "milestones_sub": "2026–2027 代表性法定变更节点",
        "shifts": [
            ("AU", "2026-01-01", "大型商超及加油站强制收现 ≤ AUD 500", "已生效"),
            ("BG", "2026-01-01", "保加利亚启用欧元 · 现金限额 < €5,112.92", "已生效"),
            ("SE", "2026-07-01", "杂货店及药店强制收现 ≤ SEK 5,920 / 25 枚", "已生效"),
            ("EU", "2027-07-10", "欧盟 AMLR 2024/1624 现金上限 ≤ €10,000", "待生效"),
        ],
        "pill_in_force": "已生效",
        "pill_enacted": "待生效",
        "footer_left": "由恒诚商务有限公司（HC BUSINESS LIMITED，中国香港）独立发布 · Wikidata Q141959265",
        "footer_right": "CC-BY-4.0（数据）· MIT（代码）· 零资助",
    },
    "zh-HK": {
        "out": "global-overview.zh-HK.svg",
        "font": '-apple-system, BlinkMacSystemFont, "PingFang HK", "Noto Sans HK", "Microsoft JhengHei", Arial, sans-serif',
        "title": "全球法定償付上限數據集 v{version} 覆蓋與證據溯源概覽",
        "desc": (
            "匯總 {total_jur} 個法域、{cur_tot} 種 ISO 4217 現行法幣、{total_rules:,} 條直接規則、"
            "{eff_rows:,} 條有效規則及 {pol_cnt} 項零售收現及打擊洗錢政策（涵蓋 100% G20）、四級證據溯源分佈、"
            "流通硬幣規管模式與 2026–2027 重要法例。"
        ),
        "header": "全球法定償付上限數據集",
        "badge_x": 318,
        "subtitle": "ISO 3166 × ISO 4217 法定償付上限、貨幣聯盟規則繼承與零售收現及打擊洗錢政策",
        "kpis": [
            ("覆蓋法域", "249/249 個 ISO 3166-1 + 10 個子法域／聯盟"),
            ("現行流通法幣", "100% 現行流通法幣（SIX 2026）"),
            ("直接法定規則", "經聯盟繼承展開共 {eff_rows:,} 條有效規則"),
            ("零售收現及打擊洗錢政策", "100% G20 · 100% 官方深鏈"),
        ],
        "left_title": "四級證據溯源分佈",
        "tiers": [
            ("primary_statute_verbatim", "一手成文法原文", "#1d6ff2"),
            ("monetary_treaty", "貨幣聯盟條約", "#059669"),
            ("central_bank_official", "央行官方指引", "#475569"),
            ("secondary_compilation", "二手匯編（僅無限法定貨幣）", "#d97706"),
        ],
        "left_footer": "一手成文法／條約檔案：{gold_files}/{files_total} · 官方深鏈：{deep_pct:.1f}% · 未核驗上限：{unverified}",
        "right_title": "流通硬幣規管模式與 2026–2027 重要法例",
        "right_sub": "直接規則幣種規管模式（共 {coin_total} 組法域–幣種）",
        "coin_labels": [("capped", "數值上限", "#1d6ff2"), ("unlimited", "無限法定貨幣", "#059669"), ("delegated", "授權央行", "#64748b")],
        "milestones_sub": "2026–2027 代表性法定變更節點",
        "shifts": [
            ("AU", "2026-01-01", "大型超市及油站強制收現 ≤ AUD 500", "已生效"),
            ("BG", "2026-01-01", "保加利亞啟用歐元 · 現金限額 < €5,112.92", "已生效"),
            ("SE", "2026-07-01", "雜貨店及藥房強制收現 ≤ SEK 5,920 / 25 枚", "已生效"),
            ("EU", "2027-07-10", "歐盟 AMLR 2024/1624 現金上限 ≤ €10,000", "待生效"),
        ],
        "pill_in_force": "已生效",
        "pill_enacted": "待生效",
        "footer_left": "由恒誠商務有限公司（HC BUSINESS LIMITED，中國香港）獨立發佈 · Wikidata Q141959265",
        "footer_right": "CC-BY-4.0（數據）· MIT（代碼）· 零資助",
    },
}


def _coin_regime_counts(db_path: Path) -> dict[str, int]:
    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(
            """
            SELECT jurisdiction_code, currency_code, limit_type
            FROM legal_tender_rules
            WHERE instrument_type = 'coin' AND circulation_status = 'circulating'
            """
        ).fetchall()
    finally:
        conn.close()

    by_pair: dict[tuple[str, str], set[str]] = {}
    for j_code, c_code, ltype in rows:
        by_pair.setdefault((j_code, c_code), set()).add(ltype)

    counts: Counter[str] = Counter()
    for ltypes in by_pair.values():
        if "max_amount" in ltypes or "max_count" in ltypes:
            counts["capped"] += 1
        elif "delegated_to_authority" in ltypes:
            counts["delegated"] += 1
        elif "unlimited" in ltypes:
            counts["unlimited"] += 1
        else:
            counts["other"] += 1
    return dict(counts)


def _render_svg(cfg: dict, cov: dict, eff_rows: int, coin_regimes: dict[str, int]) -> str:
    summary = cov["summary"]
    ps = cov["provenance_summary"]
    tiers = ps["rules_by_verification_tier"]
    version = cov["schema_version"]

    total_rules = sum(v["count"] for v in tiers.values())
    total_jur = summary["total_jurisdictions"]
    cur_cov = summary["currencies_covered"]
    cur_tot = summary["currencies_total"]
    pol_cnt = summary["with_cash_policy"]
    coin_total = sum(coin_regimes.values()) or 1

    bar_x = 56
    bar_w = 392
    tier_bars_svg: list[str] = []
    y = 262
    for key, label, color in cfg["tiers"]:
        cnt = tiers[key]["count"]
        pct = tiers[key]["pct"]
        fill_rect = ""
        if cnt > 0:
            fill_w = max(4.0, round(bar_w * (cnt / total_rules), 1))
            fill_rect = f'<rect x="{bar_x}" y="{y + 8}" width="{fill_w}" height="10" rx="5" fill="{color}"/>'
        tier_bars_svg.append(
            f'<text x="{bar_x}" y="{y}" font-size="12" font-weight="500" fill="#0f172a">{escape(label)}</text>'
            f'<text x="{bar_x + bar_w}" y="{y}" text-anchor="end" font-size="12" font-weight="500" fill="#334155" '
            f'style="font-variant-numeric:tabular-nums">{cnt:,} ({pct:.1f}%)</text>'
            f'<rect x="{bar_x}" y="{y + 8}" width="{bar_w}" height="10" rx="5" fill="#e2e8f0"/>'
            f'{fill_rect}'
        )
        y += 44

    seg_x = 512
    seg_w = 392
    seg_y = 266
    seg_svg: list[str] = []
    cur_x = float(seg_x)
    legend_x = seg_x
    for key, label, color in cfg["coin_labels"]:
        c = coin_regimes.get(key, 0)
        w = round(seg_w * (c / coin_total), 1)
        if key == "delegated":
            w = max(0.0, round(seg_x + seg_w - cur_x, 1))
        seg_svg.append(f'<rect x="{cur_x:.1f}" y="{seg_y}" width="{w:.1f}" height="14" rx="2" fill="{color}"/>')
        cur_x += w
        seg_svg.append(
            f'<rect x="{legend_x}" y="{seg_y + 26}" width="10" height="10" rx="2" fill="{color}"/>'
            f'<text x="{legend_x + 16}" y="{seg_y + 35}" font-size="11.5" fill="#334155" '
            f'style="font-variant-numeric:tabular-nums">{escape(label)}: {c}</text>'
        )
        legend_x += 132

    shift_svg: list[str] = []
    sy = 338
    for code, dt, desc, status in cfg["shifts"]:
        is_active = status == cfg["pill_in_force"]
        pill_bg = "#ecfdf5" if is_active else "#f1f5f9"
        pill_fg = "#047857" if is_active else "#475569"
        shift_svg.append(
            f'<rect x="512" y="{sy}" width="392" height="28" rx="6" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>'
            f'<text x="524" y="{sy + 18}" font-size="11" font-weight="600" fill="#0f172a" '
            f'font-family="ui-monospace,SFMono-Regular,Consolas,monospace">{escape(code)}</text>'
            f'<text x="550" y="{sy + 18}" font-size="11" fill="#64748b" '
            f'font-family="ui-monospace,SFMono-Regular,Consolas,monospace">{escape(dt)}</text>'
            f'<text x="626" y="{sy + 18}" font-size="10.2" fill="#334155">{escape(desc)}</text>'
            f'<rect x="845" y="{sy + 6}" width="51" height="16" rx="8" fill="{pill_bg}" stroke="#e2e8f0" stroke-width="0.8"/>'
            f'<text x="870.5" y="{sy + 17.5}" text-anchor="middle" font-size="9.5" font-weight="500" fill="{pill_fg}">{escape(status)}</text>'
        )
        sy += 34

    kpi_vals = [f"{total_jur}", f"{cur_cov} / {cur_tot}", f"{total_rules:,}", f"{pol_cnt}"]
    kpi_colors = ["#0f172a", "#0f172a", "#0f172a", "#059669"]
    kpi_svg: list[str] = []
    for idx, (label, sub_tpl) in enumerate(cfg["kpis"]):
        kx = 40 + idx * 224
        sub = sub_tpl.format(eff_rows=eff_rows)
        kpi_svg.append(
            f'<rect x="{kx}" y="110" width="208" height="78" rx="8" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>'
            f'<text x="{kx + 16}" y="144" font-size="26" font-weight="600" fill="{kpi_colors[idx]}" '
            f'style="font-variant-numeric:tabular-nums">{escape(kpi_vals[idx])}</text>'
            f'<text x="{kx + 16}" y="164" font-size="12" font-weight="500" fill="#334155">{escape(label)}</text>'
            f'<text x="{kx + 16}" y="179" font-size="10.2" fill="#64748b">{escape(sub)}</text>'
        )

    title_txt = cfg["title"].format(version=version)
    desc_txt = cfg["desc"].format(
        total_jur=total_jur,
        cur_tot=cur_tot,
        total_rules=total_rules,
        eff_rows=eff_rows,
        pol_cnt=pol_cnt,
    )
    left_footer = cfg["left_footer"].format(
        gold_files=ps["direct_files_gold_tier"],
        files_total=ps["direct_files_total"],
        deep_pct=ps["deep_url_ratio_pct"],
        unverified=ps["unverified_numeric_caps"],
    )
    right_sub = cfg["right_sub"].format(coin_total=coin_total)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="530" viewBox="0 0 960 530" role="img" aria-labelledby="title desc">
  <title id="title">{escape(title_txt)}</title>
  <desc id="desc">{escape(desc_txt)}</desc>
  <style>
    text {{ font-family: {cfg["font"]}; }}
  </style>

  <rect x="0" y="0" width="960" height="530" fill="#ffffff"/>
  <rect x="16" y="16" width="928" height="498" rx="12" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>

  <text x="40" y="54" font-size="22" font-weight="600" fill="#0f172a">{escape(cfg["header"])}</text>
  <rect x="{cfg["badge_x"]}" y="37" width="58" height="22" rx="11" fill="#eff6ff" stroke="#bfdbfe" stroke-width="1"/>
  <text x="{cfg["badge_x"] + 29}" y="52" text-anchor="middle" font-size="11.5" font-weight="500" fill="#1d6ff2">v{escape(version)}</text>
  <text x="40" y="76" font-size="12.5" fill="#475569">{escape(cfg["subtitle"])}</text>
  <line x1="40" y1="92" x2="920" y2="92" stroke="#e2e8f0" stroke-width="1"/>

  <g>
    {''.join(kpi_svg)}
  </g>

  <rect x="40" y="206" width="424" height="266" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>
  <text x="56" y="232" font-size="14" font-weight="600" fill="#0f172a">{escape(cfg["left_title"])}</text>
  <line x1="56" y1="242" x2="448" y2="242" stroke="#f1f5f9" stroke-width="1"/>
  {''.join(tier_bars_svg)}
  <text x="56" y="454" font-size="11" fill="#475569" style="font-variant-numeric:tabular-nums">{escape(left_footer)}</text>

  <rect x="496" y="206" width="424" height="266" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>
  <text x="512" y="232" font-size="14" font-weight="600" fill="#0f172a">{escape(cfg["right_title"])}</text>
  <line x1="512" y1="242" x2="904" y2="242" stroke="#f1f5f9" stroke-width="1"/>
  <text x="512" y="258" font-size="11.5" font-weight="500" fill="#475569">{escape(right_sub)}</text>
  {''.join(seg_svg)}
  <text x="512" y="328" font-size="11.5" font-weight="500" fill="#475569">{escape(cfg["milestones_sub"])}</text>
  {''.join(shift_svg)}

  <line x1="40" y1="486" x2="920" y2="486" stroke="#e2e8f0" stroke-width="1"/>
  <text x="40" y="503" font-size="10.5" fill="#64748b">{escape(cfg["footer_left"])}</text>
  <text x="920" y="503" text-anchor="end" font-size="10.5" fill="#64748b">{escape(cfg["footer_right"])}</text>
</svg>
'''


def main() -> int:
    cov = json.loads((DIST_DIR / "coverage_matrix.json").read_text(encoding="utf-8"))
    conn = sqlite3.connect(str(DIST_DIR / "legal_tender.sqlite"))
    try:
        eff_rows = conn.execute("SELECT COUNT(*) FROM v_legal_tender_effective").fetchone()[0]
    finally:
        conn.close()
    coin_regimes = _coin_regime_counts(DIST_DIR / "legal_tender.sqlite")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for lang, cfg in LOCALES.items():
        out_path = ASSETS_DIR / cfg["out"]
        svg = _render_svg(cfg, cov, eff_rows, coin_regimes)
        out_path.write_text(svg, encoding="utf-8", newline="\n")
        print(f"Generated [{lang}] {out_path} ({out_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
