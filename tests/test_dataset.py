#!/usr/bin/env python3
"""Unit tests for global-legal-tender-limits v5.4 schema integrity, quality gates, and statutory scenarios."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "examples"))

from check_payment import check_payment  # noqa: E402

DB_PATH = ROOT / "dist" / "legal_tender.sqlite"

GENERIC_HOME_SEGMENTS = {
    "en", "en-us", "en-gb", "engl", "eng", "fr", "es", "ar", "de",
    "pt", "zh", "ru", "home", "index.html", "index.php", "default.aspx",
    "main", "web", "site", "english",
}
KNOWN_PORTAL_HOME_PATHS = {
    "/eng/main/main.do",
    "/wps/wcm/connect/en/tcmb+en",
}
QUOTE_SPAN_RE = re.compile(r'"([^"]+)"|\u201c([^\u201d]+)\u201d|\u300c([^\u300d]+)\u300d|\u00ab([^\u00bb]+)\u00bb')
CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")


def _is_shallow(url: str) -> bool:
    parsed = urlparse(url)
    path_lower = parsed.path.rstrip("/").lower()
    if path_lower in KNOWN_PORTAL_HOME_PATHS:
        return True
    stripped = path_lower.lstrip("/")
    if not stripped:
        if parsed.fragment and re.match(r"^/[a-z0-9_-]+/[a-z0-9_-]+/\d+", parsed.fragment, re.I):
            return False
        return True
    parts = stripped.split("/")
    if len(parts) == 1 and parts[0] in GENERIC_HOME_SEGMENTS:
        if parsed.query and re.search(r"(?:^|&)(?:docid|id|lawid|actid|articleid|norma|material)=", parsed.query, re.I):
            return False
        return True
    return False


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class TestDatasetIntegrity(unittest.TestCase):
    def test_validate_script_passes(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "validate.py")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

    def test_sqlite_foreign_keys_and_coverage(self) -> None:
        conn = sqlite3.connect(str(DB_PATH))
        try:
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM countries").fetchone()[0], 259)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM currencies").fetchone()[0], 155)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM rule_inheritance").fetchone()[0], 105)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM cash_acceptance_policies").fetchone()[0], 46)
            cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
            self.assertEqual(cov["summary"]["total_jurisdictions"], 259)
            self.assertEqual(cov["summary"]["pending_research"], 0)
            self.assertEqual(cov["summary"]["covered_by_subdivisions"], 1)
            self.assertEqual(cov["summary"]["no_universal_currency"], 1)
            self.assertEqual(cov["summary"]["currencies_total"], 155)
            self.assertEqual(cov["summary"]["currencies_covered"], 155)
            self.assertEqual(cov["summary"]["covered_total"], 258)
            gb_row = next(r for r in cov["jurisdictions"] if r["jurisdiction_code"] == "GB")
            aq_row = next(r for r in cov["jurisdictions"] if r["jurisdiction_code"] == "AQ")
            self.assertEqual(gb_row["coverage_status"], "covered_by_subdivisions")
            self.assertEqual(aq_row["coverage_status"], "no_universal_currency")
            self.assertEqual(len(list((ROOT / "data" / "rules").glob("*.json"))), 158)
        finally:
            conn.close()


class TestStatutoryScenarios(unittest.TestCase):
    def test_uk_banknote_divergence(self) -> None:
        eng = check_payment("GB-ENG", "GBP", [("banknote", 20, 1)], DB_PATH)
        self.assertTrue(eng["valid"])
        self.assertEqual(eng["rule_origin"], "direct")
        self.assertIsNone(eng["inherited_from_code"])
        self.assertTrue(check_payment("GB-WLS", "GBP", [("banknote", 20, 1)], DB_PATH)["valid"])
        sct = check_payment("GB-SCT", "GBP", [("banknote", 20, 1)], DB_PATH)
        nir = check_payment("GB-NIR", "GBP", [("banknote", 20, 1)], DB_PATH)
        self.assertFalse(sct["valid"])
        self.assertEqual(sct["violations"][0]["code"], "NOT_LEGAL_TENDER")
        self.assertFalse(nir["valid"])
        self.assertEqual(nir["violations"][0]["code"], "NOT_LEGAL_TENDER")

    def test_uk_bronze_coin_combined_cap(self) -> None:
        self.assertFalse(check_payment("GB-ENG", "GBP", [("coin", 0.01, 15), ("coin", 0.02, 3)], DB_PATH)["valid"])
        self.assertTrue(check_payment("GB-ENG", "GBP", [("coin", 0.01, 10), ("coin", 0.02, 5)], DB_PATH)["valid"])

    def test_eurozone_inheritance_de_and_bg(self) -> None:
        res_de_bad = check_payment("DE", "EUR", [("coin", 1, 30), ("coin", 2, 21)], DB_PATH)
        self.assertFalse(res_de_bad["valid"])
        self.assertEqual(res_de_bad["rule_origin"], "inherited")
        self.assertEqual(res_de_bad["inherited_from_code"], "EU")
        self.assertEqual(res_de_bad["violations"][0]["code"], "EXCEEDS_GROUP_COUNT")
        self.assertEqual(res_de_bad["violations"][0]["actual"], "51")
        self.assertEqual(res_de_bad["violations"][0]["limit"], "50")
        self.assertTrue(check_payment("DE", "EUR", [("coin", 1, 30), ("coin", 2, 20)], DB_PATH)["valid"])
        self.assertTrue(check_payment("BG", "EUR", [("banknote", 50, 1)], DB_PATH)["valid"])
        self.assertFalse(check_payment("BG", "EUR", [("coin", 0.5, 51)], DB_PATH)["valid"])

    def test_japan_per_denomination_coin_cap(self) -> None:
        self.assertTrue(check_payment("JP", "JPY", [("coin", 100, 20), ("coin", 500, 20)], DB_PATH)["valid"])
        bad = check_payment("JP", "JPY", [("coin", 100, 21)], DB_PATH)
        self.assertFalse(bad["valid"])
        self.assertEqual(bad["violations"][0]["code"], "EXCEEDS_PER_DENOMINATION_COUNT")
        self.assertEqual(bad["violations"][0]["actual"], "21")
        self.assertEqual(bad["violations"][0]["limit"], "20")

    def test_hong_kong_sub_dollar_decimal_precision(self) -> None:
        self.assertFalse(check_payment("HK", "HKD", [("coin", 0.1, 5), ("coin", 0.2, 5), ("coin", 0.5, 2)], DB_PATH)["valid"])
        self.assertTrue(check_payment("HK", "HKD", [("coin", 0.1, 5), ("coin", 0.2, 5), ("coin", 0.5, 1)], DB_PATH)["valid"])

    def test_kuwait_small_banknote_and_coin_caps(self) -> None:
        self.assertFalse(check_payment("KW", "KWD", [("banknote", 0.5, 41)], DB_PATH)["valid"])
        self.assertTrue(check_payment("KW", "KWD", [("banknote", 0.5, 40)], DB_PATH)["valid"])
        self.assertFalse(check_payment("KW", "KWD", [("coin", 0.1, 21)], DB_PATH)["valid"])

    def test_retired_banknotes_ca_and_dk(self) -> None:
        self.assertFalse(check_payment("CA", "CAD", [("banknote", 1, 1)], DB_PATH)["valid"])
        self.assertFalse(check_payment("DK", "DKK", [("banknote", 1000, 1)], DB_PATH)["valid"])

    def test_union_inheritance_xcg_xcd_xof(self) -> None:
        cw = check_payment("CW", "XCG", [("coin", 5, 11)], DB_PATH)
        self.assertFalse(cw["valid"])
        self.assertEqual(cw["inherited_from_code"], "XU-XCG")
        gd = check_payment("GD", "XCD", [("coin", 0.25, 21)], DB_PATH)
        self.assertFalse(gd["valid"])
        self.assertEqual(gd["inherited_from_code"], "XU-XCD")
        sn = check_payment("SN", "XOF", [("coin", 500, 100)], DB_PATH)
        self.assertTrue(sn["valid"])
        self.assertEqual(sn["inherited_from_code"], "XU-XOF")

    def test_ph_cz_ma_statutory_caps(self) -> None:
        self.assertFalse(check_payment("PH", "PHP", [("coin", 20, 101)], DB_PATH)["valid"])
        self.assertFalse(check_payment("CZ", "CZK", [("coin", 1, 51)], DB_PATH)["valid"])
        self.assertFalse(check_payment("MA", "MAD", [("coin", 1, 51)], DB_PATH)["valid"])

    def test_v4_global_explicit_and_delegated_scenarios(self) -> None:
        # Bhutan: BTN 20-coin cap + inherited INR
        self.assertFalse(check_payment("BT", "BTN", [("coin", 1, 21)], DB_PATH)["valid"])
        bt_inr = check_payment("BT", "INR", [("banknote", 500, 1)], DB_PATH)
        self.assertTrue(bt_inr["valid"])
        self.assertEqual(bt_inr["inherited_from_code"], "IN")

        # Gibraltar: £1 coin capped at £10
        self.assertFalse(check_payment("GI", "GIP", [("coin", 1, 11)], DB_PATH)["valid"])
        # Tonga: <= T$1 capped at 50x; T$2 coin unlimited
        self.assertFalse(check_payment("TO", "TOP", [("coin", 1, 51)], DB_PATH)["valid"])
        self.assertTrue(check_payment("TO", "TOP", [("coin", 2, 100)], DB_PATH)["valid"])
        # Rwanda, Mauritius (<Rs5=50x, >=Rs5=100x), Botswana, Lesotho (20 maloti cap in v5.2 + inherited ZAR), Eswatini, Libya
        self.assertFalse(check_payment("RW", "RWF", [("coin", 100, 101)], DB_PATH)["valid"])
        self.assertFalse(check_payment("MU", "MUR", [("coin", 1, 51)], DB_PATH)["valid"])
        self.assertTrue(check_payment("MU", "MUR", [("coin", 10, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("MU", "MUR", [("coin", 10, 101)], DB_PATH)["valid"])
        self.assertFalse(check_payment("BW", "BWP", [("coin", 5, 21)], DB_PATH)["valid"])
        ls_bad = check_payment("LS", "LSL", [("coin", 5, 5)], DB_PATH)
        self.assertFalse(ls_bad["valid"])
        self.assertEqual(ls_bad["violations"][0]["code"], "EXCEEDS_GROUP_AMOUNT")
        self.assertEqual(ls_bad["violations"][0]["limit"], "20")
        self.assertTrue(check_payment("LS", "LSL", [("coin", 5, 4)], DB_PATH)["valid"])
        self.assertEqual(check_payment("LS", "ZAR", [("banknote", 100, 1)], DB_PATH)["inherited_from_code"], "ZA")
        self.assertFalse(check_payment("SZ", "SZL", [("coin", 5, 3)], DB_PATH)["valid"])
        self.assertFalse(check_payment("LY", "LYD", [("coin", 0.5, 51)], DB_PATH)["valid"])
        # Caribbean & Americas: BB (Act 2020-30 s. 35(4)(b) delegated), JM, TT, PA (coins + inherited USD notes)
        bb_coin = check_payment("BB", "BBD", [("coin", 1, 11)], DB_PATH)
        self.assertTrue(bb_coin["valid"])
        self.assertEqual(bb_coin["warnings"][0]["code"], "DELEGATED_STATUTORY_LIMIT")
        self.assertFalse(check_payment("JM", "JMD", [("coin", 1, 51)], DB_PATH)["valid"])
        self.assertFalse(check_payment("TT", "TTD", [("coin", 0.01, 1)], DB_PATH)["valid"])
        self.assertFalse(check_payment("TT", "TTD", [("coin", 1, 501)], DB_PATH)["valid"])
        self.assertTrue(check_payment("PA", "PAB", [("coin", 1, 10)], DB_PATH)["valid"])
        pa_usd = check_payment("PA", "USD", [("banknote", 20, 1)], DB_PATH)
        self.assertTrue(pa_usd["valid"])
        self.assertEqual(pa_usd["inherited_from_code"], "US")
        # Nigeria: banknotes unlimited, coins delegated_to_authority -> valid with warning
        ng_res = check_payment("NG", "NGN", [("banknote", 1000, 1), ("coin", 1, 5)], DB_PATH)
        self.assertTrue(ng_res["valid"])
        self.assertEqual(len(ng_res["warnings"]), 1)
        self.assertEqual(ng_res["warnings"][0]["code"], "DELEGATED_STATUTORY_LIMIT")

    def test_provenance_anti_inflation_and_gold_tier(self) -> None:
        cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
        self.assertEqual(cov["schema_version"], "1.0.0")
        ps = cov["provenance_summary"]
        self.assertGreaterEqual(ps["direct_files_gold_tier"], 92)
        self.assertEqual(ps["unverified_numeric_caps"], 0)
        self.assertEqual(ps["cash_policies_deep_url_ratio_pct"], 100.0)
        self.assertEqual(ps["direct_files_total"], 158)

        banned_gold = {
            "lawphil.net", "elischolar.library.yale.edu", "suseso.gob.cl",
            "lac.org.na", "decree.om", "rwandalii.org", "tile.loc.gov",
        }
        for rf in sorted((ROOT / "data" / "rules").glob("*.json")):
            rows = json.loads(rf.read_text(encoding="utf-8"))
            for row in rows:
                url = row["source_url"]
                host = (urlparse(url).hostname or "").lower()
                bare_host = host[4:] if host.startswith("www.") else host
                self.assertNotIn("wikipedia.org", host, f"Wikipedia URL in {rf.name}")
                self.assertFalse(host.endswith(".r2.dev"), f"Anonymous r2.dev host in {rf.name}")
                self.assertNotIn(host, {"example.com", "example.org", "localhost", "127.0.0.1"})
                self.assertFalse(host in {"un.org", "www.un.org"} and urlparse(url).path.strip("/") == "")
                if row["verification_tier"] in {"primary_statute_verbatim", "monetary_treaty"}:
                    self.assertFalse(_is_shallow(url), f"Shallow URL in Gold Tier {rf.name}: {url}")
                    self.assertNotIn(bare_host, banned_gold, f"Banned mirror {host} in Gold Tier {rf.name}")
                    self.assertNotIn("/faqs.aspx", url.lower(), f"FAQ page in Gold Tier {rf.name}: {url}")
                    self.assertIsNotNone(row["effective_date"], f"Missing effective_date in Gold Tier {rf.name}")
                    excerpt = (row["legal_excerpt"] or "").strip()
                    spans = [next(g for g in m.groups() if g is not None).strip() for m in QUOTE_SPAN_RE.finditer(excerpt)]
                    self.assertTrue(spans, f"Missing paired verbatim quote in Gold Tier {rf.name}")
                    longest = max(spans, key=len)
                    min_len = 12 if CJK_RE.search(longest) else 30
                    self.assertGreaterEqual(len(longest), min_len, f"Short inner quote ({len(longest)}) in Gold Tier {rf.name}")

    def test_sha256sums_manifest_valid(self) -> None:
        sha_file = ROOT / "dist" / "SHA256SUMS.txt"
        self.assertTrue(sha_file.exists())
        lines = [ln.strip() for ln in sha_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(lines), 6)
        for line in lines:
            expected_hex, filename = line.split("  ", 1)
            target = ROOT / "dist" / filename
            self.assertTrue(target.exists(), f"Missing artifact listed in SHA256SUMS.txt: {filename}")
            self.assertEqual(_sha256(target), expected_hex, f"SHA-256 mismatch for {filename}")

    def test_institutional_citation_and_zenodo_metadata(self) -> None:
        expected_author = "HC BUSINESS LIMITED (86HC Research)"
        cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.0.0", cff)
        self.assertIn(expected_author, cff)
        self.assertIn("CC-BY-4.0", cff)
        self.assertIn("MIT", cff)
        zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
        self.assertEqual(zenodo["version"], "1.0.0")
        self.assertEqual(zenodo["creators"][0]["name"], expected_author)
        self.assertEqual(zenodo["creators"][0]["affiliation"], "Hong Kong SAR, China")
        dp = json.loads((ROOT / "datapackage.json").read_text(encoding="utf-8"))
        self.assertEqual(dp["version"], "1.0.0")
        self.assertEqual(dp["contributors"][0]["title"], expected_author)
        self.assertTrue((ROOT / "METHODOLOGY.md").exists())
        self.assertIn(expected_author, (ROOT / "METHODOLOGY.md").read_text(encoding="utf-8"))

    def test_check_payment_still_works_with_v41_views(self) -> None:
        de_bad = check_payment("DE", "EUR", [("coin", 1, 30), ("coin", 2, 21)], DB_PATH)
        self.assertFalse(de_bad["valid"])
        self.assertEqual(de_bad["violations"][0]["code"], "EXCEEDS_GROUP_COUNT")
        gb_ok = check_payment("GB-ENG", "GBP", [("banknote", 20, 1)], DB_PATH)
        self.assertTrue(gb_ok["valid"])
        ng_warn = check_payment("NG", "NGN", [("banknote", 1000, 1), ("coin", 1, 5)], DB_PATH)
        self.assertTrue(ng_warn["valid"])
        self.assertEqual(ng_warn["warnings"][0]["code"], "DELEGATED_STATUTORY_LIMIT")

    def test_v5_zero_unverified_numeric_caps(self) -> None:
        for rf in sorted((ROOT / "data" / "rules").glob("*.json")):
            for row in json.loads(rf.read_text(encoding="utf-8")):
                if row["limit_type"] in {"max_amount", "max_count", "not_legal_tender"}:
                    self.assertNotEqual(
                        row["verification_tier"],
                        "secondary_compilation",
                        f"Unverified cap/nlt in {rf.name}: {row['denomination_label']}",
                    )

    def test_v5_flagship_statutory_bug_regressions(self) -> None:
        sa_bad = check_payment("SA", "SAR", [("coin", 0.5, 21)], DB_PATH)
        self.assertFalse(sa_bad["valid"])
        self.assertTrue(check_payment("SA", "SAR", [("coin", 0.5, 20)], DB_PATH)["valid"])
        self.assertTrue(check_payment("SA", "SAR", [("coin", 1, 50)], DB_PATH)["valid"])
        self.assertFalse(check_payment("BS", "BSD", [("coin", 0.25, 21)], DB_PATH)["valid"])
        self.assertTrue(check_payment("BS", "BSD", [("coin", 0.25, 20)], DB_PATH)["valid"])
        self.assertTrue(check_payment("BS", "BSD", [("banknote", 0.5, 1), ("banknote", 3, 1)], DB_PATH)["valid"])
        self.assertFalse(check_payment("BS", "BSD", [("coin", 0.15, 34)], DB_PATH)["valid"])
        self.assertTrue(check_payment("BS", "BSD", [("coin", 1, 1)], DB_PATH)["valid"])
        self.assertFalse(check_payment("BS", "BSD", [("coin", 0.01, 1)], DB_PATH)["valid"])
        dk_rows = json.loads((ROOT / "data" / "rules" / "dk.json").read_text(encoding="utf-8"))
        dk_1000 = next(r for r in dk_rows if r["instrument_type"] == "banknote" and r["denomination"] == 1000)
        self.assertEqual(dk_1000["effective_date"], "2025-05-31")
        self.assertEqual(dk_1000["circulation_status"], "demonetized")
        dk_50 = next(r for r in dk_rows if r["instrument_type"] == "banknote" and r["denomination"] == 50)
        self.assertEqual(dk_50["source_url"], "https://www.retsinformation.dk/eli/lta/1936/116")
        self.assertEqual(dk_50["effective_date"], "1936-05-01")
        dk_coin = next(r for r in dk_rows if r["instrument_type"] == "coin")
        self.assertIn("femogtyve", dk_coin["legal_excerpt"])
        au_rows = json.loads((ROOT / "data" / "rules" / "au.json").read_text(encoding="utf-8"))
        au_5c = next(r for r in au_rows if r["instrument_type"] == "coin" and r["denomination"] == 0.05)
        au_1c = next(r for r in au_rows if r["instrument_type"] == "coin" and r["denomination"] == 0.01)
        self.assertIn("s. 16(1)(a)", au_5c["legal_basis"])
        self.assertIn("s. 16(1)(b)", au_1c["legal_basis"])
        nz_rows = json.loads((ROOT / "data" / "rules" / "nz.json").read_text(encoding="utf-8"))
        self.assertIn("s. 152(1)", nz_rows[0]["legal_basis"])
        sg_rows = json.loads((ROOT / "data" / "rules" / "sg.json").read_text(encoding="utf-8"))
        self.assertIn("s. 13(2)", sg_rows[0]["legal_basis"])
        kw_rows = json.loads((ROOT / "data" / "rules" / "kw.json").read_text(encoding="utf-8"))
        kw_half = next(r for r in kw_rows if r["instrument_type"] == "banknote" and r["denomination"] == 0.5)
        self.assertIn("Article 6(3)", kw_half["legal_basis"])
        bd_rows = json.loads((ROOT / "data" / "rules" / "bd.json").read_text(encoding="utf-8"))
        bd_coin = next(r for r in bd_rows if r["instrument_type"] == "coin" and r["denomination"] == 0.5)
        self.assertIn("Coinage Order, 1972", bd_coin["legal_basis"])
        self.assertTrue(bd_coin["source_url"].startswith("https://"))
        in_rows = json.loads((ROOT / "data" / "rules" / "in.json").read_text(encoding="utf-8"))
        in_500 = next(r for r in in_rows if r["instrument_type"] == "banknote" and r["denomination"] == 500)
        self.assertEqual(in_500["effective_date"], "1935-04-01")

    def test_v5_cash_policies_norway_netherlands_belgium_and_deep_urls(self) -> None:
        policies = {
            r["jurisdiction_code"]: r
            for r in json.loads((ROOT / "data" / "cash_acceptance_policies.json").read_text(encoding="utf-8"))
        }
        self.assertGreaterEqual(len(policies), 41)
        for code, row in policies.items():
            self.assertFalse(_is_shallow(row["source_url"]), f"Shallow cash policy URL for {code}: {row['source_url']}")
        self.assertEqual(policies["BE"]["effective_date"], "2017-10-16")
        self.assertEqual(policies["NL"]["aml_cash_limit_amount"], 3000)
        self.assertEqual(policies["NL"]["effective_date"], "2026-01-01")
        self.assertEqual(policies["NO"]["retail_cash_mandatory_cap_amount"], 20000)
        self.assertEqual(policies["NO"]["aml_cash_limit_amount"], 40000)
        self.assertEqual(policies["QA"]["effective_date"], "2022-07-03")

    def test_v5_circulation_status_and_check_payment_warnings(self) -> None:
        us_old = check_payment("US", "USD", [("banknote", 10000, 1)], DB_PATH)
        self.assertTrue(us_old["valid"])
        self.assertEqual(us_old["warnings"][0]["code"], "WITHDRAWN_STILL_LEGAL_TENDER")
        us_strict = check_payment("US", "USD", [("banknote", 10000, 1)], DB_PATH, circulating_only=True)
        self.assertFalse(us_strict["valid"])
        self.assertEqual(us_strict["violations"][0]["code"], "WITHDRAWN_NOT_CIRCULATING")
        in_2k = check_payment("IN", "INR", [("banknote", 2000, 1)], DB_PATH)
        self.assertTrue(in_2k["valid"])
        self.assertEqual(in_2k["warnings"][0]["code"], "WITHDRAWN_STILL_LEGAL_TENDER")
        gb_rows = json.loads((ROOT / "data" / "rules" / "gb.json").read_text(encoding="utf-8"))
        sct_5 = next(r for r in gb_rows if r["jurisdiction_code"] == "GB-SCT" and r["instrument_type"] == "banknote")
        self.assertEqual(sct_5["circulation_status"], "circulating")
        self.assertEqual(sct_5["limit_type"], "not_legal_tender")

    def test_v5_gold_tier_row_granularity_and_no_mirrors(self) -> None:
        banned = {
            "lawphil.net", "elischolar.library.yale.edu", "suseso.gob.cl",
            "lac.org.na", "decree.om", "rwandalii.org", "tile.loc.gov",
        }
        for rf in sorted((ROOT / "data" / "rules").glob("*.json")):
            rows = json.loads(rf.read_text(encoding="utf-8"))
            act_exc, nlt_exc = set(), set()
            for row in rows:
                if row["verification_tier"] not in {"primary_statute_verbatim", "monetary_treaty"}:
                    continue
                host = (urlparse(row["source_url"]).hostname or "").lower()
                bare_host = host[4:] if host.startswith("www.") else host
                self.assertNotIn(bare_host, banned, f"Banned mirror {host} in {rf.name}")
                self.assertNotIn("safe.gov.cn/heilongjiang", row["source_url"].lower())
                if row["jurisdiction_code"] != "KR":
                    self.assertNotEqual(host, "world.moleg.go.kr")
                exc = (row["legal_excerpt"] or "").strip()
                if row["limit_type"] == "not_legal_tender" or row["circulation_status"] == "demonetized":
                    nlt_exc.add(exc)
                else:
                    act_exc.add(exc)
            self.assertFalse(act_exc & nlt_exc, f"Shared excerpt between active & nlt in {rf.name}")

    def test_v51_wave1_primary_statute_regressions(self) -> None:
        # Bermuda: <$1 = $5, >=$1 = $100
        self.assertFalse(check_payment("BM", "BMD", [("coin", 0.25, 21)], DB_PATH)["valid"])
        self.assertTrue(check_payment("BM", "BMD", [("coin", 0.25, 20)], DB_PATH)["valid"])
        self.assertFalse(check_payment("BM", "BMD", [("coin", 1, 101)], DB_PATH)["valid"])
        self.assertTrue(check_payment("BM", "BMD", [("coin", 1, 100)], DB_PATH)["valid"])
        # Belize: <=50c = $25, >50c..$100 = $100
        self.assertFalse(check_payment("BZ", "BZD", [("coin", 0.5, 51)], DB_PATH)["valid"])
        self.assertFalse(check_payment("BZ", "BZD", [("coin", 1, 101)], DB_PATH)["valid"])
        # Namibia: 50x per denom
        self.assertFalse(check_payment("NA", "NAD", [("coin", 1, 51)], DB_PATH)["valid"])
        self.assertTrue(check_payment("NA", "NAD", [("coin", 1, 50)], DB_PATH)["valid"])
        # Falkland Islands: <=10p = £5, 20p-50p = £10, >=£1 unlimited
        self.assertFalse(check_payment("FK", "FKP", [("coin", 0.1, 51)], DB_PATH)["valid"])
        self.assertTrue(check_payment("FK", "FKP", [("coin", 0.01, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("FK", "FKP", [("coin", 0.5, 21)], DB_PATH)["valid"])
        self.assertTrue(check_payment("FK", "FKP", [("coin", 1, 100)], DB_PATH)["valid"])
        # Saint Helena: 1p/2p = 20p, 20p/50p = £10, £1 = delegated
        self.assertFalse(check_payment("SH", "SHP", [("coin", 0.01, 21)], DB_PATH)["valid"])
        self.assertFalse(check_payment("SH", "SHP", [("coin", 0.5, 21)], DB_PATH)["valid"])
        sh_1 = check_payment("SH", "SHP", [("coin", 1, 5)], DB_PATH)
        self.assertTrue(sh_1["valid"])
        self.assertEqual(sh_1["warnings"][0]["code"], "DELEGATED_STATUTORY_LIMIT")
        # Jersey (ISO 4217 GBP): 12-sided £1 coin unlimited under R&O.28/2017 Art. 2(1), £2 unlimited, 20p/50p capped at £10
        self.assertFalse(check_payment("JE", "GBP", [("coin", 0.5, 21)], DB_PATH)["valid"])
        self.assertTrue(check_payment("JE", "GBP", [("coin", 1, 100)], DB_PATH)["valid"])
        self.assertTrue(check_payment("JE", "GBP", [("coin", 2, 100)], DB_PATH)["valid"])
        # Zimbabwe: <=5c = 2 ZWG, >5c = 20 ZWG
        self.assertFalse(check_payment("ZW", "ZWG", [("coin", 0.05, 41)], DB_PATH)["valid"])
        self.assertFalse(check_payment("ZW", "ZWG", [("coin", 1, 21)], DB_PATH)["valid"])
        self.assertTrue(check_payment("ZW", "ZWG", [("coin", 1, 20)], DB_PATH)["valid"])
        # Seychelles: 20x per denom
        self.assertFalse(check_payment("SC", "SCR", [("coin", 1, 21)], DB_PATH)["valid"])
        self.assertTrue(check_payment("SC", "SCR", [("coin", 1, 20)], DB_PATH)["valid"])
        # Fiji: <=$1 = 50x, $2 unlimited
        self.assertFalse(check_payment("FJ", "FJD", [("coin", 1, 51)], DB_PATH)["valid"])
        self.assertTrue(check_payment("FJ", "FJD", [("coin", 2, 100)], DB_PATH)["valid"])
        # Zambia & Jordan: coins unlimited with zero warnings
        zm_res = check_payment("ZM", "ZMW", [("coin", 1, 50)], DB_PATH)
        self.assertTrue(zm_res["valid"])
        self.assertEqual(zm_res["warnings"], [])
        jo_res = check_payment("JO", "JOD", [("coin", 0.5, 50)], DB_PATH)
        self.assertTrue(jo_res["valid"])
        self.assertEqual(jo_res["warnings"], [])
        # WAEMU XU-XOF inherited by SN as monetary_treaty
        sn_rows = json.loads((ROOT / "data" / "rules" / "xu_xof.json").read_text(encoding="utf-8"))
        self.assertTrue(all(r["verification_tier"] == "monetary_treaty" for r in sn_rows))
        # CZ cites Section 5(2)(c); HU coins cite Article 23(4) (corrected from Article 27 in v5.5.0)
        cz_coin = next(r for r in json.loads((ROOT / "data" / "rules" / "cz.json").read_text(encoding="utf-8")) if r["instrument_type"] == "coin")
        self.assertIn("Section 5(2)(c)", cz_coin["legal_basis"])
        hu_coin = next(r for r in json.loads((ROOT / "data" / "rules" / "hu.json").read_text(encoding="utf-8")) if r["instrument_type"] == "coin")
        self.assertIn("Article 23(4)", hu_coin["legal_basis"])

    def test_v52_views_and_json_parity(self) -> None:
        conn = sqlite3.connect(str(DB_PATH))
        try:
            conn.row_factory = sqlite3.Row
            cov_map = {
                r["jurisdiction_code"]: dict(r)
                for r in conn.execute("SELECT * FROM v_jurisdiction_coverage").fetchall()
            }
            for code in ("HT", "PA", "SV", "LS", "SZ", "GB"):
                self.assertEqual(
                    cov_map[code]["highest_verification_tier"],
                    "primary_statute_verbatim",
                    f"Expected MAX highest_verification_tier for {code}",
                )
            self.assertIn("direct_verification_tier", cov_map["HT"])
            self.assertIsNone(cov_map["GB"]["direct_verification_tier"])

            direct_rows = conn.execute(
                "SELECT * FROM v_legal_tender_effective WHERE rule_origin = 'direct' LIMIT 10"
            ).fetchall()
            for r in direct_rows:
                self.assertIsNone(r["inherited_from_code"])
                self.assertIsNone(r["inheritance_basis"])
                self.assertIsNone(r["inheritance_source_url"])
                self.assertIsNotNone(r["currency_minor_unit"])

            inh_rows = conn.execute(
                "SELECT * FROM v_legal_tender_effective WHERE rule_origin = 'inherited' LIMIT 10"
            ).fetchall()
            for r in inh_rows:
                self.assertIsNotNone(r["inherited_from_code"])
                self.assertIsNotNone(r["inheritance_source_url"])
                self.assertIsNotNone(r["currency_minor_unit"])

            eff_count_sql = conn.execute("SELECT COUNT(*) FROM v_legal_tender_effective").fetchone()[0]
        finally:
            conn.close()

        full_json = json.loads((ROOT / "dist" / "legal_tender_full.json").read_text(encoding="utf-8"))
        self.assertIn("v_legal_tender_effective", full_json)
        self.assertEqual(len(full_json["v_legal_tender_effective"]), full_json["counts"]["effective_rule_rows"])
        self.assertEqual(eff_count_sql, full_json["counts"]["effective_rule_rows"])

        for csv_name, expected_rows in (
            ("legal_tender_full.csv", full_json["counts"]["legal_tender_rules"]),
            ("legal_tender_effective.csv", full_json["counts"]["effective_rule_rows"]),
            ("cash_acceptance_policies.csv", full_json["counts"]["cash_acceptance_policies"]),
        ):
            csv_path = ROOT / "dist" / csv_name
            raw = csv_path.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), f"Unexpected UTF-8 BOM in {csv_name}")
            with csv_path.open("r", encoding="utf-8", newline="") as fh:
                reader = list(csv.reader(fh))
            self.assertEqual(len(reader) - 1, expected_rows)

    def test_v52_frictionless_datapackage_and_dual_license(self) -> None:
        dp = json.loads((ROOT / "datapackage.json").read_text(encoding="utf-8"))
        self.assertEqual(dp["profile"], "data-package")
        rule_res_count = 0
        for res in dp["resources"]:
            self.assertIn("hash", res, f"Missing hash on resource {res['name']}")
            self.assertTrue(res["hash"].startswith("sha256:"))
            target = ROOT / res["path"]
            self.assertTrue(target.exists(), f"Missing path {res['path']}")
            self.assertEqual(f"sha256:{_sha256(target)}", res["hash"], f"Hash mismatch on {res['name']}")
            if res["format"] == "json" and "schema" in res:
                self.fail(f"JSON resource {res['name']} must use 'jsonSchema', not Frictionless Table Schema 'schema'")
            if res["format"] == "csv":
                self.assertIn("fields", res.get("schema", {}))
            if res["path"].startswith("data/rules/"):
                rule_res_count += 1
        self.assertEqual(rule_res_count, 158)

        for fname in ("LICENSE", "LICENSE-CODE", "LICENSE-DATA", "CODE_OF_CONDUCT.md", "SECURITY.md", ".github/PULL_REQUEST_TEMPLATE.md"):
            self.assertTrue((ROOT / fname).exists(), f"Missing governance file {fname}")

        zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
        rel_ids = zenodo.get("related_identifiers", [])
        self.assertFalse(any(x.get("relation") == "isCompiledBy" for x in rel_ids))
        self.assertFalse(any(x.get("relation") == "isSupplementTo" and "github.com" in x.get("identifier", "") for x in rel_ids))

        cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("CC-BY-4.0", cff)
        self.assertIn("MIT", cff)

    def test_v52_statutory_fixes(self) -> None:
        # JE £1 unlimited
        self.assertTrue(check_payment("JE", "GBP", [("coin", 1, 100)], DB_PATH)["valid"])
        je_rows = json.loads((ROOT / "data" / "rules" / "je.json").read_text(encoding="utf-8"))
        je_1 = next(r for r in je_rows if r["instrument_type"] == "coin" and r["denomination"] == 1)
        self.assertEqual(je_1["limit_type"], "unlimited")
        self.assertEqual(je_1["source_url"], "https://www.jerseylaw.je/laws/current/ro_28_2017")
        je_note = next(r for r in je_rows if r["instrument_type"] == "banknote")
        self.assertEqual(je_note["source_url"], "https://www.jerseylaw.je/laws/current/l_17_1959")

        # IN cross-instrument ₹1 banknote + ₹10 coin > ₹1,000 fails
        in_bad = check_payment("IN", "INR", [("banknote", 1, 100), ("coin", 10, 91)], DB_PATH)
        self.assertFalse(in_bad["valid"])
        self.assertEqual(in_bad["violations"][0]["code"], "EXCEEDS_GROUP_AMOUNT")
        self.assertTrue(check_payment("IN", "INR", [("banknote", 1, 100), ("coin", 10, 90)], DB_PATH)["valid"])

        # LS 20 LSL cap
        self.assertFalse(check_payment("LS", "LSL", [("coin", 5, 5)], DB_PATH)["valid"])
        self.assertTrue(check_payment("LS", "LSL", [("coin", 5, 4)], DB_PATH)["valid"])

        # KY s. 28(2): 1¢ capped at 0.5 KYD; 5¢–25¢ combined 250 KYD
        self.assertFalse(check_payment("KY", "KYD", [("coin", 0.01, 51)], DB_PATH)["valid"])
        self.assertTrue(check_payment("KY", "KYD", [("coin", 0.01, 50)], DB_PATH)["valid"])
        self.assertFalse(check_payment("KY", "KYD", [("coin", 0.25, 1001)], DB_PATH)["valid"])
        self.assertTrue(check_payment("KY", "KYD", [("coin", 0.25, 1000)], DB_PATH)["valid"])

        # AE 2025 law Art. 54
        ae_rows = json.loads((ROOT / "data" / "rules" / "ae.json").read_text(encoding="utf-8"))
        self.assertIn("6 of 2025", ae_rows[0]["legal_basis"])
        self.assertIn("Article 54", ae_rows[0]["legal_basis"])
        self.assertEqual(ae_rows[0]["effective_date"], "2025-09-16")

        # NZ s. 153(1) (no bogus "$100" ($10+))
        nz_coin = next(r for r in json.loads((ROOT / "data" / "rules" / "nz.json").read_text(encoding="utf-8")) if r["instrument_type"] == "coin")
        self.assertIn("s. 153(1)", nz_coin["legal_basis"])
        self.assertNotIn('"$100" ($10+)', nz_coin["legal_excerpt"])

        # CA SOR/2019-146 (no SOR/2020-258 in legal_basis/legal_excerpt)
        ca_rows = json.loads((ROOT / "data" / "rules" / "ca.json").read_text(encoding="utf-8"))
        ca_text = (ROOT / "data" / "rules" / "ca.json").read_text(encoding="utf-8")
        self.assertIn("SOR/2019-146", ca_text)
        self.assertTrue(all("SOR/2020-258" not in r["legal_basis"] and "SOR/2020-258" not in (r["legal_excerpt"] or "") for r in ca_rows))
        self.assertIn("(a) one dollar; (b) two dollars; (c) twenty-five dollars; (d) five hundred dollars; and (e) one thousand dollars", ca_text)

        # SV withdrawn_still_legal_tender, ZW 2024-04-05, WS unlimited, UG max_amount 1,000 UGX (upgraded in Batch 4), TZ s. 28(1)
        sv_rows = json.loads((ROOT / "data" / "rules" / "sv.json").read_text(encoding="utf-8"))
        self.assertTrue(all(r["circulation_status"] == "withdrawn_still_legal_tender" for r in sv_rows))
        zw_rows = json.loads((ROOT / "data" / "rules" / "zw.json").read_text(encoding="utf-8"))
        self.assertTrue(all(r["effective_date"] == "2024-04-05" for r in zw_rows))
        ws_coins = [r for r in json.loads((ROOT / "data" / "rules" / "ws.json").read_text(encoding="utf-8")) if r["instrument_type"] == "coin"]
        self.assertTrue(all(r["limit_type"] == "unlimited" and "40(2)" in r["legal_basis"] for r in ws_coins))
        ug_coins = [r for r in json.loads((ROOT / "data" / "rules" / "ug.json").read_text(encoding="utf-8")) if r["instrument_type"] == "coin"]
        self.assertTrue(all(r["limit_type"] == "max_amount" and r["limit_value"] == 1000 and r["limit_unit"] == "UGX" for r in ug_coins))
        tz_rows = json.loads((ROOT / "data" / "rules" / "tz.json").read_text(encoding="utf-8"))
        self.assertTrue(all("Section 28(1)" in r["legal_basis"] for r in tz_rows))

    def test_v52_cash_policies_operators_and_status(self) -> None:
        policies = {
            r["jurisdiction_code"]: r
            for r in json.loads((ROOT / "data" / "cash_acceptance_policies.json").read_text(encoding="utf-8"))
        }
        for code in ("AT", "DE", "EU", "FI", "IE"):
            self.assertEqual(policies[code]["policy_status"], "enacted_pending")
            self.assertEqual(policies[code]["aml_cash_limit_operator"], "lte")
        for code in ("NL", "NO", "DK", "BG", "QA", "HR", "PL"):
            self.assertEqual(policies[code]["policy_status"], "in_force")
        for code in ("DK", "NL", "NO", "BG", "HR"):
            self.assertEqual(policies[code]["aml_cash_limit_operator"], "lt")
        for code in ("BE", "PL", "QA"):
            self.assertEqual(policies[code]["aml_cash_limit_operator"], "lte")
        for code, p in policies.items():
            if p["aml_cash_limit_scope"] == "none":
                self.assertIsNone(p["aml_cash_limit_operator"], f"Expected None operator for {code}")
        self.assertEqual(policies["DK"]["aml_cash_limit_amount"], 15000)
        self.assertEqual(policies["QA"]["aml_cash_limit_scope"], "sector_specific")
        self.assertEqual(policies["BG"]["aml_cash_limit_scope"], "p2p_and_business")
        self.assertTrue(policies["BG"]["source_url"].startswith("https://"))
        self.assertIn("narodne-novine.nn.hr", policies["HR"]["source_url"])
        self.assertIn("isap.sejm.gov.pl", policies["PL"]["source_url"])

    def test_v52_check_payment_edge_cases(self) -> None:
        empty = check_payment("DE", "EUR", [], DB_PATH)
        self.assertFalse(empty["valid"])
        self.assertEqual(empty["violations"][0]["code"], "EMPTY_PAYMENT")

        gb_parent = check_payment("GB", "GBP", [("banknote", 20, 1)], DB_PATH)
        self.assertFalse(gb_parent["valid"])
        self.assertEqual(gb_parent["violations"][0]["subdivisions"], ["GB-ENG", "GB-NIR", "GB-SCT", "GB-WLS"])

        bn_sgd = check_payment("BN", "SGD", [("banknote", 10, 1)], DB_PATH)
        self.assertFalse(bn_sgd["valid"])
        self.assertEqual(bn_sgd["violations"][0]["tender_status"], "customary_tender")

        comm_warn = check_payment("GB-ENG", "GBP", [("coin", 5, 1)], DB_PATH)
        self.assertTrue(comm_warn["valid"])
        self.assertEqual(comm_warn["warnings"][0]["code"], "COMMEMORATIVE_LEGAL_TENDER")
        comm_strict = check_payment("GB-ENG", "GBP", [("coin", 5, 1)], DB_PATH, circulating_only=True)
        self.assertFalse(comm_strict["valid"])
        self.assertEqual(comm_strict["violations"][0]["code"], "COMMEMORATIVE_NOT_CIRCULATING")

        # Verify zero float values in violations/warnings across numeric scenarios
        bad_hk = check_payment("HK", "HKD", [("coin", 0.1, 25)], DB_PATH)
        for entry in bad_hk["violations"] + bad_hk["warnings"]:
            for key in ("denomination", "actual", "limit", "count"):
                if key in entry:
                    self.assertIsInstance(entry[key], str, f"Field '{key}' must be str, got {type(entry[key])}")

        proc = subprocess.run(
            [sys.executable, str(ROOT / "examples" / "check_payment.py"), "--jurisdiction", "DE", "--currency", "EUR", "--coin", "bad"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)

    def test_v52_political_neutrality_and_tender_status(self) -> None:
        countries = {
            c["code"]: c
            for c in json.loads((ROOT / "data" / "countries.json").read_text(encoding="utf-8"))
        }
        for code in ("FK", "GS", "IO", "EH", "PS"):
            self.assertIsNone(countries[code]["parent_code"], f"Expected neutral parent_code=None for {code}")
        for code in ("HK", "MO", "TW"):
            self.assertEqual(countries[code]["parent_code"], "CN")

        cc_rows = json.loads((ROOT / "data" / "country_currencies.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cc_rows), 270)
        cc_map = {(r["jurisdiction_code"], r["currency_code"]): r for r in cc_rows}
        for r in cc_rows:
            self.assertIn(r["tender_status"], {"legal_tender", "customary_tender", "subdivision_divergent"})
            if r["jurisdiction_code"] == "GS":
                self.assertNotIn("british overseas territory", (r.get("notes") or "").lower())
            if r["jurisdiction_code"] == "PS":
                self.assertNotIn("national currency", (r.get("notes") or "").lower())
        self.assertEqual(cc_map[("BN", "SGD")]["tender_status"], "customary_tender")
        self.assertEqual(cc_map[("SG", "BND")]["tender_status"], "customary_tender")
        self.assertEqual(cc_map[("GB", "GBP")]["tender_status"], "subdivision_divergent")

        inh_rows = json.loads((ROOT / "data" / "rule_inheritance.json").read_text(encoding="utf-8"))
        for r in inh_rows:
            if r["jurisdiction_code"] == "GS":
                self.assertNotIn("british overseas territory", r["inheritance_basis"].lower())
            if r["jurisdiction_code"] == "PS":
                self.assertNotIn("national currency", (r.get("notes") or "").lower())

    def test_authoritative_iso3166_nomenclature(self) -> None:
        countries = {
            c["code"]: c
            for c in json.loads((ROOT / "data" / "countries.json").read_text(encoding="utf-8"))
        }
        self.assertEqual(countries["TW"]["name_en"], "Taiwan, Province of China")
        self.assertEqual(countries["TW"]["name_zh"], "中国台湾")
        self.assertEqual(countries["TW"]["parent_code"], "CN")
        self.assertEqual(countries["HK"]["parent_code"], "CN")
        self.assertEqual(countries["MO"]["parent_code"], "CN")
        self.assertEqual(countries["FK"]["name_en"], "Falkland Islands (Malvinas)")
        self.assertEqual(countries["FK"]["name_zh"], "福克兰群岛（马尔维纳斯）")
        self.assertEqual(countries["PS"]["name_en"], "Palestine, State of")
        tw_text = (ROOT / "data" / "rules" / "tw.json").read_text(encoding="utf-8")
        self.assertNotIn("Republic of China", tw_text)
        self.assertNotIn("national currency", tw_text.lower())

    def test_v53_wave2_statutes_and_archives(self) -> None:
        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # BN: S 16/2004 s. 18(1)/(2)(b)/(2)(c)
        bn_rows = load_rule("bn")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in bn_rows))
        self.assertFalse(check_payment("BN", "BND", [("coin", 0.1, 30)], DB_PATH)["valid"])
        self.assertTrue(check_payment("BN", "BND", [("coin", 0.1, 20)], DB_PATH)["valid"])
        self.assertFalse(check_payment("BN", "BND", [("coin", 0.5, 21)], DB_PATH)["valid"])
        self.assertTrue(check_payment("BN", "BND", [("coin", 0.5, 20)], DB_PATH)["valid"])

        # SR: Bankwet 1956 Art. 11(2) + Muntwet 1960 Art. 7 & 12(1)
        sr_rows = load_rule("sr")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in sr_rows))
        self.assertFalse(check_payment("SR", "SRD", [("coin", 0.01, 200)], DB_PATH)["valid"])
        self.assertTrue(check_payment("SR", "SRD", [("coin", 0.01, 25)], DB_PATH)["valid"])
        self.assertFalse(check_payment("SR", "SRD", [("coin", 0.25, 41)], DB_PATH)["valid"])
        self.assertFalse(check_payment("SR", "SRD", [("coin", 2.5, 41)], DB_PATH)["valid"])

        # KM & DJ: 100 coins per denomination
        for code, ccy, denom in (("km", "KMF", 50), ("dj", "DJF", 50)):
            rows = load_rule(code)
            self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in rows))
            self.assertFalse(check_payment(code.upper(), ccy, [("coin", denom, 101)], DB_PATH)["valid"])
            self.assertTrue(check_payment(code.upper(), ccy, [("coin", denom, 100)], DB_PATH)["valid"])

        # BB: Act 2020-30 s. 35(3)/(4)(b), coins delegated_to_authority
        bb_rows = load_rule("bb")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in bb_rows))
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" for r in bb_rows if r["instrument_type"] == "coin"))

        # NI & GN: unlimited banknotes and coins
        for code in ("ni", "gn"):
            rows = load_rule(code)
            self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["limit_type"] == "unlimited" for r in rows))

        # KH: notes unlimited, coins delegated_to_authority
        kh_rows = load_rule("kh")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in kh_rows))
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" for r in kh_rows if r["instrument_type"] == "coin"))

        # AM Art. 41, SV Art. 5 (withdrawn_still_legal_tender), DO CBO unlimited
        am_rows = load_rule("am")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and "Article 41" in r["legal_basis"] for r in am_rows))
        sv_rows = load_rule("sv")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and "Artículo 5" in r["legal_basis"] and r["circulation_status"] == "withdrawn_still_legal_tender" for r in sv_rows))
        do_rows = load_rule("do")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["limit_type"] == "unlimited" for r in do_rows))

        # Additional Wave 2 Gold Tier promotions
        for code in ("uy", "bo", "bw", "jo", "ge", "tt", "ws", "lr", "mn", "az", "vn", "kg", "gh"):
            rows = load_rule(code)
            self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in rows), f"{code} not fully Gold Tier")

        # Verified Wayback archive_url backfill checks
        archived_rules = 0
        for rf in sorted((ROOT / "data" / "rules").glob("*.json")):
            for row in json.loads(rf.read_text(encoding="utf-8")):
                arch = row.get("archive_url")
                if arch:
                    self.assertTrue(arch.startswith("https://web.archive.org/web/"), f"Bad archive_url {arch} in {rf.name}")
                    archived_rules += 1
        self.assertGreaterEqual(archived_rules, 1000)

        pol_archived = 0
        for pol in json.loads((ROOT / "data" / "cash_acceptance_policies.json").read_text(encoding="utf-8")):
            arch = pol.get("archive_url")
            if arch:
                self.assertTrue(arch.startswith("https://web.archive.org/web/"), f"Bad policy archive_url {arch}")
                pol_archived += 1
        self.assertGreaterEqual(pol_archived, 25)
        sk_pol = next(p for p in json.loads((ROOT / "data" / "cash_acceptance_policies.json").read_text(encoding="utf-8")) if p["jurisdiction_code"] == "SK")
        self.assertIn("slov-lex.sk", sk_pol["source_url"])

    def test_v54_wave3_statutes_and_fixes(self) -> None:
        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # ET: Proclamation No. 1359/2025 Art. 36(5) — 10 ETB combined coin cap
        et_rows = load_rule("et")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in et_rows))
        self.assertTrue(all(r["effective_date"] == "2025-01-27" for r in et_rows))
        self.assertTrue(check_payment("ET", "ETB", [("coin", 1, 9), ("coin", 0.5, 2)], DB_PATH)["valid"])
        et_bad = check_payment("ET", "ETB", [("coin", 1, 9), ("coin", 0.5, 3)], DB_PATH)
        self.assertFalse(et_bad["valid"])
        self.assertEqual(et_bad["violations"][0]["code"], "EXCEEDS_GROUP_AMOUNT")
        self.assertEqual(et_bad["violations"][0]["limit"], "10")

        # SY: Basic Monetary Law No. 23 of 2002 — per-denom caps on 1/2/5/10/25 SYP, delegated 50 SYP
        sy_rows = load_rule("sy")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in sy_rows))
        for denom, cap in ((1, 1000), (2, 2000), (5, 5000), (10, 10000), (25, 25000)):
            r = next(x for x in sy_rows if x["instrument_type"] == "coin" and x["denomination"] == denom)
            self.assertEqual(r["effective_date"], "2002-03-17")
            self.assertEqual(r["limit_type"], "max_amount")
            self.assertEqual(r["limit_value"], cap)
        self.assertTrue(check_payment("SY", "SYP", [("coin", 25, 1000)], DB_PATH)["valid"])
        self.assertFalse(check_payment("SY", "SYP", [("coin", 25, 1001)], DB_PATH)["valid"])
        self.assertFalse(check_payment("SY", "SYP", [("coin", 1, 1001)], DB_PATH)["valid"])
        sy_50 = next(x for x in sy_rows if x["instrument_type"] == "coin" and x["denomination"] == 50)
        self.assertEqual(sy_50["limit_type"], "delegated_to_authority")
        self.assertEqual(sy_50["effective_date"], "2018-12-01")
        sy_50_chk = check_payment("SY", "SYP", [("coin", 50, 10)], DB_PATH)
        self.assertTrue(sy_50_chk["valid"])
        self.assertEqual(sy_50_chk["warnings"][0]["code"], "DELEGATED_STATUTORY_LIMIT")

        # NP & SL: coins fixed to unlimited
        np_rows = load_rule("np")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["limit_type"] == "unlimited" for r in np_rows))
        sl_rows = load_rule("sl")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["limit_type"] == "unlimited" for r in sl_rows))

        # AW (AB 2019 no. 26), IQ (Art. 32(3)), TZ (s. 28(1)(b)(i))
        aw_rows = load_rule("aw")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["effective_date"] == "2019-05-01" for r in aw_rows))
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" for r in aw_rows if r["instrument_type"] == "coin"))
        iq_rows = load_rule("iq")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in iq_rows))
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" for r in iq_rows if r["instrument_type"] == "coin"))
        tz_rows = load_rule("tz")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["limit_type"] == "unlimited" for r in tz_rows))

        # All 15 Wave 3 Gold Tier files
        for code in ("af", "aw", "bi", "dz", "et", "iq", "kz", "la", "mm", "np", "sd", "sy", "tz", "uz", "ve"):
            self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in load_rule(code)), f"{code} not Gold Tier")

        # Former Wave 3 CBO files (CU promoted in Batch 2; GT, SL in Batch 3; BY, TJ, UG in Batch 4)
        for code in ("by", "tj", "ug"):
            self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in load_rule(code)), f"{code} not Gold Tier")

        # VE redenomination dates preserved
        ve_rows = load_rule("ve")
        self.assertTrue(all(r["effective_date"] == "2018-08-20" for r in ve_rows if r["currency_code"] == "VES"))
        self.assertTrue(all(r["effective_date"] == "2021-10-01" for r in ve_rows if r["currency_code"] == "VED"))

        # Exact v5.4.0 tier & zero-unverified counts
        cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
        ps = cov["provenance_summary"]
        self.assertGreaterEqual(ps["rules_by_verification_tier"]["primary_statute_verbatim"]["count"], 1181)
        self.assertLessEqual(ps["rules_by_verification_tier"]["secondary_compilation"]["count"], 30)
        self.assertEqual(ps["unverified_numeric_caps"], 0)

    def test_v55_wave4_statutes_and_2026_cash_policies(self) -> None:
        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        policies = {
            r["jurisdiction_code"]: r
            for r in json.loads((ROOT / "data" / "cash_acceptance_policies.json").read_text(encoding="utf-8"))
        }
        au_pol = policies["AU"]
        self.assertEqual(au_pol["retail_cash_mandatory"], "mandatory_with_exemptions")
        self.assertEqual(au_pol["retail_cash_mandatory_cap_amount"], 500)
        self.assertEqual(au_pol["retail_cash_mandatory_cap_currency"], "AUD")
        self.assertEqual(au_pol["effective_date"], "2026-01-01")
        self.assertIn("F2025L01580", au_pol["legal_basis"])

        se_pol = policies["SE"]
        self.assertEqual(se_pol["retail_cash_mandatory"], "mandatory_with_exemptions")
        self.assertEqual(se_pol["retail_cash_mandatory_cap_amount"], 5920)
        self.assertEqual(se_pol["retail_cash_mandatory_cap_currency"], "SEK")
        self.assertEqual(se_pol["effective_date"], "2026-07-01")
        self.assertIn("2026:769", se_pol["legal_basis"])

        # All 9 fully-promoted Wave 4 Gold Tier files
        for code in ("al", "gi", "hn", "hu", "il", "je", "ly", "mz", "na"):
            rows = load_rule(code)
            self.assertTrue(
                all(r["verification_tier"] == "primary_statute_verbatim" for r in rows),
                f"{code} not fully Gold Tier",
            )

        # HU: Article 23(2)/(4), zero Article 27
        hu_rows = load_rule("hu")
        self.assertTrue(all("Article 27" not in r["legal_basis"] for r in hu_rows))
        self.assertTrue(all("Article 23(2)" in r["legal_basis"] for r in hu_rows if r["instrument_type"] == "banknote"))
        self.assertTrue(all("Article 23(4)" in r["legal_basis"] for r in hu_rows if r["instrument_type"] == "coin"))

        # TH: 11/11 Gold Tier; banknotes 1958-08-27, coins carry Ministerial Regulation Gazette dates
        th_rows = load_rule("th")
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in th_rows))
        self.assertTrue(all(r["effective_date"] == "1958-08-27" for r in th_rows if r["instrument_type"] == "banknote"))

        # NA: effective_date 2020-06-15 + 50-coin per-denomination cap
        na_rows = load_rule("na")
        self.assertTrue(all(r["effective_date"] == "2020-06-15" for r in na_rows))
        self.assertTrue(all("bon.com.na" in r["source_url"] for r in na_rows))
        self.assertTrue(check_payment("NA", "NAD", [("coin", 1, 50)], DB_PATH)["valid"])
        self.assertFalse(check_payment("NA", "NAD", [("coin", 1, 51)], DB_PATH)["valid"])

        # GI: enacted 2011/1990 Acts (zero 2010B34.pdf bill URL)
        gi_rows = load_rule("gi")
        self.assertTrue(all("2010B34.pdf" not in r["source_url"] for r in gi_rows))
        self.assertTrue(all(r["effective_date"] == "2011-02-10" and "currency-notes-act-2011-2665" in r["source_url"] for r in gi_rows if r["instrument_type"] == "banknote"))
        self.assertTrue(all(r["effective_date"] == "1990-06-07" for r in gi_rows if r["instrument_type"] == "coin"))

        # JE notes 1959-09-05, MZ 1992-01-03, AL 1998-01-22
        je_notes = [r for r in load_rule("je") if r["instrument_type"] == "banknote"]
        self.assertTrue(all(r["effective_date"] == "1959-09-05" for r in je_notes))
        self.assertTrue(all(r["effective_date"] == "1992-01-03" for r in load_rule("mz")))
        self.assertTrue(all(r["effective_date"] == "1998-01-22" for r in load_rule("al")))

        # CZ circulating notes/coins Gold Tier + 50-coin cap
        cz_rows = load_rule("cz")
        self.assertTrue(
            all(
                r["verification_tier"] == "primary_statute_verbatim" and "act_136_2011.pdf" in r["source_url"]
                for r in cz_rows
                if r["circulation_status"] == "circulating"
            )
        )
        self.assertTrue(check_payment("CZ", "CZK", [("coin", 1, 50)], DB_PATH)["valid"])
        self.assertFalse(check_payment("CZ", "CZK", [("coin", 1, 51)], DB_PATH)["valid"])

        # LY coins capped at 25 LYD
        self.assertTrue(check_payment("LY", "LYD", [("coin", 0.5, 50)], DB_PATH)["valid"])
        self.assertFalse(check_payment("LY", "LYD", [("coin", 0.5, 51)], DB_PATH)["valid"])

        # Exact v5.5.0 coverage & provenance floor
        cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
        ps = cov["provenance_summary"]
        self.assertGreaterEqual(ps["rules_by_verification_tier"]["primary_statute_verbatim"]["count"], 1298)
        self.assertGreaterEqual(ps["direct_files_gold_tier"], 101)
        self.assertEqual(ps["unverified_numeric_caps"], 0)

    def test_v100_public_release_readiness(self) -> None:
        # 1. XU-XCG upgraded to monetary_treaty on official Kingdom of the Netherlands portal
        xcg_rows = json.loads((ROOT / "data" / "rules" / "xu_xcg.json").read_text(encoding="utf-8"))
        self.assertTrue(all(r["verification_tier"] == "monetary_treaty" and "CVDR230646" in r["source_url"] for r in xcg_rows))
        inh_rows = json.loads((ROOT / "data" / "rule_inheritance.json").read_text(encoding="utf-8"))
        for r in inh_rows:
            if r["source_jurisdiction_code"] == "XU-XCG":
                self.assertIn("CVDR230646", r["source_url"])

        # 2. 100% G20 cash acceptance & AML policy coverage (46 total)
        policies = json.loads((ROOT / "data" / "cash_acceptance_policies.json").read_text(encoding="utf-8"))
        self.assertEqual(len(policies), 46)
        pol_codes = {p["jurisdiction_code"] for p in policies}
        g20 = {"AR", "AU", "BR", "CA", "CN", "DE", "EU", "FR", "GB", "ID", "IN", "IT", "JP", "KR", "MX", "RU", "SA", "TR", "US", "ZA"}
        self.assertEqual(g20 - pol_codes, set())

        # 3. Gate G: zero contradictory tier wording in Gold Tier notes across all 158 files
        for rf in sorted((ROOT / "data" / "rules").glob("*.json")):
            for row in json.loads(rf.read_text(encoding="utf-8")):
                if row["verification_tier"] in {"primary_statute_verbatim", "monetary_treaty"}:
                    nl = (row.get("notes") or "").lower()
                    self.assertNotIn("secondary_compilation", nl, f"Contradictory note in {rf.name}")
                    self.assertNotIn("central_bank_official", nl, f"Contradictory note in {rf.name}")

        # 4. Aligned circulation_status column order in v_legal_tender_effective
        conn = sqlite3.connect(str(DB_PATH))
        try:
            eff_cols = [d[0] for d in conn.execute("SELECT * FROM v_legal_tender_effective LIMIT 1").description]
            full_cols = [d[0] for d in conn.execute("SELECT * FROM v_legal_tender_full LIMIT 1").description]
        finally:
            conn.close()
        self.assertEqual(eff_cols.index("circulation_status"), eff_cols.index("denomination_label") + 1)
        self.assertEqual(full_cols.index("circulation_status"), full_cols.index("denomination_label") + 1)

        # 5. check_payment --include-policy emits advisory without conflating legal tender validity
        fr_default = check_payment("FR", "EUR", [("banknote", 500, 10)], DB_PATH)
        self.assertTrue(fr_default["valid"])
        self.assertNotIn("policy_advisory", fr_default)
        fr_pol = check_payment("FR", "EUR", [("banknote", 500, 10)], DB_PATH, include_policy=True)
        self.assertTrue(fr_pol["valid"])
        self.assertTrue(fr_pol["policy_advisory"]["exceeds_aml_cash_limit"])
        self.assertTrue(any(w["code"] == "AML_CASH_LIMIT_EXCEEDED" for w in fr_pol["warnings"]))

        # 6. Self-contained HF & Kaggle datapackage.json bundles + SVG asset check
        svg_path = ROOT / "assets" / "global-overview.svg"
        self.assertTrue(svg_path.exists())
        self.assertNotIn("border-left", svg_path.read_text(encoding="utf-8").lower())
        pkg_proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "package_release.py")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(pkg_proc.returncode, 0, msg=pkg_proc.stdout + pkg_proc.stderr)
        for bundle_name in ("huggingface", "kaggle"):
            bdir = ROOT / "build" / bundle_name
            bdp = json.loads((bdir / "datapackage.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(bdp["resources"]), 7)
            for res in bdp["resources"]:
                self.assertTrue((bdir / res["path"]).is_file(), f"Dangling {bundle_name} path: {res['path']}")

        # 7. Exact v1.0.0 coverage & provenance floor
        cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
        ps = cov["provenance_summary"]
        self.assertEqual(cov["schema_version"], "1.0.0")
        self.assertGreaterEqual(ps["direct_files_gold_tier"], 127)
        self.assertGreaterEqual(ps["rules_by_verification_tier"]["primary_statute_verbatim"]["count"], 1583)
        self.assertGreaterEqual(ps["rules_by_verification_tier"]["monetary_treaty"]["count"], 63)
        self.assertEqual(ps["unverified_numeric_caps"], 0)

    def test_v100_batch1_interactive_statute_upgrades(self) -> None:
        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # IN: 16/16 Gold Tier; Coinage Act 2011 commenced 2012-03-28 (S.O. 628(E)); RBI Act s. 26 1935-04-01
        in_rows = load_rule("in")
        self.assertEqual(len(in_rows), 16)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in in_rows))
        for r in in_rows:
            if r["instrument_type"] == "coin" or r["denomination"] == 1:
                self.assertEqual(r["effective_date"], "2012-03-28")
            else:
                self.assertEqual(r["effective_date"], "1935-04-01")

        # CA: 17/17 Gold Tier; retired banknotes cite SOR-2019-146 (2021-01-01)
        ca_rows = load_rule("ca")
        self.assertEqual(len(ca_rows), 17)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in ca_rows))
        retired_ca = [r for r in ca_rows if r["limit_type"] == "not_legal_tender"]
        self.assertEqual(len(retired_ca), 5)
        self.assertTrue(all("SOR-2019-146" in r["source_url"] and r["effective_date"] == "2021-01-01" for r in retired_ca))

        # PH: 14/14 Gold Tier; coins cite BSP Circular 1162 (2022-12-16)
        ph_rows = load_rule("ph")
        self.assertEqual(len(ph_rows), 14)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in ph_rows))
        ph_coins = [r for r in ph_rows if r["instrument_type"] == "coin"]
        self.assertTrue(all("1162.pdf" in r["source_url"] and r["effective_date"] == "2022-12-16" for r in ph_coins))

        # GG: 13/13 Gold Tier; operative 1983 Ordinance (zero 1972 URLs)
        gg_rows = load_rule("gg")
        self.assertEqual(len(gg_rows), 13)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in gg_rows))
        self.assertTrue(all("1983" in r["legal_basis"] and "1972" not in r["source_url"] for r in gg_rows))
        for r in gg_rows:
            if r["instrument_type"] == "coin" and r["denomination"] in (0.01, 0.02):
                self.assertEqual(r["effective_date"], "1985-04-24")
            else:
                self.assertEqual(r["effective_date"], "1983-07-28")

        # IM: 13/13 Gold Tier; Currency Act 1992 (1993-01-27); uniform £10 cap for all sub-£1 coins
        im_rows = load_rule("im")
        self.assertEqual(len(im_rows), 13)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["effective_date"] == "1993-01-27" for r in im_rows))
        self.assertTrue(check_payment("IM", "GBP", [("coin", 0.01, 500)], DB_PATH)["valid"])
        im_bad = check_payment("IM", "GBP", [("coin", 0.01, 500), ("coin", 0.5, 11)], DB_PATH)
        self.assertFalse(im_bad["valid"])
        self.assertEqual(im_bad["violations"][0]["code"], "EXCEEDS_GROUP_AMOUNT")
        self.assertEqual(im_bad["violations"][0]["limit"], "10")
        self.assertTrue(check_payment("IM", "GBP", [("coin", 1, 100)], DB_PATH)["valid"])

        # XU-XPF: 10/10 Gold Tier; all coins unlimited (no 50-coin cap in CMF Livre VII)
        xpf_rows = load_rule("xu_xpf")
        self.assertEqual(len(xpf_rows), 10)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["limit_type"] == "unlimited" for r in xpf_rows))
        nc_res = check_payment("NC", "XPF", [("coin", 100, 60)], DB_PATH)
        self.assertTrue(nc_res["valid"])
        self.assertEqual(nc_res["inherited_from_code"], "XU-XPF")

        # RW: 10/10 Gold Tier; operative Law No. 033/2026 (2026-07-24); 100 coins per denom
        rw_rows = load_rule("rw")
        self.assertEqual(len(rw_rows), 10)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and "033/2026" in r["legal_basis"] and r["effective_date"] == "2026-07-24" for r in rw_rows))
        self.assertTrue(check_payment("RW", "RWF", [("coin", 100, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("RW", "RWF", [("coin", 100, 101)], DB_PATH)["valid"])

        # BS: 14/14 Gold Tier (Act 2020 PDF, 2020-09-01; 1-cent demonetized S.I. No. 3 of 2020, 2020-12-30)
        bs_rows = load_rule("bs")
        self.assertEqual(len(bs_rows), 14)
        bs_gold = [r for r in bs_rows if not (r["instrument_type"] == "coin" and r["denomination"] == 0.01)]
        bs_1c = next(r for r in bs_rows if r["instrument_type"] == "coin" and r["denomination"] == 0.01)
        self.assertEqual(len(bs_gold), 13)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and "cdn.centralbankbahamas.com" in r["source_url"] and r["effective_date"] == "2020-09-01" for r in bs_gold))
        self.assertEqual(bs_1c["verification_tier"], "primary_statute_verbatim")
        self.assertEqual(bs_1c["effective_date"], "2020-12-30")
        self.assertIn("2020-0003.pdf", bs_1c["source_url"])
        self.assertEqual(bs_1c["circulation_status"], "demonetized")

    def test_v100_batch2_statute_upgrades(self) -> None:
        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # GM: 9/9 Gold Tier, GMD 2,000 combined coin cap (s. 53(2), 2018-09-05)
        gm_rows = load_rule("gm")
        self.assertEqual(len(gm_rows), 9)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["effective_date"] == "2018-09-05" for r in gm_rows))
        self.assertTrue(check_payment("GM", "GMD", [("coin", 1, 2000)], DB_PATH)["valid"])
        gm_bad = check_payment("GM", "GMD", [("coin", 1, 2001)], DB_PATH)
        self.assertFalse(gm_bad["valid"])
        self.assertEqual(gm_bad["violations"][0]["code"], "EXCEEDS_GROUP_AMOUNT")
        self.assertEqual(gm_bad["violations"][0]["limit"], "2000")

        # CD: 13/13 Gold Tier, 2019-01-12 (Art. 105), coins delegated_to_authority (Art. 97(3))
        cd_rows = load_rule("cd")
        self.assertEqual(len(cd_rows), 13)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["effective_date"] == "2019-01-12" for r in cd_rows))
        self.assertTrue(all(r["limit_type"] == "unlimited" for r in cd_rows if r["instrument_type"] == "banknote"))
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" for r in cd_rows if r["instrument_type"] == "coin"))
        cd_chk = check_payment("CD", "CDF", [("coin", 50, 5)], DB_PATH)
        self.assertTrue(cd_chk["valid"])
        self.assertEqual(cd_chk["warnings"][0]["code"], "DELEGATED_STATUTORY_LIMIT")

        # Exact-date full Gold Tier promotions in Batch 2
        for code, expected_len, expected_date in (
            ("cu", 16, "2021-01-01"),
            ("ss", 14, "2023-11-22"),
            ("to", 12, "1989-07-01"),
            ("gy", 10, "1998-12-31"),
            ("ro", 12, "2004-07-30"),
            ("mk", 12, "2010-12-17"),
            ("eg", 10, "2020-09-16"),
            ("do", 10, "2002-12-03"),
            ("sz", 12, "1974-04-01"),
        ):
            rows = load_rule(code)
            self.assertEqual(len(rows), expected_len, code)
            self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and r["effective_date"] == expected_date for r in rows), code)

        # PK 13/13 & SH 11/11 Gold Tier
        for code, expected_len in (("pk", 13), ("sh", 11)):
            rows = load_rule(code)
            self.assertEqual(len(rows), expected_len, code)
            self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in rows), code)

        # FJ: 13/13 Gold Tier (active rows on laws.gov.fj 1984-01-01; 1c/2c demonetized under Cap. 210 s. 26 on act210.pdf 2009-04-01)
        fj_rows = load_rule("fj")
        fj_active = [r for r in fj_rows if r["circulation_status"] != "demonetized"]
        fj_dem = [r for r in fj_rows if r["circulation_status"] == "demonetized"]
        self.assertEqual(len(fj_active), 11)
        self.assertEqual(len(fj_dem), 2)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and "laws.gov.fj" in r["source_url"] and r["effective_date"] == "1984-01-01" for r in fj_active))
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and "act210.pdf" in r["source_url"] and r["effective_date"] == "2009-04-01" for r in fj_dem))

        # JM: 13/13 Gold Tier (notes 1960-10-01, coins 2009-01-01, 1c/10c/25c gazette.pdf 2018-02-15)
        jm_rows = load_rule("jm")
        self.assertEqual(len(jm_rows), 13)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in jm_rows))
        self.assertTrue(all(r["effective_date"] == "1960-10-01" for r in jm_rows if r["instrument_type"] == "banknote"))
        self.assertTrue(all("gazette.pdf" in r["source_url"] and r["effective_date"] == "2018-02-15" for r in jm_rows if r["circulation_status"] == "demonetized"))
        self.assertTrue("Art. 16" in load_rule("ro")[0]["legal_excerpt"])
        self.assertTrue("Art. 60" in load_rule("eg")[0]["legal_excerpt"])

    def test_v100_batch3_statute_upgrades(self) -> None:
        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # GT: 13/13 Gold Tier, effective_date 2002-06-01, all 13 rows (incl. coins) unlimited
        gt_rows = load_rule("gt")
        self.assertEqual(len(gt_rows), 13)
        self.assertTrue(
            all(
                r["verification_tier"] == "primary_statute_verbatim"
                and r["effective_date"] == "2002-06-01"
                and "ley_monetaria.pdf" in r["source_url"]
                and r["limit_type"] == "unlimited"
                for r in gt_rows
            )
        )
        gt_chk = check_payment("GT", "GTQ", [("coin", 1, 500)], DB_PATH)
        self.assertTrue(gt_chk["valid"])
        self.assertEqual(gt_chk["warnings"], [])

        # SB: 11/11 Gold Tier, effective_date 2013-01-01, notes unlimited, coins delegated_to_authority
        sb_rows = load_rule("sb")
        self.assertEqual(len(sb_rows), 11)
        self.assertTrue(
            all(
                r["verification_tier"] == "primary_statute_verbatim"
                and r["effective_date"] == "2013-01-01"
                and "CBSI-ACT-2012.pdf" in r["source_url"]
                for r in sb_rows
            )
        )
        self.assertTrue(all(r["limit_type"] == "unlimited" for r in sb_rows if r["instrument_type"] == "banknote"))
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" for r in sb_rows if r["instrument_type"] == "coin"))
        sb_chk = check_payment("SB", "SBD", [("coin", 1, 10)], DB_PATH)
        self.assertTrue(sb_chk["valid"])
        self.assertEqual(sb_chk["warnings"][0]["code"], "DELEGATED_STATUTORY_LIMIT")

        # SL: 10/10 Gold Tier, effective_date 2022-07-01, all unlimited
        sl_rows = load_rule("sl")
        self.assertEqual(len(sl_rows), 10)
        self.assertTrue(
            all(
                r["verification_tier"] == "primary_statute_verbatim"
                and r["effective_date"] == "2022-07-01"
                and "Bank-of-Sierra-Leone-Ascent-2019.pdf" in r["source_url"]
                and r["limit_type"] == "unlimited"
                for r in sl_rows
            )
        )

        # TH: 11/11 Gold Tier; exact Ministerial Regulation PDF IDs & Royal Gazette dates
        th_rows = load_rule("th")
        self.assertEqual(len(th_rows), 11)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in th_rows))
        expected_th_coins = {
            0.25: ("1211679.pdf", "1963-12-03"),
            0.5: ("1211679.pdf", "1963-12-03"),
            1: ("1211679.pdf", "1963-12-03"),
            2: ("171134.pdf", "2005-09-15"),
            5: ("1448138.pdf", "1980-06-17"),
            10: ("1602855.pdf", "1990-12-11"),
        }
        for denom, (pdf_id, eff_date) in expected_th_coins.items():
            row = next(r for r in th_rows if r["instrument_type"] == "coin" and r["denomination"] == denom)
            self.assertIn(f"ratchakitcha.soc.go.th/documents/{pdf_id}", row["source_url"])
            self.assertEqual(row["effective_date"], eff_date)
        self.assertTrue(check_payment("TH", "THB", [("coin", 10, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("TH", "THB", [("coin", 10, 101)], DB_PATH)["valid"])
        self.assertTrue(check_payment("TH", "THB", [("coin", 0.5, 20)], DB_PATH)["valid"])
        self.assertFalse(check_payment("TH", "THB", [("coin", 0.5, 21)], DB_PATH)["valid"])

    def test_v100_batch4_statute_upgrades(self) -> None:
        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # HK: Cap. 65 s. 3(1) vs s. 3(2), 1996-06-03, verbatim "to any amount"; Cap. 454 coins 1994-12-30; LCQ20 policy URL
        hk_rows = load_rule("hk")
        self.assertEqual(len(hk_rows), 13)
        hk_10 = next(r for r in hk_rows if r["instrument_type"] == "banknote" and r["denomination"] == 10)
        hk_bank_notes = [r for r in hk_rows if r["instrument_type"] == "banknote" and r["denomination"] >= 20]
        hk_coins = [r for r in hk_rows if r["instrument_type"] == "coin"]
        self.assertIn("s. 3(1)", hk_10["legal_basis"])
        self.assertEqual(hk_10["effective_date"], "1996-06-03")
        self.assertEqual(len(hk_bank_notes), 5)
        self.assertTrue(all("s. 3(2)" in r["legal_basis"] and r["effective_date"] == "1996-06-03" for r in hk_bank_notes))
        self.assertTrue(
            all("shall be legal tender in Hong Kong to any amount" in r["legal_excerpt"] for r in [hk_10, *hk_bank_notes])
        )
        self.assertEqual(len(hk_coins), 7)
        self.assertTrue(
            all(r["effective_date"] == "1994-12-30" and "for coins of denominations" in r["legal_excerpt"] for r in hk_coins)
        )
        policies = {
            r["jurisdiction_code"]: r
            for r in json.loads((ROOT / "data" / "cash_acceptance_policies.json").read_text(encoding="utf-8"))
        }
        self.assertIn("P2023121300202p.htm", policies["HK"]["source_url"])

        # 5 partial-Gold files promoted to 100% Gold Tier
        bs_rows = load_rule("bs")
        self.assertEqual(len(bs_rows), 14)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in bs_rows))
        cz_rows = load_rule("cz")
        self.assertEqual(len(cz_rows), 13)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in cz_rows))
        cz_50 = next(r for r in cz_rows if r["instrument_type"] == "banknote" and r["denomination"] == 50)
        self.assertIn("e-sbirka.gov.cz/sb/2011/21", cz_50["source_url"])
        fj_rows = load_rule("fj")
        self.assertEqual(len(fj_rows), 13)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in fj_rows))
        self.assertTrue(all(r["effective_date"] == "2009-04-01" for r in fj_rows if r["circulation_status"] == "demonetized"))
        ma_rows = load_rule("ma")
        self.assertEqual(len(ma_rows), 11)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in ma_rows))
        ma_2 = next(r for r in ma_rows if r["instrument_type"] == "coin" and r["denomination"] == 2)
        self.assertIn("2-02-838", ma_2["legal_basis"])
        self.assertTrue(all("2-23-1016" in r["legal_basis"] for r in ma_rows if r["instrument_type"] == "coin" and r["denomination"] != 2))
        xcd_rows = load_rule("xu_xcd")
        self.assertEqual(len(xcd_rows), 11)
        self.assertTrue(all(r["verification_tier"] == "monetary_treaty" for r in xcd_rows))
        self.assertTrue(all(r["effective_date"] == "2020-07-01" for r in xcd_rows if r["circulation_status"] == "demonetized"))

        # 6 full CBO files promoted to 100% Gold Tier
        by_rows = load_rule("by")
        self.assertEqual(len(by_rows), 15)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and "pravo.by" in r["source_url"] for r in by_rows))
        sc_rows = load_rule("sc")
        self.assertEqual(len(sc_rows), 11)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" and "s. 18(2)" in r["legal_excerpt"] for r in sc_rows))
        st_rows = load_rule("st")
        self.assertEqual(len(st_rows), 11)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in st_rows))
        self.assertTrue(check_payment("ST", "STN", [("coin", 1, 250)], DB_PATH)["valid"])
        self.assertFalse(check_payment("ST", "STN", [("coin", 1, 251)], DB_PATH)["valid"])
        tj_rows = load_rule("tj")
        self.assertEqual(len(tj_rows), 17)
        self.assertTrue(
            all(
                r["verification_tier"] == "primary_statute_verbatim"
                and "Article 64" in r["legal_basis"]
                and "mmk.tj" in r["source_url"]
                for r in tj_rows
            )
        )
        ug_rows = load_rule("ug")
        self.assertEqual(len(ug_rows), 11)
        self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in ug_rows))
        self.assertTrue(check_payment("UG", "UGX", [("coin", 500, 2)], DB_PATH)["valid"])
        self.assertFalse(check_payment("UG", "UGX", [("coin", 500, 3)], DB_PATH)["valid"])
        xaf_rows = load_rule("xu_xaf")
        self.assertEqual(len(xaf_rows), 14)
        self.assertTrue(
            all(
                r["verification_tier"] == "monetary_treaty" and "banque-france.fr" in r["source_url"]
                for r in xaf_rows
            )
        )

        # Global provenance invariant: Batch 4 eliminated legacy CBO; Batch 5 honestly retains 6 CV 1994 coin rows at CBO
        cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
        ps = cov["provenance_summary"]
        tiers = ps["rules_by_verification_tier"]
        self.assertLessEqual(tiers.get("central_bank_official", {}).get("count", 0), 6)
        self.assertGreaterEqual(ps["direct_files_gold_tier"], 138)
        self.assertGreaterEqual(
            tiers["primary_statute_verbatim"]["count"] + tiers["monetary_treaty"]["count"],
            1738,
        )

    def test_v100_batch5_statute_upgrades(self) -> None:
        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # 9 full-Gold Wave 2 files with sovereign official deep URLs and non-null effective_date
        expected_hosts = {
            "ao": "ine.gov.ao",
            "ht": "sgcm.gouv.ht",
            "lb": "bccl.gov.lb",
            "mg": "banky-foibe.mg",
            "mr": "msgg.gov.mr",
            "mv": "mma.gov.mv",
            "mw": "rbm.mw",
            "om": "mjla.gov.om",
            "pa": "gacetas.procuraduria-admon.gob.pa",
        }
        for code, host in expected_hosts.items():
            rows = load_rule(code)
            self.assertTrue(
                all(
                    r["verification_tier"] == "primary_statute_verbatim"
                    and r["effective_date"] is not None
                    and host in r["source_url"]
                    for r in rows
                ),
                f"{code} failed Batch 5 Gold Tier / host check ({host})",
            )

        # AO: coins unlimited under Lei n.º 24/21 (2021-10-18)
        ao_coins = [r for r in load_rule("ao") if r["instrument_type"] == "coin"]
        self.assertTrue(all(r["limit_type"] == "unlimited" and r["effective_date"] == "2021-10-18" for r in ao_coins))

        # CV: banknotes Gold Tier (Lei n.º 70/X/2026 eff. 2026-01-27); coins max_amount 100x face value at CBO
        cv_rows = load_rule("cv")
        cv_notes = [r for r in cv_rows if r["instrument_type"] == "banknote"]
        cv_coins = [r for r in cv_rows if r["instrument_type"] == "coin"]
        self.assertTrue(
            all(
                r["verification_tier"] == "primary_statute_verbatim"
                and r["effective_date"] == "2026-01-27"
                and "boe.incv.cv" in r["source_url"]
                for r in cv_notes
            )
        )
        expected_cv_caps = {1: 100, 5: 500, 10: 1000, 20: 2000, 50: 5000, 100: 10000}
        for r in cv_coins:
            self.assertIn(r["verification_tier"], {"central_bank_official", "primary_statute_verbatim"})
            self.assertEqual(r["limit_type"], "max_amount")
            self.assertEqual(r["limit_value"], expected_cv_caps[int(r["denomination"])])
            self.assertEqual(r["limit_unit"], "CVE")
        self.assertTrue(check_payment("CV", "CVE", [("coin", 100, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("CV", "CVE", [("coin", 100, 101)], DB_PATH)["valid"])
        self.assertTrue(check_payment("CV", "CVE", [("coin", 1, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("CV", "CVE", [("coin", 1, 101)], DB_PATH)["valid"])

        # LB: 50 LBP max_amount 1000, 250 LBP max_amount 5000, 100 & 500 LBP delegated_to_authority
        lb_coins = {float(r["denomination"]): r for r in load_rule("lb") if r["instrument_type"] == "coin"}
        self.assertEqual(lb_coins[50]["limit_type"], "max_amount")
        self.assertEqual(lb_coins[50]["limit_value"], 1000)
        self.assertEqual(lb_coins[250]["limit_type"], "max_amount")
        self.assertEqual(lb_coins[250]["limit_value"], 5000)
        self.assertEqual(lb_coins[100]["limit_type"], "delegated_to_authority")
        self.assertEqual(lb_coins[500]["limit_type"], "delegated_to_authority")
        self.assertTrue(check_payment("LB", "LBP", [("coin", 50, 20)], DB_PATH)["valid"])
        self.assertFalse(check_payment("LB", "LBP", [("coin", 50, 21)], DB_PATH)["valid"])
        self.assertTrue(check_payment("LB", "LBP", [("coin", 250, 20)], DB_PATH)["valid"])
        self.assertFalse(check_payment("LB", "LBP", [("coin", 250, 21)], DB_PATH)["valid"])

        # MV: 0.01 MVR max_amount 1 (100 coins); >=0.05 MVR max_count 50
        mv_coins = {float(r["denomination"]): r for r in load_rule("mv") if r["instrument_type"] == "coin"}
        self.assertEqual(mv_coins[0.01]["limit_type"], "max_amount")
        self.assertEqual(mv_coins[0.01]["limit_value"], 1)
        self.assertTrue(check_payment("MV", "MVR", [("coin", 0.01, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("MV", "MVR", [("coin", 0.01, 101)], DB_PATH)["valid"])
        self.assertTrue(check_payment("MV", "MVR", [("coin", 0.5, 50)], DB_PATH)["valid"])
        self.assertFalse(check_payment("MV", "MVR", [("coin", 0.5, 51)], DB_PATH)["valid"])

        # MG & MR: coins delegated_to_authority
        mg_coins = [r for r in load_rule("mg") if r["instrument_type"] == "coin"]
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" and r["effective_date"] == "2016-07-29" for r in mg_coins))
        mr_coins = [r for r in load_rule("mr") if r["instrument_type"] == "coin"]
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" and r["effective_date"] == "2024-12-10" for r in mr_coins))

        # OM: mjla.gov.om only (never decree.om or qanoon.om)
        for r in load_rule("om"):
            self.assertIn("mjla.gov.om", r["source_url"])
            self.assertNotIn("decree.om", r["source_url"])
            self.assertNotIn("qanoon.om", r["source_url"])

        # MW & PA effective dates
        self.assertTrue(all(r["effective_date"] == "2019-04-01" for r in load_rule("mw")))
        self.assertTrue(all(r["effective_date"] == "1972-09-01" for r in load_rule("pa")))

        # Batch 5 baseline invariants (superseded in exact equality by Batch 6 below)
        cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
        ps = cov["provenance_summary"]
        tiers = ps["rules_by_verification_tier"]
        self.assertGreaterEqual(ps["direct_files_gold_tier"], 147)
        self.assertGreaterEqual(tiers["primary_statute_verbatim"]["count"], 1764)
        self.assertEqual(tiers["monetary_treaty"]["count"], 79)
        self.assertLessEqual(tiers["central_bank_official"]["count"], 6)
        self.assertLessEqual(tiers["secondary_compilation"]["count"], 112)

    def test_v100_batch6_statute_upgrades(self) -> None:
        from examples.check_payment import check_payment

        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # 7 newly promoted Gold Tier files: 100% primary_statute_verbatim
        for code in ("ir", "pg", "py", "tm", "tn", "vu", "ye"):
            rows = load_rule(code)
            self.assertTrue(all(r["verification_tier"] == "primary_statute_verbatim" for r in rows), f"{code} not Gold Tier")

        # PG: Central Banking Act 2000 s. 63(1)(b)(iii) (<20t -> K2.00) & (ii) (20t..<K10 -> K10.00)
        pg_coins = {float(r["denomination"]): r for r in load_rule("pg") if r["instrument_type"] == "coin"}
        self.assertTrue(all(r["effective_date"] == "2000-06-16" for r in load_rule("pg")))
        for d in (0.05, 0.1):
            self.assertEqual(pg_coins[d]["limit_type"], "max_amount")
            self.assertEqual(pg_coins[d]["limit_value"], 2)
            self.assertEqual(pg_coins[d]["limit_group"], "tier_under_20t")
        for d in (0.2, 0.5, 1.0):
            self.assertEqual(pg_coins[d]["limit_type"], "max_amount")
            self.assertEqual(pg_coins[d]["limit_value"], 10)
            self.assertEqual(pg_coins[d]["limit_group"], "tier_20t_to_under_10k")
        self.assertTrue(check_payment("PG", "PGK", [("coin", 0.05, 20), ("coin", 0.1, 10)], DB_PATH)["valid"])
        self.assertFalse(check_payment("PG", "PGK", [("coin", 0.05, 21), ("coin", 0.1, 10)], DB_PATH)["valid"])
        self.assertTrue(check_payment("PG", "PGK", [("coin", 1, 10)], DB_PATH)["valid"])
        self.assertFalse(check_payment("PG", "PGK", [("coin", 1, 10), ("coin", 0.2, 1)], DB_PATH)["valid"])

        # VU: Reserve Bank of Vanuatu Act No. 37 of 2025 s. 44(1)(b) (20 coins per denomination)
        vu_coins = [r for r in load_rule("vu") if r["instrument_type"] == "coin"]
        self.assertEqual(len(vu_coins), 5)
        for r in vu_coins:
            self.assertEqual(r["limit_type"], "max_count")
            self.assertEqual(r["limit_value"], 20)
            self.assertEqual(r["limit_unit"], "coins")
            self.assertEqual(r["effective_date"], "2025-12-15")
            self.assertIn("parliament.gov.vu", r["source_url"])
        self.assertTrue(check_payment("VU", "VUV", [("coin", 100, 20)], DB_PATH)["valid"])
        self.assertFalse(check_payment("VU", "VUV", [("coin", 100, 21)], DB_PATH)["valid"])

        # TN: Dual official BCT PDFs — Loi 58-109 (10–100 millimes capped) & Loi 2016-35 (200m–5 TND delegated)
        tn_coins = {float(r["denomination"]): r for r in load_rule("tn") if r["instrument_type"] == "coin"}
        expected_tn_caps = {0.01: 1, 0.02: 2, 0.05: 5, 0.1: 10}
        for d, cap in expected_tn_caps.items():
            self.assertEqual(tn_coins[d]["limit_type"], "max_amount")
            self.assertEqual(tn_coins[d]["limit_value"], cap)
            self.assertEqual(tn_coins[d]["limit_unit"], "TND")
            self.assertEqual(tn_coins[d]["effective_date"], "1958-11-01")
        for d in (0.2, 0.5, 1.0, 2.0, 5.0):
            self.assertEqual(tn_coins[d]["limit_type"], "delegated_to_authority")
            self.assertEqual(tn_coins[d]["effective_date"], "2016-04-29")
        self.assertTrue(check_payment("TN", "TND", [("coin", 0.1, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("TN", "TND", [("coin", 0.1, 101)], DB_PATH)["valid"])

        # IR, PY, TM, YE: Primary-statute metadata & limits
        ir_rows = load_rule("ir")
        self.assertEqual(len(ir_rows), 13)
        self.assertTrue(all(r["limit_type"] == "unlimited" and r["effective_date"] == "2024-05-27" and "media.dotic.ir" in r["source_url"] for r in ir_rows))
        py_rows = load_rule("py")
        self.assertEqual(len(py_rows), 10)
        self.assertTrue(all(r["limit_type"] == "unlimited" and r["effective_date"] == "1995-06-29" and "bacn.gov.py" in r["source_url"] for r in py_rows))
        tm_rows = load_rule("tm")
        self.assertEqual(len(tm_rows), 14)
        self.assertTrue(all(r["limit_type"] == "unlimited" and r["effective_date"] == "2011-03-25" and "bp.gov.tm" in r["source_url"] for r in tm_rows))
        ye_rows = load_rule("ye")
        self.assertEqual(len(ye_rows), 10)
        self.assertTrue(all(r["limit_type"] == "unlimited" and r["effective_date"] == "2000-06-25" and "cby-ye.com" in r["source_url"] for r in ye_rows))

        # ER, KP: Honestly retained at secondary_compilation (26 rules total; SO promoted in Batch 7)
        sec_total = 0
        for code in ("er", "kp"):
            rows = load_rule(code)
            self.assertTrue(all(r["verification_tier"] == "secondary_compilation" for r in rows), f"{code} unexpectedly promoted")
            sec_total += len(rows)
        self.assertLessEqual(sec_total, 30)
        self.assertTrue(all(r["effective_date"] == "1997-03-10" for r in load_rule("er")))

        # Batch 6 baseline invariants (superseded in exact equality by Batch 7 below)
        cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
        ps = cov["provenance_summary"]
        tiers = ps["rules_by_verification_tier"]
        self.assertGreaterEqual(ps["direct_files_gold_tier"], 154)
        self.assertGreaterEqual(tiers["primary_statute_verbatim"]["count"], 1846)
        self.assertEqual(tiers["monetary_treaty"]["count"], 79)
        self.assertLessEqual(tiers["central_bank_official"]["count"], 6)
        self.assertLessEqual(tiers["secondary_compilation"]["count"], 30)
        self.assertGreaterEqual(ps["deep_url_rules"], 1957)
        self.assertEqual(ps["effective_date_rules"], 1961)
        self.assertEqual(ps["unverified_numeric_caps"], 0)

    def test_v100_batch7_remaining4_audit(self) -> None:
        from examples.check_payment import check_payment

        def load_rule(code: str) -> list[dict]:
            return json.loads((ROOT / "data" / "rules" / f"{code}.json").read_text(encoding="utf-8"))

        # CV: all 11 rules Gold Tier on boe.incv.cv; 6 coins verified from 1994 BO6 SUP1 PDF (Artigo 5.º, 100x face value)
        cv_rows = load_rule("cv")
        self.assertEqual(len(cv_rows), 11)
        self.assertTrue(
            all(r["verification_tier"] == "primary_statute_verbatim" and "boe.incv.cv" in r["source_url"] for r in cv_rows)
        )
        cv_coins = [r for r in cv_rows if r["instrument_type"] == "coin"]
        self.assertEqual(len(cv_coins), 6)
        expected_cv_caps = {1: 100, 5: 500, 10: 1000, 20: 2000, 50: 5000, 100: 10000}
        for r in cv_coins:
            self.assertEqual(r["source_url"], "https://boe.incv.cv/Bulletins/Download/11400")
            self.assertIsNone(r["archive_url"])
            self.assertEqual(r["effective_date"], "1994-02-10")
            self.assertIn("Artigo 5.º", r["legal_basis"])
            self.assertEqual(r["limit_type"], "max_amount")
            self.assertEqual(r["limit_value"], expected_cv_caps[int(r["denomination"])])
            self.assertEqual(r["limit_unit"], "CVE")
        self.assertTrue(check_payment("CV", "CVE", [("coin", 100, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("CV", "CVE", [("coin", 100, 101)], DB_PATH)["valid"])
        self.assertTrue(check_payment("CV", "CVE", [("coin", 1, 100)], DB_PATH)["valid"])
        self.assertFalse(check_payment("CV", "CVE", [("coin", 1, 101)], DB_PATH)["valid"])

        # SO: all 4 rules Gold Tier from CBS Act Law No. 130 PDF + Wayback 20251130095526; coins delegated under Art. 21(2)(a)
        so_rows = load_rule("so")
        self.assertEqual(len(so_rows), 4)
        so_url = "https://centralbank.gov.so/wp-content/uploads/2025/08/Central-Bank-of-Somalia-Act-Law-No.-130-1.pdf"
        so_arch = "https://web.archive.org/web/20251130095526/" + so_url
        for r in so_rows:
            self.assertEqual(r["verification_tier"], "primary_statute_verbatim")
            self.assertEqual(r["source_url"], so_url)
            self.assertEqual(r["archive_url"], so_arch)
            self.assertEqual(r["effective_date"], "2012-05-01")
        so_note = next(r for r in so_rows if r["instrument_type"] == "banknote")
        self.assertEqual(so_note["limit_type"], "unlimited")
        so_note_chk = check_payment("SO", "SOS", [("banknote", 1000, 5)], DB_PATH)
        self.assertTrue(so_note_chk["valid"])
        self.assertEqual(so_note_chk["warnings"], [])
        so_coins = [r for r in so_rows if r["instrument_type"] == "coin"]
        self.assertEqual(len(so_coins), 3)
        self.assertTrue(all(r["limit_type"] == "delegated_to_authority" for r in so_coins))
        so_coin_chk = check_payment("SO", "SOS", [("coin", 100, 10)], DB_PATH)
        self.assertTrue(so_coin_chk["valid"])
        self.assertEqual(so_coin_chk["warnings"][0]["code"], "DELEGATED_STATUTORY_LIMIT")

        # ER (12) & KP (14): honestly retained at secondary_compilation (26 total)
        er_rows = load_rule("er")
        self.assertEqual(len(er_rows), 12)
        self.assertTrue(all(r["verification_tier"] == "secondary_compilation" and r["effective_date"] == "1997-03-10" for r in er_rows))
        kp_rows = load_rule("kp")
        self.assertEqual(len(kp_rows), 14)
        self.assertTrue(
            all(r["verification_tier"] == "secondary_compilation" and "Currency Circulation Law" in r["legal_basis"] for r in kp_rows)
        )

        # Batch 7 exact global invariants
        cov = json.loads((ROOT / "dist" / "coverage_matrix.json").read_text(encoding="utf-8"))
        ps = cov["provenance_summary"]
        tiers = ps["rules_by_verification_tier"]
        self.assertEqual(ps["direct_files_gold_tier"], 156)
        self.assertEqual(tiers["primary_statute_verbatim"]["count"], 1856)
        self.assertEqual(tiers["monetary_treaty"]["count"], 79)
        self.assertEqual(tiers["central_bank_official"]["count"], 0)
        self.assertEqual(tiers["secondary_compilation"]["count"], 26)
        self.assertEqual(ps["deep_url_rules"], 1961)
        self.assertEqual(ps["effective_date_rules"], 1961)
        self.assertEqual(ps["archive_url_rules"], 1399)
        self.assertEqual(ps["unverified_numeric_caps"], 0)


if __name__ == "__main__":
    unittest.main()
