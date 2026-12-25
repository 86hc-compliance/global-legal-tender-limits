#!/usr/bin/env python3
"""Generate assets/global-overview.svg from compiled dist/ artifacts (pure Python stdlib).

Design: Swiss institutional minimalism — white canvas, full 1px closed borders,
symmetric 8px corners, restrained palette, zero thick left accent strips.
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
OUT_SVG = ROOT / "assets" / "global-overview.svg"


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


def main() -> int:
    cov = json.loads((DIST_DIR / "coverage_matrix.json").read_text(encoding="utf-8"))
    summary = cov["summary"]
    ps = cov["provenance_summary"]
    tiers = ps["rules_by_verification_tier"]
    version = cov["schema_version"]

    total_rules = sum(v["count"] for v in tiers.values())
    total_jur = summary["total_jurisdictions"]
    cur_cov = summary["currencies_covered"]
    cur_tot = summary["currencies_total"]
    pol_cnt = summary["with_cash_policy"]

    conn = sqlite3.connect(str(DIST_DIR / "legal_tender.sqlite"))
    try:
        eff_rows = conn.execute("SELECT COUNT(*) FROM v_legal_tender_effective").fetchone()[0]
    finally:
        conn.close()

    coin_regimes = _coin_regime_counts(DIST_DIR / "legal_tender.sqlite")
    coin_total = sum(coin_regimes.values()) or 1

    tier_specs = [
        ("primary_statute_verbatim", "Primary Statute (Verbatim)", "#1d6ff2"),
        ("monetary_treaty", "Monetary Treaty", "#059669"),
        ("central_bank_official", "Central Bank Official", "#475569"),
        ("secondary_compilation", "Secondary Compilation", "#d97706"),
    ]

    bar_x = 56
    bar_w = 392
    tier_bars_svg: list[str] = []
    y = 262
    for key, label, color in tier_specs:
        cnt = tiers[key]["count"]
        pct = tiers[key]["pct"]
        fill_w = max(4.0, round(bar_w * (cnt / total_rules), 1))
        tier_bars_svg.append(
            f'<text x="{bar_x}" y="{y}" font-size="12" font-weight="500" fill="#0f172a">{escape(label)}</text>'
            f'<text x="{bar_x + bar_w}" y="{y}" text-anchor="end" font-size="12" font-weight="500" fill="#334155" '
            f'style="font-variant-numeric:tabular-nums">{cnt:,} ({pct:.1f}%)</text>'
            f'<rect x="{bar_x}" y="{y + 8}" width="{bar_w}" height="10" rx="5" fill="#e2e8f0"/>'
            f'<rect x="{bar_x}" y="{y + 8}" width="{fill_w}" height="10" rx="5" fill="{color}"/>'
        )
        y += 44

    # Coin regime horizontal segmented bar
    seg_x = 512
    seg_w = 392
    seg_y = 266
    coin_specs = [
        ("capped", "Numeric Cap", "#1d6ff2"),
        ("unlimited", "Unlimited", "#059669"),
        ("delegated", "Delegated", "#64748b"),
    ]
    seg_svg: list[str] = []
    cur_x = float(seg_x)
    legend_x = seg_x
    for key, label, color in coin_specs:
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

    shifts = [
        ("AU", "2026-01-01", "Supermarkets &amp; fuel mandatory ≤ AUD 500", "In Force"),
        ("BG", "2026-01-01", "Euro adoption (BGN → EUR) · AML ≤ €5,112.92", "In Force"),
        ("SE", "2026-07-01", "Groceries &amp; pharmacies ≤ SEK 5,920 / 25 coins", "In Force"),
        ("EU", "2027-07-10", "EU AMLR 2024/1624 cash cap ≤ €10,000", "Enacted"),
    ]
    shift_svg: list[str] = []
    sy = 338
    for code, dt, desc, status in shifts:
        pill_bg = "#ecfdf5" if status == "In Force" else "#f1f5f9"
        pill_fg = "#047857" if status == "In Force" else "#475569"
        shift_svg.append(
            f'<rect x="512" y="{sy}" width="392" height="28" rx="6" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>'
            f'<text x="524" y="{sy + 18}" font-size="11" font-weight="600" fill="#0f172a" '
            f'font-family="ui-monospace,SFMono-Regular,Consolas,monospace">{code}</text>'
            f'<text x="550" y="{sy + 18}" font-size="11" fill="#64748b" '
            f'font-family="ui-monospace,SFMono-Regular,Consolas,monospace">{dt}</text>'
            f'<text x="628" y="{sy + 18}" font-size="10.5" fill="#334155">{desc}</text>'
            f'<rect x="845" y="{sy + 6}" width="51" height="16" rx="8" fill="{pill_bg}" stroke="#e2e8f0" stroke-width="0.8"/>'
            f'<text x="870.5" y="{sy + 17.5}" text-anchor="middle" font-size="9.5" font-weight="500" fill="{pill_fg}">{status}</text>'
        )
        sy += 34

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="530" viewBox="0 0 960 530" role="img" aria-labelledby="title desc">
  <title id="title">Global Legal Tender Limits v{escape(version)} Coverage and Provenance Overview</title>
  <desc id="desc">Summary of 259 jurisdictions, 155 ISO 4217 currencies, {total_rules:,} direct rules, {eff_rows:,} effective rows, {pol_cnt} cash and AML policies covering 100% of G20, four-tier provenance breakdown, coin limit regimes, and key 2026-2027 legislative milestones.</desc>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", Arial, sans-serif; }}
  </style>

  <!-- Canvas & Outer Frame -->
  <rect x="0" y="0" width="960" height="530" fill="#ffffff"/>
  <rect x="16" y="16" width="928" height="498" rx="12" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>

  <!-- Header -->
  <text x="40" y="54" font-size="22" font-weight="600" fill="#0f172a">Global Legal Tender Limits</text>
  <rect x="330" y="37" width="58" height="22" rx="11" fill="#eff6ff" stroke="#bfdbfe" stroke-width="1"/>
  <text x="359" y="52" text-anchor="middle" font-size="11.5" font-weight="500" fill="#1d6ff2">v{escape(version)}</text>
  <text x="40" y="76" font-size="12.5" fill="#475569">ISO 3166 × ISO 4217 statutory acceptance limits, monetary union inheritance &amp; retail cash / AML policies</text>
  <line x1="40" y1="92" x2="920" y2="92" stroke="#e2e8f0" stroke-width="1"/>

  <!-- 4 KPI Cards (full 1px borders, symmetric 8px radius) -->
  <g>
    <rect x="40" y="110" width="208" height="78" rx="8" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>
    <text x="56" y="144" font-size="26" font-weight="600" fill="#0f172a" style="font-variant-numeric:tabular-nums">{total_jur}</text>
    <text x="56" y="164" font-size="12" font-weight="500" fill="#334155">Jurisdictions Covered</text>
    <text x="56" y="179" font-size="10.5" fill="#64748b">249/249 ISO 3166-1 + 10 unions/subs</text>

    <rect x="264" y="110" width="208" height="78" rx="8" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>
    <text x="280" y="144" font-size="26" font-weight="600" fill="#0f172a" style="font-variant-numeric:tabular-nums">{cur_cov} / {cur_tot}</text>
    <text x="280" y="164" font-size="12" font-weight="500" fill="#334155">ISO 4217 Currencies</text>
    <text x="280" y="179" font-size="10.5" fill="#64748b">100% active circulating fiat (SIX 2026)</text>

    <rect x="488" y="110" width="208" height="78" rx="8" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>
    <text x="504" y="144" font-size="26" font-weight="600" fill="#0f172a" style="font-variant-numeric:tabular-nums">{total_rules:,}</text>
    <text x="504" y="164" font-size="12" font-weight="500" fill="#334155">Direct Statutory Rules</text>
    <text x="504" y="179" font-size="10.5" fill="#64748b">{eff_rows:,} effective rows via union inheritance</text>

    <rect x="712" y="110" width="208" height="78" rx="8" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1"/>
    <text x="728" y="144" font-size="26" font-weight="600" fill="#059669" style="font-variant-numeric:tabular-nums">{pol_cnt}</text>
    <text x="728" y="164" font-size="12" font-weight="500" fill="#334155">Cash &amp; AML Policies</text>
    <text x="728" y="179" font-size="10.5" fill="#64748b">100% G20 · 100% deep official URLs</text>
  </g>

  <!-- Left Panel: Evidence Tier Breakdown -->
  <rect x="40" y="206" width="424" height="266" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>
  <text x="56" y="232" font-size="14" font-weight="600" fill="#0f172a">Four-Tier Provenance Distribution</text>
  <line x1="56" y1="242" x2="448" y2="242" stroke="#f1f5f9" stroke-width="1"/>
  {''.join(tier_bars_svg)}
  <text x="56" y="454" font-size="11" fill="#475569" style="font-variant-numeric:tabular-nums">Gold Tier files: {ps["direct_files_gold_tier"]}/{ps["direct_files_total"]} · Deep URLs: {ps["deep_url_ratio_pct"]:.1f}% · Unverified caps: {ps["unverified_numeric_caps"]}</text>

  <!-- Right Panel: Coin Regimes & Key 2026-2027 Shifts -->
  <rect x="496" y="206" width="424" height="266" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>
  <text x="512" y="232" font-size="14" font-weight="600" fill="#0f172a">Circulating Coin Regimes &amp; 2026–2027 Shifts</text>
  <line x1="512" y1="242" x2="904" y2="242" stroke="#f1f5f9" stroke-width="1"/>
  <text x="512" y="258" font-size="11.5" font-weight="500" fill="#475569">Direct Currency Regimes ({coin_total} jurisdiction–currency pairs)</text>
  {''.join(seg_svg)}
  <text x="512" y="328" font-size="11.5" font-weight="500" fill="#475569">Selected 2026–2027 Legislative Milestones</text>
  {''.join(shift_svg)}

  <!-- Footer -->
  <line x1="40" y1="486" x2="920" y2="486" stroke="#e2e8f0" stroke-width="1"/>
  <text x="40" y="503" font-size="10.5" fill="#64748b">Published independently by 86HC Research (HC Business Limited, Hong Kong SAR · Wikidata Q141959265)</text>
  <text x="920" y="503" text-anchor="end" font-size="10.5" fill="#64748b">CC-BY-4.0 (Data) · MIT (Code) · Zero sponsorship</text>
</svg>
'''
    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text(svg, encoding="utf-8", newline="\n")
    print(f"Generated {OUT_SVG} ({OUT_SVG.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
