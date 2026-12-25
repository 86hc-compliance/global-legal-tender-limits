#!/usr/bin/env python3
"""Compile raw JSON datasets into SQLite, CSV (UTF-8 no BOM), JSON, coverage matrix, and datapackage.json."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RULES_DIR = DATA_DIR / "rules"
DIST_DIR = ROOT / "dist"

SCHEMA_VERSION = "1.0.0"

GENERIC_HOME_SEGMENTS = {
    "en", "en-us", "en-gb", "engl", "eng", "fr", "es", "ar", "de",
    "pt", "zh", "ru", "home", "index.html", "index.php", "default.aspx",
    "main", "web", "site", "english",
}
KNOWN_PORTAL_HOME_PATHS = {
    "/eng/main/main.do",
    "/wps/wcm/connect/en/tcmb+en",
}


def is_shallow_homepage(url: str) -> bool:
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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


DDL = """
PRAGMA foreign_keys = ON;

CREATE TABLE countries (
    code            TEXT PRIMARY KEY,
    alpha3          TEXT,
    numeric_code    TEXT,
    name_en         TEXT NOT NULL,
    name_zh         TEXT NOT NULL,
    parent_code     TEXT REFERENCES countries(code),
    is_subdivision  INTEGER NOT NULL CHECK (is_subdivision IN (0, 1))
);

CREATE TABLE currencies (
    code            TEXT PRIMARY KEY,
    numeric_code    TEXT NOT NULL UNIQUE,
    name_en         TEXT NOT NULL,
    name_zh         TEXT NOT NULL,
    symbol          TEXT NOT NULL,
    minor_unit      INTEGER NOT NULL CHECK (minor_unit BETWEEN 0 AND 4)
);

CREATE TABLE country_currencies (
    jurisdiction_code   TEXT NOT NULL REFERENCES countries(code),
    currency_code       TEXT NOT NULL REFERENCES currencies(code),
    is_primary          INTEGER NOT NULL CHECK (is_primary IN (0, 1)),
    tender_status       TEXT NOT NULL CHECK (tender_status IN ('legal_tender', 'customary_tender', 'subdivision_divergent')),
    notes               TEXT,
    PRIMARY KEY (jurisdiction_code, currency_code)
);

CREATE TABLE rule_inheritance (
    jurisdiction_code        TEXT NOT NULL REFERENCES countries(code),
    currency_code            TEXT NOT NULL REFERENCES currencies(code),
    source_jurisdiction_code TEXT NOT NULL REFERENCES countries(code),
    inheritance_basis        TEXT NOT NULL,
    source_url               TEXT NOT NULL,
    last_verified            TEXT NOT NULL,
    notes                    TEXT,
    PRIMARY KEY (jurisdiction_code, currency_code),
    FOREIGN KEY (jurisdiction_code, currency_code)
        REFERENCES country_currencies(jurisdiction_code, currency_code),
    CHECK (jurisdiction_code <> source_jurisdiction_code)
);

CREATE TABLE legal_tender_rules (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    jurisdiction_code   TEXT NOT NULL REFERENCES countries(code),
    currency_code       TEXT NOT NULL REFERENCES currencies(code),
    instrument_type     TEXT NOT NULL CHECK (instrument_type IN ('banknote', 'coin')),
    denomination        REAL NOT NULL CHECK (denomination > 0),
    denomination_label  TEXT NOT NULL,
    circulation_status  TEXT NOT NULL CHECK (circulation_status IN ('circulating', 'withdrawn_still_legal_tender', 'commemorative_legal_tender', 'demonetized')),
    limit_type          TEXT NOT NULL CHECK (limit_type IN ('unlimited', 'max_amount', 'max_count', 'not_legal_tender', 'delegated_to_authority')),
    limit_scope         TEXT NOT NULL CHECK (limit_scope IN ('per_denomination', 'per_transaction_total', 'none')),
    limit_group         TEXT,
    limit_value         REAL CHECK (limit_value IS NULL OR limit_value > 0),
    limit_unit          TEXT,
    legal_basis         TEXT NOT NULL,
    verification_tier   TEXT NOT NULL CHECK (verification_tier IN ('primary_statute_verbatim', 'monetary_treaty', 'central_bank_official', 'secondary_compilation')),
    effective_date      TEXT,
    legal_excerpt       TEXT,
    source_url          TEXT NOT NULL,
    last_verified       TEXT NOT NULL,
    notes               TEXT,
    archive_url         TEXT,
    reviewed_by         TEXT,
    review_date         TEXT,
    CHECK (
        (limit_scope = 'per_transaction_total' AND limit_group IS NOT NULL)
        OR (limit_scope IN ('per_denomination', 'none') AND limit_group IS NULL)
    ),
    UNIQUE (jurisdiction_code, currency_code, instrument_type, denomination),
    FOREIGN KEY (jurisdiction_code, currency_code)
        REFERENCES country_currencies(jurisdiction_code, currency_code)
);

CREATE TABLE cash_acceptance_policies (
    jurisdiction_code                  TEXT NOT NULL REFERENCES countries(code),
    currency_code                      TEXT NOT NULL REFERENCES currencies(code),
    policy_status                      TEXT NOT NULL CHECK (policy_status IN ('in_force', 'enacted_pending')),
    retail_cash_mandatory              TEXT NOT NULL CHECK (retail_cash_mandatory IN ('mandatory', 'mandatory_with_exemptions', 'contractual_opt_out_allowed', 'sector_specific')),
    retail_cash_mandatory_cap_amount   REAL CHECK (retail_cash_mandatory_cap_amount IS NULL OR retail_cash_mandatory_cap_amount > 0),
    retail_cash_mandatory_cap_currency TEXT REFERENCES currencies(code),
    aml_cash_limit_amount              REAL CHECK (aml_cash_limit_amount IS NULL OR aml_cash_limit_amount > 0),
    aml_cash_limit_currency            TEXT REFERENCES currencies(code),
    aml_cash_limit_operator            TEXT CHECK (aml_cash_limit_operator IS NULL OR aml_cash_limit_operator IN ('lt', 'lte')),
    aml_cash_limit_scope               TEXT NOT NULL CHECK (aml_cash_limit_scope IN ('b2c_and_b2b', 'b2c_only', 'b2b_only', 'p2p_and_business', 'sector_specific', 'none')),
    effective_date                     TEXT,
    legal_basis                        TEXT NOT NULL,
    source_url                         TEXT NOT NULL,
    last_verified                      TEXT NOT NULL,
    notes                              TEXT,
    archive_url                        TEXT,
    reviewed_by                        TEXT,
    review_date                        TEXT,
    PRIMARY KEY (jurisdiction_code, currency_code),
    FOREIGN KEY (jurisdiction_code, currency_code)
        REFERENCES country_currencies(jurisdiction_code, currency_code)
);

CREATE INDEX idx_countries_parent
    ON countries(parent_code);
CREATE INDEX idx_country_currencies_currency
    ON country_currencies(currency_code);
CREATE INDEX idx_inheritance_source
    ON rule_inheritance(source_jurisdiction_code, currency_code);
CREATE INDEX idx_rules_jurisdiction
    ON legal_tender_rules(jurisdiction_code);
CREATE INDEX idx_rules_currency
    ON legal_tender_rules(currency_code);
CREATE INDEX idx_rules_limit_type
    ON legal_tender_rules(limit_type);
CREATE INDEX idx_rules_limit_group
    ON legal_tender_rules(jurisdiction_code, currency_code, limit_group);

CREATE VIEW v_legal_tender_full AS
SELECT
    r.id,
    r.jurisdiction_code,
    c.name_en AS jurisdiction_name_en,
    c.name_zh AS jurisdiction_name_zh,
    c.alpha3 AS jurisdiction_alpha3,
    c.numeric_code AS jurisdiction_numeric_code,
    c.parent_code AS parent_country_code,
    p.name_en AS parent_country_name_en,
    p.name_zh AS parent_country_name_zh,
    c.is_subdivision,
    r.currency_code,
    cur.numeric_code AS currency_numeric_code,
    cur.name_en AS currency_name_en,
    cur.name_zh AS currency_name_zh,
    cur.symbol AS currency_symbol,
    cur.minor_unit AS currency_minor_unit,
    cc.is_primary AS is_primary_currency,
    cc.tender_status,
    r.instrument_type,
    r.denomination,
    r.denomination_label,
    r.circulation_status,
    r.limit_type,
    r.limit_scope,
    r.limit_group,
    r.limit_value,
    r.limit_unit,
    r.legal_basis,
    r.verification_tier,
    r.effective_date,
    r.legal_excerpt,
    r.source_url,
    r.last_verified,
    r.notes,
    r.archive_url,
    r.reviewed_by,
    r.review_date
FROM legal_tender_rules r
JOIN countries c
    ON r.jurisdiction_code = c.code
LEFT JOIN countries p
    ON c.parent_code = p.code
JOIN currencies cur
    ON r.currency_code = cur.code
JOIN country_currencies cc
    ON r.jurisdiction_code = cc.jurisdiction_code
   AND r.currency_code = cc.currency_code
ORDER BY
    r.jurisdiction_code,
    r.currency_code,
    r.instrument_type,
    r.denomination;

CREATE VIEW v_legal_tender_effective AS
SELECT
    jurisdiction_code,
    jurisdiction_name_en,
    jurisdiction_name_zh,
    currency_code,
    currency_symbol,
    currency_minor_unit,
    is_primary_currency,
    tender_status,
    rule_origin,
    inherited_from_code,
    inheritance_basis,
    inheritance_source_url,
    instrument_type,
    denomination,
    denomination_label,
    circulation_status,
    limit_type,
    limit_scope,
    limit_group,
    limit_value,
    limit_unit,
    legal_basis,
    verification_tier,
    effective_date,
    legal_excerpt,
    source_url,
    last_verified,
    notes,
    archive_url,
    reviewed_by,
    review_date
FROM (
    SELECT
        r.jurisdiction_code,
        c.name_en AS jurisdiction_name_en,
        c.name_zh AS jurisdiction_name_zh,
        r.currency_code,
        cur.symbol AS currency_symbol,
        cur.minor_unit AS currency_minor_unit,
        cc.is_primary AS is_primary_currency,
        cc.tender_status,
        'direct' AS rule_origin,
        NULL AS inherited_from_code,
        NULL AS inheritance_basis,
        NULL AS inheritance_source_url,
        r.instrument_type,
        r.denomination,
        r.denomination_label,
        r.circulation_status,
        r.limit_type,
        r.limit_scope,
        r.limit_group,
        r.limit_value,
        r.limit_unit,
        r.legal_basis,
        r.verification_tier,
        r.effective_date,
        r.legal_excerpt,
        r.source_url,
        r.last_verified,
        r.notes,
        r.archive_url,
        r.reviewed_by,
        r.review_date
    FROM legal_tender_rules r
    JOIN countries c ON r.jurisdiction_code = c.code
    JOIN currencies cur ON r.currency_code = cur.code
    JOIN country_currencies cc
      ON r.jurisdiction_code = cc.jurisdiction_code
     AND r.currency_code = cc.currency_code

    UNION ALL

    SELECT
        inh.jurisdiction_code,
        c.name_en AS jurisdiction_name_en,
        c.name_zh AS jurisdiction_name_zh,
        inh.currency_code,
        cur.symbol AS currency_symbol,
        cur.minor_unit AS currency_minor_unit,
        cc.is_primary AS is_primary_currency,
        cc.tender_status,
        'inherited' AS rule_origin,
        inh.source_jurisdiction_code AS inherited_from_code,
        inh.inheritance_basis,
        inh.source_url AS inheritance_source_url,
        r.instrument_type,
        r.denomination,
        r.denomination_label,
        r.circulation_status,
        r.limit_type,
        r.limit_scope,
        r.limit_group,
        r.limit_value,
        r.limit_unit,
        r.legal_basis,
        r.verification_tier,
        r.effective_date,
        r.legal_excerpt,
        r.source_url,
        r.last_verified,
        r.notes,
        r.archive_url,
        r.reviewed_by,
        r.review_date
    FROM rule_inheritance inh
    JOIN legal_tender_rules r
      ON r.jurisdiction_code = inh.source_jurisdiction_code
     AND r.currency_code = inh.currency_code
    JOIN countries c ON inh.jurisdiction_code = c.code
    JOIN currencies cur ON inh.currency_code = cur.code
    JOIN country_currencies cc
      ON inh.jurisdiction_code = cc.jurisdiction_code
     AND inh.currency_code = cc.currency_code
)
ORDER BY
    jurisdiction_code,
    currency_code,
    instrument_type,
    denomination;

CREATE VIEW v_cash_policies_full AS
SELECT
    p.jurisdiction_code,
    c.name_en AS jurisdiction_name_en,
    c.name_zh AS jurisdiction_name_zh,
    p.currency_code,
    cur.name_en AS currency_name_en,
    cur.symbol AS currency_symbol,
    p.policy_status,
    p.retail_cash_mandatory,
    p.retail_cash_mandatory_cap_amount,
    p.retail_cash_mandatory_cap_currency,
    p.aml_cash_limit_amount,
    p.aml_cash_limit_currency,
    p.aml_cash_limit_operator,
    p.aml_cash_limit_scope,
    p.effective_date,
    p.legal_basis,
    p.source_url,
    p.last_verified,
    p.notes,
    p.archive_url,
    p.reviewed_by,
    p.review_date
FROM cash_acceptance_policies p
JOIN countries c ON p.jurisdiction_code = c.code
JOIN currencies cur ON p.currency_code = cur.code
ORDER BY p.jurisdiction_code, p.currency_code;

CREATE VIEW v_jurisdiction_coverage AS
WITH direct_cnt AS (
    SELECT jurisdiction_code, COUNT(*) AS cnt
    FROM legal_tender_rules
    GROUP BY jurisdiction_code
),
inh_cnt AS (
    SELECT inh.jurisdiction_code, COUNT(*) AS cnt,
           GROUP_CONCAT(DISTINCT inh.source_jurisdiction_code) AS inherited_sources
    FROM rule_inheritance inh
    JOIN legal_tender_rules r
      ON r.jurisdiction_code = inh.source_jurisdiction_code
     AND r.currency_code = inh.currency_code
    GROUP BY inh.jurisdiction_code
),
cc_cnt AS (
    SELECT jurisdiction_code, COUNT(*) AS cnt,
           GROUP_CONCAT(currency_code, ',') AS currencies
    FROM country_currencies
    GROUP BY jurisdiction_code
),
pol_cnt AS (
    SELECT jurisdiction_code, COUNT(*) AS cnt
    FROM cash_acceptance_policies
    GROUP BY jurisdiction_code
),
child_direct AS (
    SELECT DISTINCT c.parent_code AS jurisdiction_code
    FROM countries c
    JOIN legal_tender_rules r ON r.jurisdiction_code = c.code
    WHERE c.parent_code IS NOT NULL
      AND c.is_subdivision = 1
),
direct_tier AS (
    SELECT jurisdiction_code,
           MAX(CASE verification_tier
               WHEN 'primary_statute_verbatim' THEN 4
               WHEN 'monetary_treaty' THEN 3
               WHEN 'central_bank_official' THEN 2
               WHEN 'secondary_compilation' THEN 1
               ELSE 0
           END) AS rank_val
    FROM legal_tender_rules
    GROUP BY jurisdiction_code
),
inh_tier AS (
    SELECT inh.jurisdiction_code,
           MAX(CASE r.verification_tier
               WHEN 'primary_statute_verbatim' THEN 4
               WHEN 'monetary_treaty' THEN 3
               WHEN 'central_bank_official' THEN 2
               WHEN 'secondary_compilation' THEN 1
               ELSE 0
           END) AS rank_val
    FROM rule_inheritance inh
    JOIN legal_tender_rules r
      ON r.jurisdiction_code = inh.source_jurisdiction_code
     AND r.currency_code = inh.currency_code
    GROUP BY inh.jurisdiction_code
),
child_tier AS (
    SELECT c.parent_code AS jurisdiction_code,
           MAX(CASE r.verification_tier
               WHEN 'primary_statute_verbatim' THEN 4
               WHEN 'monetary_treaty' THEN 3
               WHEN 'central_bank_official' THEN 2
               WHEN 'secondary_compilation' THEN 1
               ELSE 0
           END) AS rank_val
    FROM countries c
    JOIN legal_tender_rules r ON r.jurisdiction_code = c.code
    WHERE c.parent_code IS NOT NULL
      AND c.is_subdivision = 1
    GROUP BY c.parent_code
)
SELECT
    c.code AS jurisdiction_code,
    c.name_en,
    c.name_zh,
    c.parent_code,
    c.is_subdivision,
    COALESCE(cc.cnt, 0) AS currency_count,
    cc.currencies,
    COALESCE(d.cnt, 0) AS direct_rule_count,
    COALESCE(i.cnt, 0) AS inherited_rule_count,
    COALESCE(d.cnt, 0) + COALESCE(i.cnt, 0) AS effective_rule_count,
    i.inherited_sources,
    CASE WHEN COALESCE(p.cnt, 0) > 0 THEN 1 ELSE 0 END AS has_cash_policy,
    CASE COALESCE(dt.rank_val, 0)
        WHEN 4 THEN 'primary_statute_verbatim'
        WHEN 3 THEN 'monetary_treaty'
        WHEN 2 THEN 'central_bank_official'
        WHEN 1 THEN 'secondary_compilation'
        ELSE NULL
    END AS direct_verification_tier,
    CASE MAX(COALESCE(dt.rank_val, 0), COALESCE(it.rank_val, 0), COALESCE(ct.rank_val, 0))
        WHEN 4 THEN 'primary_statute_verbatim'
        WHEN 3 THEN 'monetary_treaty'
        WHEN 2 THEN 'central_bank_official'
        WHEN 1 THEN 'secondary_compilation'
        ELSE NULL
    END AS highest_verification_tier,
    CASE
        WHEN COALESCE(d.cnt, 0) > 0 THEN 'direct_rules'
        WHEN COALESCE(i.cnt, 0) > 0 THEN 'inherited_from_union'
        WHEN cd.jurisdiction_code IS NOT NULL THEN 'covered_by_subdivisions'
        WHEN COALESCE(cc.cnt, 0) = 0 THEN 'no_universal_currency'
        ELSE 'pending_research'
    END AS coverage_status
FROM countries c
LEFT JOIN direct_cnt d ON d.jurisdiction_code = c.code
LEFT JOIN inh_cnt i ON i.jurisdiction_code = c.code
LEFT JOIN cc_cnt cc ON cc.jurisdiction_code = c.code
LEFT JOIN pol_cnt p ON p.jurisdiction_code = c.code
LEFT JOIN child_direct cd ON cd.jurisdiction_code = c.code
LEFT JOIN direct_tier dt ON dt.jurisdiction_code = c.code
LEFT JOIN inh_tier it ON it.jurisdiction_code = c.code
LEFT JOIN child_tier ct ON ct.jurisdiction_code = c.code
ORDER BY c.code;
"""

CSV_INT_COLS = {"id", "is_subdivision", "is_primary_currency", "currency_minor_unit"}
CSV_NUM_COLS = {"denomination", "limit_value", "retail_cash_mandatory_cap_amount", "aml_cash_limit_amount"}
CSV_DATE_COLS = {"effective_date", "last_verified", "review_date"}


def _frictionless_table_schema(columns: list[str]) -> dict[str, Any]:
    fields = []
    for col in columns:
        if col in CSV_INT_COLS:
            ftype = "integer"
        elif col in CSV_NUM_COLS:
            ftype = "number"
        elif col in CSV_DATE_COLS:
            ftype = "date"
        else:
            ftype = "string"
        fields.append({"name": col, "type": ftype})
    return {"fields": fields}


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def export_csv(path: Path, cursor: sqlite3.Cursor) -> tuple[int, list[str]]:
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row[col] for col in columns])
    return len(rows), columns


def main() -> int:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    sqlite_path = DIST_DIR / "legal_tender.sqlite"
    csv_direct_path = DIST_DIR / "legal_tender_full.csv"
    csv_eff_path = DIST_DIR / "legal_tender_effective.csv"
    csv_pol_path = DIST_DIR / "cash_acceptance_policies.csv"
    cov_path = DIST_DIR / "coverage_matrix.json"
    json_path = DIST_DIR / "legal_tender_full.json"

    countries = load_json(DATA_DIR / "countries.json")
    currencies = load_json(DATA_DIR / "currencies.json")
    country_currencies = load_json(DATA_DIR / "country_currencies.json")
    inheritance = load_json(DATA_DIR / "rule_inheritance.json")
    cash_policies = load_json(DATA_DIR / "cash_acceptance_policies.json")

    rule_files = sorted(RULES_DIR.glob("*.json"))
    all_rules: list[dict[str, Any]] = []
    direct_files_gold_tier = 0
    for rf in rule_files:
        rf_rows = load_json(rf)
        all_rules.extend(rf_rows)
        if rf_rows and all(r["verification_tier"] in {"primary_statute_verbatim", "monetary_treaty"} for r in rf_rows):
            direct_files_gold_tier += 1

    if sqlite_path.exists():
        sqlite_path.unlink()

    conn = sqlite3.connect(sqlite_path)
    try:
        conn.row_factory = sqlite3.Row
        conn.executescript(DDL)
        conn.execute("PRAGMA foreign_keys = ON;")

        roots = [c for c in countries if c["parent_code"] is None]
        children = [c for c in countries if c["parent_code"] is not None]
        conn.executemany(
            """
            INSERT INTO countries
                (code, alpha3, numeric_code, name_en, name_zh, parent_code, is_subdivision)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (c["code"], c["alpha3"], c["numeric_code"], c["name_en"], c["name_zh"], c["parent_code"], int(bool(c["is_subdivision"])))
                for c in (roots + children)
            ],
        )

        conn.executemany(
            """
            INSERT INTO currencies (code, numeric_code, name_en, name_zh, symbol, minor_unit)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (cur["code"], cur["numeric_code"], cur["name_en"], cur["name_zh"], cur["symbol"], cur["minor_unit"])
                for cur in currencies
            ],
        )

        conn.executemany(
            """
            INSERT INTO country_currencies (jurisdiction_code, currency_code, is_primary, tender_status, notes)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (cc["jurisdiction_code"], cc["currency_code"], int(bool(cc["is_primary"])), cc["tender_status"], cc.get("notes"))
                for cc in country_currencies
            ],
        )

        conn.executemany(
            """
            INSERT INTO rule_inheritance
                (jurisdiction_code, currency_code, source_jurisdiction_code, inheritance_basis, source_url, last_verified, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (i["jurisdiction_code"], i["currency_code"], i["source_jurisdiction_code"], i["inheritance_basis"], i["source_url"], i["last_verified"], i.get("notes"))
                for i in inheritance
            ],
        )

        conn.executemany(
            """
            INSERT INTO legal_tender_rules (
                jurisdiction_code, currency_code, instrument_type, denomination, denomination_label, circulation_status,
                limit_type, limit_scope, limit_group, limit_value, limit_unit,
                legal_basis, verification_tier, effective_date, legal_excerpt, source_url, last_verified, notes,
                archive_url, reviewed_by, review_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r["jurisdiction_code"], r["currency_code"], r["instrument_type"], r["denomination"], r["denomination_label"], r["circulation_status"],
                    r["limit_type"], r["limit_scope"], r["limit_group"], r["limit_value"], r["limit_unit"],
                    r["legal_basis"], r["verification_tier"], r["effective_date"], r["legal_excerpt"], r["source_url"], r["last_verified"], r.get("notes"),
                    r.get("archive_url"), r.get("reviewed_by"), r.get("review_date"),
                )
                for r in all_rules
            ],
        )

        conn.executemany(
            """
            INSERT INTO cash_acceptance_policies (
                jurisdiction_code, currency_code, policy_status, retail_cash_mandatory,
                retail_cash_mandatory_cap_amount, retail_cash_mandatory_cap_currency,
                aml_cash_limit_amount, aml_cash_limit_currency, aml_cash_limit_operator, aml_cash_limit_scope,
                effective_date, legal_basis, source_url, last_verified, notes,
                archive_url, reviewed_by, review_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    p["jurisdiction_code"], p["currency_code"], p["policy_status"], p["retail_cash_mandatory"],
                    p.get("retail_cash_mandatory_cap_amount"), p.get("retail_cash_mandatory_cap_currency"),
                    p["aml_cash_limit_amount"], p["aml_cash_limit_currency"], p.get("aml_cash_limit_operator"), p["aml_cash_limit_scope"],
                    p["effective_date"], p["legal_basis"], p["source_url"], p["last_verified"], p.get("notes"),
                    p.get("archive_url"), p.get("reviewed_by"), p.get("review_date"),
                )
                for p in cash_policies
            ],
        )

        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise RuntimeError(f"SQLite foreign_key_check failed: {fk_violations}")

        conn.commit()

        # Export CSVs (UTF-8 without BOM)
        n_direct, cols_direct = export_csv(csv_direct_path, conn.execute("SELECT * FROM v_legal_tender_full;"))
        n_eff, cols_eff = export_csv(csv_eff_path, conn.execute("SELECT * FROM v_legal_tender_effective;"))
        n_pol, cols_pol = export_csv(csv_pol_path, conn.execute("SELECT * FROM v_cash_policies_full;"))

        # Load view dicts for JSON bundles
        full_rows = [dict(r) for r in conn.execute("SELECT * FROM v_legal_tender_full;").fetchall()]
        for item in full_rows:
            item["is_subdivision"] = bool(item["is_subdivision"])
            item["is_primary_currency"] = bool(item["is_primary_currency"])

        eff_rows = [dict(r) for r in conn.execute("SELECT * FROM v_legal_tender_effective;").fetchall()]
        for item in eff_rows:
            item["is_primary_currency"] = bool(item["is_primary_currency"])

        cov_rows = [dict(r) for r in conn.execute("SELECT * FROM v_jurisdiction_coverage;").fetchall()]
        for item in cov_rows:
            item["is_subdivision"] = bool(item["is_subdivision"])
            item["has_cash_policy"] = bool(item["has_cash_policy"])
    finally:
        conn.close()

    # Coverage & provenance summary
    status_counter = Counter(r["coverage_status"] for r in cov_rows)
    currencies_covered = len({r["currency_code"] for r in all_rules})
    total_rules = len(all_rules)
    tier_order = ("primary_statute_verbatim", "monetary_treaty", "central_bank_official", "secondary_compilation")
    rule_tier_counter = Counter(r["verification_tier"] for r in all_rules)
    circ_counter = Counter(r["circulation_status"] for r in all_rules)
    jur_tier_counter = Counter(r["highest_verification_tier"] for r in cov_rows if r["highest_verification_tier"] is not None)
    deep_url_rules = sum(1 for r in all_rules if not is_shallow_homepage(r["source_url"]))
    effective_date_rules = sum(1 for r in all_rules if r["effective_date"] is not None)
    archive_url_rules = sum(1 for r in all_rules if r.get("archive_url") is not None)
    peer_reviewed_rules = sum(1 for r in all_rules if r.get("reviewed_by") is not None)
    unverified_numeric_caps = sum(
        1 for r in all_rules
        if r["limit_type"] in {"max_amount", "max_count", "not_legal_tender"}
        and r["verification_tier"] == "secondary_compilation"
    )
    deep_cash_policies = sum(1 for p in cash_policies if not is_shallow_homepage(p["source_url"]))
    cash_policies_deep_ratio = round(deep_cash_policies / len(cash_policies) * 100.0, 2) if cash_policies else 0.0

    provenance_summary = {
        "rules_by_verification_tier": {
            t: {
                "count": rule_tier_counter[t],
                "pct": round(rule_tier_counter[t] / total_rules * 100.0, 2) if total_rules else 0.0,
            }
            for t in tier_order
        },
        "circulation_status_counts": {
            cs: circ_counter[cs]
            for cs in ("circulating", "withdrawn_still_legal_tender", "commemorative_legal_tender", "demonetized")
        },
        "jurisdictions_by_highest_tier": {t: jur_tier_counter[t] for t in tier_order},
        "direct_files_total": len(rule_files),
        "direct_files_gold_tier": direct_files_gold_tier,
        "unverified_numeric_caps": unverified_numeric_caps,
        "deep_url_rules": deep_url_rules,
        "deep_url_ratio_pct": round(deep_url_rules / total_rules * 100.0, 2) if total_rules else 0.0,
        "effective_date_rules": effective_date_rules,
        "effective_date_ratio_pct": round(effective_date_rules / total_rules * 100.0, 2) if total_rules else 0.0,
        "cash_policies_deep_url_ratio_pct": cash_policies_deep_ratio,
        "archive_url_rules": archive_url_rules,
        "peer_reviewed_rules": peer_reviewed_rules,
    }

    cov_payload = {
        "schema_version": SCHEMA_VERSION,
        "summary": {
            "total_jurisdictions": len(cov_rows),
            "direct_rules": status_counter["direct_rules"],
            "inherited_from_union": status_counter["inherited_from_union"],
            "covered_by_subdivisions": status_counter["covered_by_subdivisions"],
            "covered_total": status_counter["direct_rules"] + status_counter["inherited_from_union"] + status_counter["covered_by_subdivisions"],
            "no_universal_currency": status_counter["no_universal_currency"],
            "pending_research": status_counter["pending_research"],
            "currencies_total": len(currencies),
            "currencies_covered": currencies_covered,
            "with_cash_policy": sum(1 for r in cov_rows if r["has_cash_policy"]),
        },
        "provenance_summary": provenance_summary,
        "jurisdictions": cov_rows,
    }
    with cov_path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(cov_payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    # Merged JSON bundle (now includes v_legal_tender_effective matching counts.effective_rule_rows)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "counts": {
            "countries": len(countries),
            "currencies": len(currencies),
            "country_currencies": len(country_currencies),
            "rule_inheritance": len(inheritance),
            "legal_tender_rules": len(all_rules),
            "effective_rule_rows": len(eff_rows),
            "cash_acceptance_policies": len(cash_policies),
            "rule_files": len(rule_files),
        },
        "coverage_summary": cov_payload["summary"],
        "provenance_summary": provenance_summary,
        "countries": countries,
        "currencies": currencies,
        "country_currencies": country_currencies,
        "rule_inheritance": inheritance,
        "legal_tender_rules": all_rules,
        "cash_acceptance_policies": cash_policies,
        "v_legal_tender_full": full_rows,
        "v_legal_tender_effective": eff_rows,
    }
    with json_path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    # Deterministic SHA-256 manifest for compiled dist/ artifacts
    dist_artifacts = sorted(
        [
            sqlite_path,
            csv_direct_path,
            csv_eff_path,
            csv_pol_path,
            cov_path,
            json_path,
        ],
        key=lambda p: p.name,
    )
    sha_map = {p.name: sha256_file(p) for p in dist_artifacts}
    sha_path = DIST_DIR / "SHA256SUMS.txt"
    sha_lines = [f"{sha_map[p.name]}  {p.name}\n" for p in dist_artifacts]
    sha_path.write_text("".join(sha_lines), encoding="utf-8", newline="\n")

    # Build Frictionless Data Package manifest (datapackage.json)
    resources: list[dict[str, Any]] = [
        {
            "name": "countries",
            "title": "Jurisdictions (ISO 3166-1/2 & Monetary Unions)",
            "description": "All 249 ISO 3166-1 countries/territories plus 10 subdivisions and monetary unions (259 total).",
            "path": "data/countries.json",
            "format": "json",
            "mediatype": "application/json",
            "jsonSchema": "schema/countries.schema.json",
            "rowCount": len(countries),
            "bytes": (DATA_DIR / "countries.json").stat().st_size,
            "hash": f"sha256:{sha256_file(DATA_DIR / 'countries.json')}",
        },
        {
            "name": "currencies",
            "title": "Active Fiat Currencies (ISO 4217)",
            "description": "All 155 active circulating ISO 4217 fiat currencies synchronized to SIX Group List One.",
            "path": "data/currencies.json",
            "format": "json",
            "mediatype": "application/json",
            "jsonSchema": "schema/currencies.schema.json",
            "rowCount": len(currencies),
            "bytes": (DATA_DIR / "currencies.json").stat().st_size,
            "hash": f"sha256:{sha256_file(DATA_DIR / 'currencies.json')}",
        },
        {
            "name": "country_currencies",
            "title": "Jurisdiction–Currency Mappings",
            "description": "Authoritative mapping between jurisdictions and currencies with explicit tender_status.",
            "path": "data/country_currencies.json",
            "format": "json",
            "mediatype": "application/json",
            "jsonSchema": "schema/country_currencies.schema.json",
            "rowCount": len(country_currencies),
            "bytes": (DATA_DIR / "country_currencies.json").stat().st_size,
            "hash": f"sha256:{sha256_file(DATA_DIR / 'country_currencies.json')}",
        },
        {
            "name": "rule_inheritance",
            "title": "Monetary Union & Territory Inheritance Links",
            "description": "Declarative inheritance links mapping union members and territories to their governing rule source.",
            "path": "data/rule_inheritance.json",
            "format": "json",
            "mediatype": "application/json",
            "jsonSchema": "schema/rule_inheritance.schema.json",
            "rowCount": len(inheritance),
            "bytes": (DATA_DIR / "rule_inheritance.json").stat().st_size,
            "hash": f"sha256:{sha256_file(DATA_DIR / 'rule_inheritance.json')}",
        },
        {
            "name": "cash_acceptance_policies",
            "title": "Retail Cash Acceptance & AML Cash Ceilings",
            "description": "Separate policy layer covering merchant cash-acceptance rights, mandatory retail caps, and AML cash limits across 100% of G20.",
            "path": "data/cash_acceptance_policies.json",
            "format": "json",
            "mediatype": "application/json",
            "jsonSchema": "schema/cash_acceptance_policies.schema.json",
            "rowCount": len(cash_policies),
            "bytes": (DATA_DIR / "cash_acceptance_policies.json").stat().st_size,
            "hash": f"sha256:{sha256_file(DATA_DIR / 'cash_acceptance_policies.json')}",
        },
        {
            "name": "legal_tender_full_csv",
            "title": "Direct Statutory Legal Tender Rules (CSV)",
            "description": "Compiled direct denomination-level legal tender acceptance rules (UTF-8 without BOM, LF).",
            "path": "dist/legal_tender_full.csv",
            "format": "csv",
            "mediatype": "text/csv",
            "encoding": "utf-8",
            "schema": _frictionless_table_schema(cols_direct),
            "rowCount": n_direct,
            "bytes": csv_direct_path.stat().st_size,
            "hash": f"sha256:{sha_map[csv_direct_path.name]}",
        },
        {
            "name": "legal_tender_effective_csv",
            "title": "Effective Legal Tender Rules with Inheritance (CSV)",
            "description": "Full effective rule matrix expanding direct rules and monetary union inheritance links (UTF-8 without BOM, LF).",
            "path": "dist/legal_tender_effective.csv",
            "format": "csv",
            "mediatype": "text/csv",
            "encoding": "utf-8",
            "schema": _frictionless_table_schema(cols_eff),
            "rowCount": n_eff,
            "bytes": csv_eff_path.stat().st_size,
            "hash": f"sha256:{sha_map[csv_eff_path.name]}",
        },
        {
            "name": "cash_acceptance_policies_csv",
            "title": "Retail Cash Acceptance & AML Cash Ceilings (CSV)",
            "description": "Compiled retail cash acceptance rights, mandatory ceilings, policy_status, and AML limits with lt/lte operators (UTF-8 without BOM, LF).",
            "path": "dist/cash_acceptance_policies.csv",
            "format": "csv",
            "mediatype": "text/csv",
            "encoding": "utf-8",
            "schema": _frictionless_table_schema(cols_pol),
            "rowCount": n_pol,
            "bytes": csv_pol_path.stat().st_size,
            "hash": f"sha256:{sha_map[csv_pol_path.name]}",
        },
        {
            "name": "legal_tender_sqlite",
            "title": "Normalized Relational SQLite Database",
            "description": "Compiled SQLite database with 6 normalized tables (FKs + CHECKs + indexes) and 4 analytical views.",
            "path": "dist/legal_tender.sqlite",
            "format": "sqlite",
            "mediatype": "application/vnd.sqlite3",
            "bytes": sqlite_path.stat().st_size,
            "hash": f"sha256:{sha_map[sqlite_path.name]}",
        },
        {
            "name": "coverage_matrix",
            "title": "Jurisdiction Coverage & Provenance Matrix (JSON)",
            "description": "Coverage status, highest effective evidence tier, and provenance metrics for all 259 jurisdictions.",
            "path": "dist/coverage_matrix.json",
            "format": "json",
            "mediatype": "application/json",
            "rowCount": len(cov_rows),
            "bytes": cov_path.stat().st_size,
            "hash": f"sha256:{sha_map[cov_path.name]}",
        },
        {
            "name": "legal_tender_full_json",
            "title": "Complete Merged JSON Bundle",
            "description": "All 6 source tables plus expanded v_legal_tender_full and v_legal_tender_effective arrays.",
            "path": "dist/legal_tender_full.json",
            "format": "json",
            "mediatype": "application/json",
            "bytes": json_path.stat().st_size,
            "hash": f"sha256:{sha_map[json_path.name]}",
        },
        {
            "name": "sha256sums",
            "title": "SHA-256 Checksum Manifest",
            "description": "Cryptographic SHA-256 checksums for all 6 compiled artifacts under dist/.",
            "path": "dist/SHA256SUMS.txt",
            "format": "text",
            "mediatype": "text/plain",
            "bytes": sha_path.stat().st_size,
            "hash": f"sha256:{sha256_file(sha_path)}",
        },
    ]

    for rf in rule_files:
        iso_label = rf.stem.upper().replace("_", "-")
        resources.append(
            {
                "name": f"rules_{rf.stem}",
                "title": f"Statutory Rules — {iso_label}",
                "description": f"Denomination-level statutory legal tender rules for {iso_label}.",
                "path": f"data/rules/{rf.name}",
                "format": "json",
                "mediatype": "application/json",
                "jsonSchema": "schema/legal_tender_rules.schema.json",
                "rowCount": len(load_json(rf)),
                "bytes": rf.stat().st_size,
                "hash": f"sha256:{sha256_file(rf)}",
            }
        )

    datapackage = {
        "profile": "data-package",
        "name": "global-legal-tender-limits",
        "title": "Global Legal Tender Limits",
        "version": SCHEMA_VERSION,
        "homepage": "https://github.com/86hc-compliance/global-legal-tender-limits",
        "description": "Authoritative, relationally normalized global dataset of statutory legal tender acceptance limits by jurisdiction, currency, and denomination, plus monetary union inheritance and retail cash / AML policies.",
        "repository": {
            "type": "git",
            "url": "https://github.com/86hc-compliance/global-legal-tender-limits",
        },
        "contributors": [
            {
                "title": "HC BUSINESS LIMITED (86HC Research)",
                "role": "publisher",
                "path": "https://www.wikidata.org/wiki/Q141959265",
            }
        ],
        "licenses": [
            {"name": "CC-BY-4.0", "title": "Creative Commons Attribution 4.0 International (data, schemas, docs)", "path": "https://creativecommons.org/licenses/by/4.0/"},
            {"name": "MIT", "title": "MIT License (scripts, examples, tests, CI)", "path": "https://opensource.org/licenses/MIT"},
        ],
        "keywords": ["legal-tender", "iso-3166", "iso-4217", "central-bank", "currency", "compliance", "aml", "open-data"],
        "resources": resources,
    }
    with (ROOT / "datapackage.json").open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(datapackage, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(f"Build PASSED (v{SCHEMA_VERSION}):")
    print(f"  - SQLite:        {sqlite_path} ({sqlite_path.stat().st_size:,} bytes)")
    print(f"  - Direct CSV:    {csv_direct_path} ({n_direct} rows)")
    print(f"  - Effective CSV: {csv_eff_path} ({n_eff} rows)")
    print(f"  - Policies CSV:  {csv_pol_path} ({n_pol} rows)")
    print(f"  - Coverage JSON: {cov_path} -> {cov_payload['summary']}")
    print(f"  - Provenance:    gold_files={direct_files_gold_tier}/{len(rule_files)}, deep_urls={deep_url_rules}/{total_rules}, eff_dates={effective_date_rules}/{total_rules}, archive_urls={archive_url_rules}/{total_rules}")
    print(f"  - Merged JSON:   {json_path} ({json_path.stat().st_size:,} bytes)")
    print(f"  - SHA256SUMS:    {sha_path} ({len(dist_artifacts)} artifacts)")
    print(f"  - DataPackage:   {ROOT / 'datapackage.json'} ({len(resources)} resources)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
