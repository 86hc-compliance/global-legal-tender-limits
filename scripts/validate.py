#!/usr/bin/env python3
"""Validate all JSON Schemas, relational integrity, and v1.0 legal-quality gates (Gates A–G) for global-legal-tender-limits."""

from __future__ import annotations

import datetime
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schema"
DATA_DIR = ROOT / "data"
RULES_DIR = DATA_DIR / "rules"

GENERIC_HOME_SEGMENTS = {
    "en", "en-us", "en-gb", "engl", "eng", "fr", "es", "ar", "de",
    "pt", "zh", "ru", "home", "index.html", "index.php", "default.aspx",
    "main", "web", "site", "english",
}
KNOWN_PORTAL_HOME_PATHS = {
    "/eng/main/main.do",
    "/wps/wcm/connect/en/tcmb+en",
}
FORBIDDEN_HOSTS = {
    "example.com",
    "www.example.com",
    "example.org",
    "www.example.org",
    "localhost",
    "127.0.0.1",
}
ALL_TIER_HOST_SUFFIX_BANS = (
    ".r2.dev",
)
GOLD_MIRROR_HOST_BANS = {
    "lawphil.net",
    "elischolar.library.yale.edu",
    "suseso.gob.cl",
    "lac.org.na",
    "decree.om",
    "rwandalii.org",
    "tile.loc.gov",
}
ALLOWED_ARCHIVE_HOSTS = {
    "web.archive.org",
    "perma.cc",
    "archive.ph",
    "archive.today",
}
QUOTE_SPAN_RE = re.compile(r'"([^"]+)"|\u201c([^\u201d]+)\u201d|\u300c([^\u300d]+)\u300d|\u00ab([^\u00bb]+)\u00bb')
CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
YEAR_RE = re.compile(r"\b((?:18|19|20)\d{2})\b")
DELEGATED_NUMERIC_CLAIM_RE = re.compile(r"(?:capped at|not exceeding|up to\s+[a-z$£€₹¥]*\s*\d+)", re.I)


def extract_statute_years(legal_basis: str) -> list[int]:
    """Extract primary enactment years from legal_basis (ignoring Rev. Ed. / Revision / Amendment years)."""
    cleaned = re.sub(
        r"(?:Rev\.?\s*Ed\.?|Revision|Consolidated|Amended|Amendment)\s*(?:of\s*)?(?:No\.?\s*\d+\s*)?(?:19|20)\d{2}",
        "",
        legal_basis,
        flags=re.I,
    )
    cleaned = re.sub(r"(?:19|20)\d{2}\s+(?:Revision|Rev\.?\s*Ed\.?)", "", cleaned, flags=re.I)
    return [int(y) for y in YEAR_RE.findall(cleaned) if 1850 <= int(y) <= 2030]


def check_gold_mirror_host(url: str, jurisdiction_code: str) -> str | None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    bare_host = host[4:] if host.startswith("www.") else host
    if bare_host in GOLD_MIRROR_HOST_BANS:
        return f"mirror/non-primary host '{host}' is banned in Gold Tier"
    if "/faqs.aspx" in parsed.path.lower():
        return f"FAQ page '{parsed.path}' is banned in Gold Tier (use central_bank_official or primary statute PDF)"
    if bare_host == "world.moleg.go.kr" and jurisdiction_code != "KR":
        return f"foreign legal mirror '{host}' is banned in Gold Tier for '{jurisdiction_code}'"
    if bare_host == "safe.gov.cn":
        first_seg = parsed.path.lstrip("/").split("/", 1)[0].lower()
        if first_seg and first_seg not in {"en", "safe", "law", "laws", "file"}:
            return f"provincial SAFE mirror '{host}/{first_seg}/' is banned in Gold Tier"
    return None


def check_inner_quote_length(excerpt_text: str) -> str | None:
    spans = [next(g for g in m.groups() if g is not None).strip() for m in QUOTE_SPAN_RE.finditer(excerpt_text)]
    if not spans:
        return "missing paired verbatim quotation span (\"...\", “...”, 「...」, or «...»)"
    longest = max(spans, key=len)
    has_cjk = bool(CJK_RE.search(longest))
    min_len = 12 if has_cjk else 30
    if len(longest) < min_len:
        label = "CJK" if has_cjk else "non-CJK"
        return f"longest quoted span is only {len(longest)} chars ({label} minimum is {min_len})"
    return None


def is_shallow_homepage(url: str) -> bool:
    """Return True if URL points only to a root homepage or generic language portal."""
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


def check_forbidden_source(url: str) -> str | None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host in FORBIDDEN_HOSTS:
        return f"forbidden placeholder host '{host}'"
    if any(host.endswith(sfx) for sfx in ALL_TIER_HOST_SUFFIX_BANS):
        return f"anonymous object-storage mirror host '{host}' is banned across all tiers"
    if host == "wikipedia.org" or host.endswith(".wikipedia.org"):
        return "Wikipedia is not allowed as a primary or secondary statutory citation"
    if host in {"un.org", "www.un.org"} and parsed.path.strip("/") == "":
        return "bare un.org homepage placeholder is not allowed"
    return None


def check_archive_url(url: str) -> str | None:
    host = (urlparse(url).hostname or "").lower()
    if host not in ALLOWED_ARCHIVE_HOSTS:
        return f"archive_url host '{host}' must be one of {sorted(ALLOWED_ARCHIVE_HOSTS)}"
    return None


def build_format_checker() -> FormatChecker:
    """Register explicit date and uri checkers without optional jsonschema extras."""
    checker = FormatChecker()

    @checker.checks("date", ValueError)
    def check_date(value: Any) -> bool:
        if not isinstance(value, str):
            return True
        if len(value) != 10:
            raise ValueError("date must be YYYY-MM-DD")
        datetime.date.fromisoformat(value)
        return True

    @checker.checks("uri", ValueError)
    def check_uri(value: Any) -> bool:
        if not isinstance(value, str):
            return True
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("uri must use http or https scheme with a non-empty host")
        return True

    return checker


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_against_schema(
    data: Any,
    schema_path: Path,
    source_label: str,
    format_checker: FormatChecker,
    errors: list[str],
) -> None:
    schema = load_json(schema_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=format_checker)
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        path_str = ".".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"[SCHEMA] {source_label} at {path_str}: {err.message}")


def main() -> int:
    errors: list[str] = []
    checker = build_format_checker()

    countries = load_json(DATA_DIR / "countries.json")
    currencies = load_json(DATA_DIR / "currencies.json")
    mappings = load_json(DATA_DIR / "country_currencies.json")
    inheritance = load_json(DATA_DIR / "rule_inheritance.json")
    policies = load_json(DATA_DIR / "cash_acceptance_policies.json")
    rule_files = sorted(RULES_DIR.glob("*.json"))

    if not rule_files:
        errors.append(f"[FILES] No rule JSON files found in {RULES_DIR}")

    # 1. JSON Schema validation across all 6 data layers
    validate_against_schema(countries, SCHEMA_DIR / "countries.schema.json", "data/countries.json", checker, errors)
    validate_against_schema(currencies, SCHEMA_DIR / "currencies.schema.json", "data/currencies.json", checker, errors)
    validate_against_schema(mappings, SCHEMA_DIR / "country_currencies.schema.json", "data/country_currencies.json", checker, errors)
    validate_against_schema(inheritance, SCHEMA_DIR / "rule_inheritance.schema.json", "data/rule_inheritance.json", checker, errors)
    validate_against_schema(policies, SCHEMA_DIR / "cash_acceptance_policies.schema.json", "data/cash_acceptance_policies.json", checker, errors)

    loaded_rules: list[tuple[str, list[dict[str, Any]]]] = []
    for rf in rule_files:
        rel = f"data/rules/{rf.name}"
        rules_data = load_json(rf)
        validate_against_schema(rules_data, SCHEMA_DIR / "legal_tender_rules.schema.json", rel, checker, errors)
        if isinstance(rules_data, list):
            loaded_rules.append((rel, rules_data))

    if errors:
        print(f"Schema validation failed with {len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        return 1

    # 2. Primary key uniqueness & self-FK integrity: countries
    country_codes: set[str] = set()
    for idx, row in enumerate(countries):
        code = row["code"]
        if code in country_codes:
            errors.append(f"[PK] data/countries.json[{idx}]: duplicate code '{code}'")
        country_codes.add(code)

    for idx, row in enumerate(countries):
        parent = row["parent_code"]
        code = row["code"]
        if parent is not None:
            if parent == code:
                errors.append(f"[FK] data/countries.json[{idx}]: '{code}' cannot reference itself as parent_code")
            elif parent not in country_codes:
                errors.append(f"[FK] data/countries.json[{idx}]: parent_code '{parent}' not found in countries.code")

    # 3. Primary key & numeric code uniqueness: currencies
    currency_codes: set[str] = set()
    currency_numeric_codes: set[str] = set()
    for idx, row in enumerate(currencies):
        code = row["code"]
        num_code = row["numeric_code"]
        if code in currency_codes:
            errors.append(f"[PK] data/currencies.json[{idx}]: duplicate code '{code}'")
        if num_code in currency_numeric_codes:
            errors.append(f"[UNIQUE] data/currencies.json[{idx}]: duplicate numeric_code '{num_code}'")
        currency_codes.add(code)
        currency_numeric_codes.add(num_code)

    # 4. Foreign key, uniqueness, and primary-currency uniqueness: country_currencies
    mapping_pairs: set[tuple[str, str]] = set()
    legal_tender_pairs: set[tuple[str, str]] = set()
    primary_counts: dict[str, int] = defaultdict(int)
    mapped_jurisdictions: set[str] = set()
    for idx, row in enumerate(mappings):
        j_code = row["jurisdiction_code"]
        c_code = row["currency_code"]
        if j_code not in country_codes:
            errors.append(f"[FK] data/country_currencies.json[{idx}]: jurisdiction_code '{j_code}' not found in countries.code")
        if c_code not in currency_codes:
            errors.append(f"[FK] data/country_currencies.json[{idx}]: currency_code '{c_code}' not found in currencies.code")
        pair = (j_code, c_code)
        if pair in mapping_pairs:
            errors.append(f"[UNIQUE] data/country_currencies.json[{idx}]: duplicate mapping ({j_code}, {c_code})")
        mapping_pairs.add(pair)
        if row["tender_status"] == "legal_tender":
            legal_tender_pairs.add(pair)
        mapped_jurisdictions.add(j_code)
        if row["is_primary"]:
            primary_counts[j_code] += 1

    for j_code, count in sorted(primary_counts.items()):
        if count > 1:
            errors.append(f"[PRIMARY] data/country_currencies.json: jurisdiction '{j_code}' has {count} primary currencies (max 1 allowed)")

    # 5. Direct rules checks
    seen_rules: dict[tuple[str, str, str, float], str] = {}
    group_specs: dict[tuple[str, str, str], tuple[str, float, str, str]] = {}
    direct_pairs: set[tuple[str, str]] = set()
    direct_jurisdictions: set[str] = set()
    covered_currencies: set[str] = set()
    tier_counts: Counter[str] = Counter()
    circ_counts: Counter[str] = Counter()
    deep_url_rules = 0
    effective_date_rules = 0
    archive_url_rules = 0
    peer_reviewed_rules = 0
    unverified_numeric_caps = 0
    total_rules = 0

    for rel, rules_list in loaded_rules:
        gold_active_excerpts: set[str] = set()
        gold_nlt_excerpts: set[str] = set()
        gold_note_unlimited_by_basis: dict[str, set[str]] = defaultdict(set)
        gold_coin_limited_by_basis: dict[str, set[str]] = defaultdict(set)

        for idx, row in enumerate(rules_list):
            total_rules += 1
            j_code = row["jurisdiction_code"]
            c_code = row["currency_code"]
            inst = row["instrument_type"]
            denom = float(row["denomination"])
            circ_status = row["circulation_status"]
            limit_type = row["limit_type"]
            limit_group = row["limit_group"]
            limit_value = row["limit_value"]
            limit_unit = row["limit_unit"]
            tier = row["verification_tier"]
            source_url = row["source_url"]
            effective_date = row["effective_date"]
            legal_basis = row["legal_basis"]
            legal_excerpt = row["legal_excerpt"]
            archive_url = row.get("archive_url")
            reviewed_by = row.get("reviewed_by")
            review_date = row.get("review_date")

            direct_pairs.add((j_code, c_code))
            direct_jurisdictions.add(j_code)
            covered_currencies.add(c_code)
            tier_counts[tier] += 1
            circ_counts[circ_status] += 1
            shallow = is_shallow_homepage(source_url)
            if not shallow:
                deep_url_rules += 1
            if effective_date is not None:
                effective_date_rules += 1
            if archive_url is not None:
                archive_url_rules += 1
            if reviewed_by is not None:
                peer_reviewed_rules += 1

            forbidden_err = check_forbidden_source(source_url)
            if forbidden_err:
                errors.append(f"[SOURCE] {rel}[{idx}]: {forbidden_err} ({source_url})")

            # Gate A: Zero unverified numeric caps or demonetizations
            if limit_type in {"max_amount", "max_count", "not_legal_tender"} and tier == "secondary_compilation":
                unverified_numeric_caps += 1
                errors.append(
                    f"[QUALITY] {rel}[{idx}]: limit_type '{limit_type}' cannot have verification_tier='secondary_compilation'"
                )

            # Gate C (extension): delegated_to_authority rows must not assert concrete numeric caps in excerpt/notes
            if limit_type == "delegated_to_authority":
                combined_text = f"{legal_excerpt or ''} {row.get('notes') or ''}"
                if DELEGATED_NUMERIC_CLAIM_RE.search(combined_text):
                    errors.append(
                        f"[GRANULARITY] {rel}[{idx}]: delegated_to_authority row asserts numeric cap language in excerpt/notes"
                    )

            # Gate E: circulation_status consistency
            if circ_status == "demonetized" and limit_type != "not_legal_tender":
                errors.append(f"[QUALITY] {rel}[{idx}]: circulation_status 'demonetized' requires limit_type='not_legal_tender'")
            if limit_type == "not_legal_tender" and circ_status not in {"demonetized", "circulating"}:
                errors.append(
                    f"[QUALITY] {rel}[{idx}]: limit_type 'not_legal_tender' requires circulation_status in {{'demonetized', 'circulating'}}, got '{circ_status}'"
                )
            if circ_status == "circulating" and "withdrawn from active circulation" in (legal_excerpt or "").lower():
                errors.append(
                    f"[QUALITY] {rel}[{idx}]: circulation_status='circulating' contradicts 'withdrawn from active circulation' in legal_excerpt"
                )

            if tier in {"primary_statute_verbatim", "monetary_treaty"}:
                # Gate G: Gold Tier notes must not contradict verification_tier with legacy lower-tier labels
                notes_lower = (row.get("notes") or "").lower()
                if "secondary_compilation" in notes_lower or "central_bank_official" in notes_lower:
                    errors.append(
                        f"[QUALITY] {rel}[{idx}]: Gold Tier row 'notes' contradicts its verification_tier '{tier}'"
                    )
                if shallow:
                    errors.append(f"[TIER] {rel}[{idx}]: verification_tier '{tier}' requires a deep statutory URL, not homepage '{source_url}'")
                # Gate B: No mirror/provincial/FAQ hosts in Gold Tier
                mirror_err = check_gold_mirror_host(source_url, j_code)
                if mirror_err:
                    errors.append(f"[SOURCE] {rel}[{idx}]: {mirror_err} ({source_url})")
                if effective_date is None:
                    errors.append(f"[TIER] {rel}[{idx}]: verification_tier '{tier}' requires non-null effective_date")
                else:
                    # Gate D: Statute enactment year vs effective_date sanity check
                    cited_years = extract_statute_years(legal_basis)
                    if cited_years and int(effective_date[:4]) < min(cited_years):
                        errors.append(
                            f"[DATE] {rel}[{idx}]: effective_date '{effective_date}' precedes earliest statute year {min(cited_years)} in '{legal_basis}'"
                        )
                excerpt_text = (legal_excerpt or "").strip()
                quote_err = check_inner_quote_length(excerpt_text)
                if quote_err:
                    errors.append(f"[TIER] {rel}[{idx}]: verification_tier '{tier}' excerpt invalid: {quote_err}")
                # Collect sets for Gate C
                if limit_type == "not_legal_tender" or circ_status == "demonetized":
                    gold_nlt_excerpts.add(excerpt_text)
                else:
                    gold_active_excerpts.add(excerpt_text)
                if inst == "banknote" and limit_type == "unlimited":
                    gold_note_unlimited_by_basis[legal_basis].add(excerpt_text)
                elif inst == "coin" and limit_type in {"max_amount", "max_count", "delegated_to_authority"}:
                    gold_coin_limited_by_basis[legal_basis].add(excerpt_text)
            elif tier == "central_bank_official":
                if shallow:
                    errors.append(f"[TIER] {rel}[{idx}]: verification_tier 'central_bank_official' requires a deep official guidance URL, not homepage '{source_url}'")

            if review_date is not None and not reviewed_by:
                errors.append(f"[REVIEW] {rel}[{idx}]: review_date requires non-null reviewed_by")

            if archive_url is not None:
                arch_err = check_archive_url(archive_url)
                if arch_err:
                    errors.append(f"[ARCHIVE] {rel}[{idx}]: {arch_err} ({archive_url})")

            if j_code not in country_codes:
                errors.append(f"[FK] {rel}[{idx}]: jurisdiction_code '{j_code}' not found in countries.code")
            if c_code not in currency_codes:
                errors.append(f"[FK] {rel}[{idx}]: currency_code '{c_code}' not found in currencies.code")
            if (j_code, c_code) not in mapping_pairs:
                errors.append(f"[FK] {rel}[{idx}]: pair ({j_code}, {c_code}) not found in country_currencies.json")

            rule_key = (j_code, c_code, inst, denom)
            if rule_key in seen_rules:
                errors.append(f"[UNIQUE] {rel}[{idx}]: duplicate rule {rule_key} (already defined in {seen_rules[rule_key]})")
            else:
                seen_rules[rule_key] = f"{rel}[{idx}]"

            if limit_type == "max_amount" and limit_unit != c_code:
                errors.append(f"[SEMANTIC] {rel}[{idx}]: limit_type 'max_amount' requires limit_unit='{c_code}', got '{limit_unit}'")
            elif limit_type == "max_count" and limit_unit not in {"coins", "banknotes"}:
                errors.append(f"[SEMANTIC] {rel}[{idx}]: limit_type 'max_count' requires limit_unit in {{'coins', 'banknotes'}}, got '{limit_unit}'")

            if limit_group is not None:
                g_key = (j_code, c_code, limit_group)
                spec = (limit_type, float(limit_value), limit_unit)
                if g_key in group_specs:
                    prev_type, prev_val, prev_unit, prev_src = group_specs[g_key]
                    if (prev_type, prev_val, prev_unit) != spec:
                        errors.append(f"[GROUP] {rel}[{idx}]: limit_group '{limit_group}' for ({j_code}, {c_code}) has inconsistent cap {spec}; expected {(prev_type, prev_val, prev_unit)} from {prev_src}")
                else:
                    group_specs[g_key] = (limit_type, float(limit_value), limit_unit, f"{rel}[{idx}]")

        # Gate C: Row-level Gold Tier excerpt granularity (both different and identical legal_basis)
        overlap_nlt = gold_active_excerpts & gold_nlt_excerpts
        if overlap_nlt:
            errors.append(f"[GRANULARITY] {rel}: active and not_legal_tender/demonetized rows share identical legal_excerpt")
        for n_basis, n_excerpts in gold_note_unlimited_by_basis.items():
            for c_basis, c_excerpts in gold_coin_limited_by_basis.items():
                if n_excerpts & c_excerpts:
                    errors.append(
                        f"[GRANULARITY] {rel}: banknote ('{n_basis}') and capped/delegated coin ('{c_basis}') share identical legal_excerpt"
                    )

    # 6. Rule inheritance checks (must be disjoint from direct rules and reference valid direct sources)
    inherited_pairs: set[tuple[str, str]] = set()
    inherited_jurisdictions: set[str] = set()
    for idx, row in enumerate(inheritance):
        j_code = row["jurisdiction_code"]
        c_code = row["currency_code"]
        src_code = row["source_jurisdiction_code"]
        pair = (j_code, c_code)

        if j_code == src_code:
            errors.append(f"[INHERIT] data/rule_inheritance.json[{idx}]: '{j_code}' cannot inherit from itself")
        if j_code not in country_codes:
            errors.append(f"[FK] data/rule_inheritance.json[{idx}]: jurisdiction_code '{j_code}' not found in countries.code")
        if src_code not in country_codes:
            errors.append(f"[FK] data/rule_inheritance.json[{idx}]: source_jurisdiction_code '{src_code}' not found in countries.code")
        if c_code not in currency_codes:
            errors.append(f"[FK] data/rule_inheritance.json[{idx}]: currency_code '{c_code}' not found in currencies.code")
        if pair not in mapping_pairs:
            errors.append(f"[FK] data/rule_inheritance.json[{idx}]: pair {pair} not found in country_currencies.json")
        if (src_code, c_code) not in direct_pairs:
            errors.append(f"[INHERIT] data/rule_inheritance.json[{idx}]: source ({src_code}, {c_code}) has no direct rules")
        if pair in direct_pairs:
            errors.append(f"[INHERIT] data/rule_inheritance.json[{idx}]: pair {pair} duplicates existing direct rules (must be disjoint)")
        if pair in inherited_pairs:
            errors.append(f"[UNIQUE] data/rule_inheritance.json[{idx}]: duplicate inheritance entry {pair}")
        forbidden_err = check_forbidden_source(row["source_url"])
        if forbidden_err:
            errors.append(f"[SOURCE] data/rule_inheritance.json[{idx}]: {forbidden_err} ({row['source_url']})")
        inherited_pairs.add(pair)
        inherited_jurisdictions.add(j_code)

    # Completeness gate: every country_currencies row marked tender_status='legal_tender' must appear in direct or inherited rules
    missing_legal_tender = sorted(legal_tender_pairs - (direct_pairs | inherited_pairs))
    if missing_legal_tender:
        errors.append(f"[COMPLETENESS] legal_tender pair(s) missing from direct/inherited rules: {missing_legal_tender}")

    # 7. Cash acceptance policies checks
    seen_policies: set[tuple[str, str]] = set()
    for idx, row in enumerate(policies):
        j_code = row["jurisdiction_code"]
        c_code = row["currency_code"]
        aml_cur = row["aml_cash_limit_currency"]
        pair = (j_code, c_code)

        if pair not in mapping_pairs:
            errors.append(f"[FK] data/cash_acceptance_policies.json[{idx}]: pair {pair} not found in country_currencies.json")
        if aml_cur is not None and aml_cur not in currency_codes:
            errors.append(f"[FK] data/cash_acceptance_policies.json[{idx}]: aml_cash_limit_currency '{aml_cur}' not found in currencies.code")
        retail_cap_cur = row.get("retail_cash_mandatory_cap_currency")
        if retail_cap_cur is not None and retail_cap_cur not in currency_codes:
            errors.append(f"[FK] data/cash_acceptance_policies.json[{idx}]: retail_cash_mandatory_cap_currency '{retail_cap_cur}' not found in currencies.code")
        if pair in seen_policies:
            errors.append(f"[UNIQUE] data/cash_acceptance_policies.json[{idx}]: duplicate policy for {pair}")
        forbidden_err = check_forbidden_source(row["source_url"])
        if forbidden_err:
            errors.append(f"[SOURCE] data/cash_acceptance_policies.json[{idx}]: {forbidden_err} ({row['source_url']})")
        # Gate F: 100% deep URLs in cash_acceptance_policies.json
        if is_shallow_homepage(row["source_url"]):
            errors.append(f"[QUALITY] data/cash_acceptance_policies.json[{idx}]: shallow homepage URL not allowed ({row['source_url']})")
        # Gate D on cash_acceptance_policies
        if row["effective_date"] is not None:
            cited_years = extract_statute_years(row["legal_basis"])
            if cited_years and int(row["effective_date"][:4]) < min(cited_years):
                errors.append(
                    f"[DATE] data/cash_acceptance_policies.json[{idx}]: effective_date '{row['effective_date']}' precedes earliest statute year {min(cited_years)} in '{row['legal_basis']}'"
                )
        if row.get("review_date") is not None and not row.get("reviewed_by"):
            errors.append(f"[REVIEW] data/cash_acceptance_policies.json[{idx}]: review_date requires non-null reviewed_by")
        if row.get("archive_url") is not None:
            arch_err = check_archive_url(row["archive_url"])
            if arch_err:
                errors.append(f"[ARCHIVE] data/cash_acceptance_policies.json[{idx}]: {arch_err} ({row['archive_url']})")
        seen_policies.add(pair)

    if errors:
        print(f"Referential integrity validation failed with {len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        return 1

    unmapped_countries = sorted(country_codes - mapped_jurisdictions)
    effective_jurisdictions = direct_jurisdictions | inherited_jurisdictions
    uncovered_currencies = sorted(currency_codes - covered_currencies)
    print("Validation PASSED (100% schema & referential integrity checks):")
    print(f"  - countries:                {len(countries)} records ({len(mapped_jurisdictions)} mapped, {len(unmapped_countries)} unmapped: {unmapped_countries})")
    print(f"  - currencies:               {len(currencies)} records ({len(covered_currencies)}/{len(currencies)} covered in rules, uncovered: {uncovered_currencies})")
    print(f"  - country_currencies:       {len(mappings)} mappings ({len(legal_tender_pairs)} legal_tender, {len(mappings) - len(legal_tender_pairs)} customary/subdivision)")
    print(f"  - legal_tender_rules:       {total_rules} rules across {len(loaded_rules)} file(s), {len(direct_jurisdictions)} direct jurisdiction(s)")
    print(f"  - rule_inheritance:         {len(inheritance)} link(s) covering {len(inherited_jurisdictions)} inherited jurisdiction(s)")
    print(f"  - effective_jurisdictions:  {len(effective_jurisdictions)} total jurisdictions with rules")
    print(f"  - cash_acceptance_policies: {len(policies)} policy record(s)")
    print("Quality & Provenance Summary (v1.0 gates A-G passed):")
    for t in ("primary_statute_verbatim", "monetary_treaty", "central_bank_official", "secondary_compilation"):
        cnt = tier_counts[t]
        pct = (cnt / total_rules * 100.0) if total_rules else 0.0
        print(f"  - tier.{t:<25}: {cnt:4d} ({pct:5.1f}%)")
    for cs in ("circulating", "withdrawn_still_legal_tender", "commemorative_legal_tender", "demonetized"):
        print(f"  - circ.{cs:<28}: {circ_counts[cs]:4d}")
    deep_pct = (deep_url_rules / total_rules * 100.0) if total_rules else 0.0
    eff_pct = (effective_date_rules / total_rules * 100.0) if total_rules else 0.0
    print(f"  - unverified_numeric_caps : {unverified_numeric_caps:4d}")
    print(f"  - deep_url_rules          : {deep_url_rules:4d}/{total_rules} ({deep_pct:5.1f}%)")
    print(f"  - effective_date_rules    : {effective_date_rules:4d}/{total_rules} ({eff_pct:5.1f}%)")
    print(f"  - archive_url_rules       : {archive_url_rules:4d}/{total_rules}")
    print(f"  - peer_reviewed_rules     : {peer_reviewed_rules:4d}/{total_rules}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
