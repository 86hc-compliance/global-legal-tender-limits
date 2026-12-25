#!/usr/bin/env python3
"""Executable legal tender payment validator using Decimal arithmetic and v_legal_tender_effective."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

DEFAULT_DB = Path(__file__).resolve().parent.parent / "dist" / "legal_tender.sqlite"


def _to_dec(value: int | float | str | Decimal) -> Decimal:
    return Decimal(str(value))


def _fmt_dec(value: Decimal) -> str:
    """Format Decimal without scientific notation (e.g. '20' instead of '2E+1')."""
    text = format(value.normalize(), "f")
    return "0" if text in ("-0", "") else text


def check_payment(
    jurisdiction_code: str,
    currency_code: str,
    items: list[tuple[str, int | float | str | Decimal, int]],
    db_path: Path | str = DEFAULT_DB,
    circulating_only: bool = False,
    include_policy: bool = False,
) -> dict[str, Any]:
    """Validate whether a cash payment satisfies statutory legal tender denomination limits.

    Args:
        jurisdiction_code: ISO 3166-1/2 code or union code (e.g. 'GB-ENG', 'DE', 'JP', 'CW').
        currency_code: ISO 4217 currency code (e.g. 'GBP', 'EUR', 'JPY', 'XCG').
        items: List of (instrument_type, denomination, count) tuples.
        db_path: Path to compiled legal_tender.sqlite.
        circulating_only: If True, reject withdrawn_still_legal_tender and commemorative_legal_tender items.
        include_policy: If True, attach separate 'policy_advisory' from v_cash_policies_full (AML/retail caps)
            without conflating policy caps with statutory denomination legal tender validity.

    Returns:
        Dict with 'valid', 'total_amount', 'rule_origin', 'inherited_from_code', 'violations', and 'warnings'.
    """
    j_code = jurisdiction_code.upper()
    c_code = currency_code.upper()

    if not items:
        return {
            "valid": False,
            "jurisdiction_code": j_code,
            "currency_code": c_code,
            "rule_origin": None,
            "inherited_from_code": None,
            "total_amount": "0",
            "violations": [
                {
                    "code": "EMPTY_PAYMENT",
                    "message": "Payment must contain at least one banknote or coin item.",
                }
            ],
            "warnings": [],
        }

    conn = sqlite3.connect(str(db_path))
    try:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT *
            FROM v_legal_tender_effective
            WHERE jurisdiction_code = ?
              AND currency_code = ?
            """,
            (j_code, c_code),
        ).fetchall()

        if not rows:
            subdivs = [
                r["code"]
                for r in conn.execute(
                    """
                    SELECT code
                    FROM countries
                    WHERE parent_code = ? AND is_subdivision = 1
                    ORDER BY code
                    """,
                    (j_code,),
                ).fetchall()
            ]
            cc_row = conn.execute(
                """
                SELECT tender_status, notes
                FROM country_currencies
                WHERE jurisdiction_code = ? AND currency_code = ?
                """,
                (j_code, c_code),
            ).fetchone()
            if subdivs:
                violation: dict[str, Any] = {
                    "code": "NO_RULES_FOUND",
                    "subdivisions": subdivs,
                    "message": (
                        f"Rules for ({j_code}, {c_code}) diverge at subdivision level. "
                        f"Query one of: {', '.join(subdivs)}."
                    ),
                }
            elif cc_row and cc_row["tender_status"] == "customary_tender":
                violation = {
                    "code": "NO_RULES_FOUND",
                    "tender_status": "customary_tender",
                    "message": (
                        f"({j_code}, {c_code}) is recorded as 'customary_tender' (not statutory legal tender); "
                        f"no statutory denomination cap rules apply. {cc_row['notes'] or ''}".strip()
                    ),
                }
            else:
                violation = {
                    "code": "NO_RULES_FOUND",
                    "message": f"No direct or inherited legal tender rules found for ({j_code}, {c_code}).",
                }
            return {
                "valid": False,
                "jurisdiction_code": j_code,
                "currency_code": c_code,
                "rule_origin": None,
                "inherited_from_code": None,
                "total_amount": "0",
                "violations": [violation],
                "warnings": [],
            }
    finally:
        conn.close()

    rule_origin = rows[0]["rule_origin"]
    inherited_from = rows[0]["inherited_from_code"]
    rules_by_key: dict[tuple[str, Decimal], sqlite3.Row] = {
        (r["instrument_type"], _to_dec(r["denomination"]).normalize()): r for r in rows
    }

    violations: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    denom_counts: dict[tuple[str, Decimal], int] = defaultdict(int)
    total_amount = Decimal("0")

    for inst, denom, count in items:
        if count <= 0:
            violations.append(
                {
                    "code": "INVALID_COUNT",
                    "message": f"Count must be positive for {inst} {_fmt_dec(_to_dec(denom))}, got {count}.",
                }
            )
            continue
        d_norm = _to_dec(denom).normalize()
        key = (inst, d_norm)
        denom_counts[key] += count
        total_amount += d_norm * Decimal(count)

    # Track per-group aggregates for shared transaction caps (limit_scope='per_transaction_total')
    group_counts: dict[str, int] = defaultdict(int)
    group_amounts: dict[str, Decimal] = defaultdict(Decimal)
    group_rule_sample: dict[str, sqlite3.Row] = {}
    group_labels: dict[str, list[str]] = defaultdict(list)

    for (inst, d_norm), count in sorted(denom_counts.items(), key=lambda x: (x[0][0], x[0][1])):
        rule = rules_by_key.get((inst, d_norm))
        if rule is None:
            violations.append(
                {
                    "code": "UNKNOWN_DENOMINATION",
                    "instrument_type": inst,
                    "denomination": _fmt_dec(d_norm),
                    "message": f"Denomination {inst} {_fmt_dec(d_norm)} is not defined in rules for ({j_code}, {c_code}).",
                }
            )
            continue

        amount = d_norm * Decimal(count)
        ltype = rule["limit_type"]
        lscope = rule["limit_scope"]
        lgroup = rule["limit_group"]
        lval = _to_dec(rule["limit_value"]) if rule["limit_value"] is not None else None
        lunit = rule["limit_unit"]
        label = rule["denomination_label"]
        circ_status = rule["circulation_status"] if "circulation_status" in rule.keys() else "circulating"

        if circ_status == "withdrawn_still_legal_tender":
            if circulating_only:
                violations.append(
                    {
                        "code": "WITHDRAWN_NOT_CIRCULATING",
                        "instrument_type": inst,
                        "denomination": _fmt_dec(d_norm),
                        "denomination_label": label,
                        "legal_basis": rule["legal_basis"],
                        "message": f"{label} ({inst}) is withdrawn from active circulation in {j_code} (excluded by --circulating-only).",
                    }
                )
            else:
                warnings.append(
                    {
                        "code": "WITHDRAWN_STILL_LEGAL_TENDER",
                        "instrument_type": inst,
                        "denomination": _fmt_dec(d_norm),
                        "denomination_label": label,
                        "legal_basis": rule["legal_basis"],
                        "message": f"{label} ({inst}) is withdrawn from new issuance/circulation in {j_code} but retains statutory legal tender status.",
                    }
                )
        elif circ_status == "commemorative_legal_tender":
            if circulating_only:
                violations.append(
                    {
                        "code": "COMMEMORATIVE_NOT_CIRCULATING",
                        "instrument_type": inst,
                        "denomination": _fmt_dec(d_norm),
                        "denomination_label": label,
                        "legal_basis": rule["legal_basis"],
                        "message": f"{label} ({inst}) is commemorative legal tender in {j_code}, not regular circulating cash (excluded by --circulating-only).",
                    }
                )
            else:
                warnings.append(
                    {
                        "code": "COMMEMORATIVE_LEGAL_TENDER",
                        "instrument_type": inst,
                        "denomination": _fmt_dec(d_norm),
                        "denomination_label": label,
                        "legal_basis": rule["legal_basis"],
                        "message": f"{label} ({inst}) holds commemorative legal tender status in {j_code} and may not be commonly accepted in retail circulation.",
                    }
                )

        if ltype == "not_legal_tender":
            violations.append(
                {
                    "code": "NOT_LEGAL_TENDER",
                    "instrument_type": inst,
                    "denomination": _fmt_dec(d_norm),
                    "denomination_label": label,
                    "count": str(count),
                    "legal_basis": rule["legal_basis"],
                    "message": f"{label} ({inst}) is NOT legal tender in {j_code}.",
                }
            )
        elif ltype == "unlimited":
            continue
        elif ltype == "delegated_to_authority":
            warnings.append(
                {
                    "code": "DELEGATED_STATUTORY_LIMIT",
                    "instrument_type": inst,
                    "denomination": _fmt_dec(d_norm),
                    "denomination_label": label,
                    "legal_basis": rule["legal_basis"],
                    "message": f"{label} ({inst}) acceptance limit in {j_code} is delegated by primary statute to central bank directives/subordinate regulations.",
                }
            )
            continue
        elif lscope == "per_denomination" and lval is not None:
            if ltype == "max_count" and Decimal(count) > lval:
                violations.append(
                    {
                        "code": "EXCEEDS_PER_DENOMINATION_COUNT",
                        "instrument_type": inst,
                        "denomination": _fmt_dec(d_norm),
                        "denomination_label": label,
                        "actual": str(count),
                        "limit": _fmt_dec(lval),
                        "unit": lunit,
                        "legal_basis": rule["legal_basis"],
                        "message": f"{label} count {count} exceeds per-denomination limit of {_fmt_dec(lval)} {lunit}.",
                    }
                )
            elif ltype == "max_amount" and amount > lval:
                violations.append(
                    {
                        "code": "EXCEEDS_PER_DENOMINATION_AMOUNT",
                        "instrument_type": inst,
                        "denomination": _fmt_dec(d_norm),
                        "denomination_label": label,
                        "actual": _fmt_dec(amount),
                        "limit": _fmt_dec(lval),
                        "unit": lunit,
                        "legal_basis": rule["legal_basis"],
                        "message": f"{label} total {_fmt_dec(amount)} {c_code} exceeds per-denomination limit of {_fmt_dec(lval)} {lunit}.",
                    }
                )
        elif lscope == "per_transaction_total" and lgroup is not None:
            group_counts[lgroup] += count
            group_amounts[lgroup] += amount
            group_rule_sample[lgroup] = rule
            group_labels[lgroup].append(f"{count}×{label}")

    for lgroup in sorted(group_rule_sample):
        rule = group_rule_sample[lgroup]
        ltype = rule["limit_type"]
        lval = _to_dec(rule["limit_value"])
        lunit = rule["limit_unit"]
        if ltype == "max_count" and Decimal(group_counts[lgroup]) > lval:
            violations.append(
                {
                    "code": "EXCEEDS_GROUP_COUNT",
                    "limit_group": lgroup,
                    "items": group_labels[lgroup],
                    "actual": str(group_counts[lgroup]),
                    "limit": _fmt_dec(lval),
                    "unit": lunit,
                    "legal_basis": rule["legal_basis"],
                    "message": f"Group '{lgroup}' ({', '.join(group_labels[lgroup])}) count {group_counts[lgroup]} exceeds combined limit of {_fmt_dec(lval)} {lunit}.",
                }
            )
        elif ltype == "max_amount" and group_amounts[lgroup] > lval:
            violations.append(
                {
                    "code": "EXCEEDS_GROUP_AMOUNT",
                    "limit_group": lgroup,
                    "items": group_labels[lgroup],
                    "actual": _fmt_dec(group_amounts[lgroup]),
                    "limit": _fmt_dec(lval),
                    "unit": lunit,
                    "legal_basis": rule["legal_basis"],
                    "message": f"Group '{lgroup}' ({', '.join(group_labels[lgroup])}) total {_fmt_dec(group_amounts[lgroup])} {c_code} exceeds combined limit of {_fmt_dec(lval)} {lunit}.",
                }
            )

    result: dict[str, Any] = {
        "valid": len(violations) == 0,
        "jurisdiction_code": j_code,
        "currency_code": c_code,
        "rule_origin": rule_origin,
        "inherited_from_code": inherited_from,
        "total_amount": _fmt_dec(total_amount),
        "violations": violations,
        "warnings": warnings,
    }

    if include_policy:
        conn_pol = sqlite3.connect(str(db_path))
        try:
            conn_pol.row_factory = sqlite3.Row
            pol = conn_pol.execute(
                """
                SELECT *
                FROM v_cash_policies_full
                WHERE jurisdiction_code = ? AND currency_code = ?
                """,
                (j_code, c_code),
            ).fetchone()
            if pol is None and inherited_from:
                pol = conn_pol.execute(
                    """
                    SELECT *
                    FROM v_cash_policies_full
                    WHERE jurisdiction_code = ? AND currency_code = ?
                    """,
                    (inherited_from, c_code),
                ).fetchone()
        finally:
            conn_pol.close()

        if pol is None:
            result["policy_advisory"] = None
        else:
            aml_raw = pol["aml_cash_limit_amount"]
            aml_cur = pol["aml_cash_limit_currency"]
            aml_op = pol["aml_cash_limit_operator"]
            ret_raw = pol["retail_cash_mandatory_cap_amount"]
            ret_cur = pol["retail_cash_mandatory_cap_currency"]
            exceeds_aml = False
            if aml_raw is not None and aml_cur == c_code:
                aml_dec = _to_dec(aml_raw)
                exceeds_aml = (total_amount >= aml_dec) if aml_op == "lt" else (total_amount > aml_dec)
            exceeds_ret = False
            if ret_raw is not None and ret_cur == c_code:
                exceeds_ret = total_amount > _to_dec(ret_raw)

            result["policy_advisory"] = {
                "policy_jurisdiction_code": pol["jurisdiction_code"],
                "policy_status": pol["policy_status"],
                "retail_cash_mandatory": pol["retail_cash_mandatory"],
                "retail_cash_mandatory_cap_amount": _fmt_dec(_to_dec(ret_raw)) if ret_raw is not None else None,
                "retail_cash_mandatory_cap_currency": ret_cur,
                "exceeds_retail_mandatory_cap": exceeds_ret,
                "aml_cash_limit_amount": _fmt_dec(_to_dec(aml_raw)) if aml_raw is not None else None,
                "aml_cash_limit_currency": aml_cur,
                "aml_cash_limit_operator": aml_op,
                "aml_cash_limit_scope": pol["aml_cash_limit_scope"],
                "exceeds_aml_cash_limit": exceeds_aml,
                "effective_date": pol["effective_date"],
                "legal_basis": pol["legal_basis"],
            }
            if exceeds_aml and pol["policy_status"] == "in_force":
                op_sym = "<" if aml_op == "lt" else "≤"
                result["warnings"].append(
                    {
                        "code": "AML_CASH_LIMIT_EXCEEDED",
                        "actual": _fmt_dec(total_amount),
                        "limit": _fmt_dec(_to_dec(aml_raw)),
                        "operator": aml_op,
                        "scope": pol["aml_cash_limit_scope"],
                        "legal_basis": pol["legal_basis"],
                        "message": (
                            f"Advisory: Total {_fmt_dec(total_amount)} {c_code} exceeds the separate AML/tax cash "
                            f"payment threshold ({op_sym} {_fmt_dec(_to_dec(aml_raw))} {aml_cur}, scope: "
                            f"{pol['aml_cash_limit_scope']}) in {pol['jurisdiction_code']}. This does not alter "
                            f"statutory denomination legal tender status."
                        ),
                    }
                )
    return result


def _parse_item(spec: str, inst: str) -> tuple[str, Decimal, int]:
    if ":" not in spec:
        raise argparse.ArgumentTypeError(f"Expected DENOM:COUNT, got '{spec}'")
    denom_s, count_s = spec.split(":", 1)
    try:
        denom = Decimal(denom_s)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError(f"Invalid denomination '{denom_s}' in '{spec}'") from exc
    if denom <= 0 or not denom.is_finite():
        raise argparse.ArgumentTypeError(f"Denomination must be a positive finite number, got '{denom_s}'")
    try:
        count = int(count_s)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Invalid integer count '{count_s}' in '{spec}'") from exc
    return (inst, denom, count)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Validate a cash payment against statutory legal tender limits.")
    parser.add_argument("--jurisdiction", required=True, help="ISO 3166-1/2 or union code (e.g. DE, GB-SCT, JP).")
    parser.add_argument("--currency", required=True, help="ISO 4217 currency code (e.g. EUR, GBP, JPY).")
    parser.add_argument("--coin", action="append", default=[], help="Coin item as DENOM:COUNT (repeatable).")
    parser.add_argument("--banknote", action="append", default=[], help="Banknote item as DENOM:COUNT (repeatable).")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Path to dist/legal_tender.sqlite.")
    parser.add_argument("--circulating-only", action="store_true", help="Treat withdrawn_still_legal_tender and commemorative_legal_tender denominations as violations.")
    parser.add_argument("--include-policy", action="store_true", help="Attach separate policy_advisory from cash_acceptance_policies (retail cash / AML ceilings).")
    args = parser.parse_args()

    items: list[tuple[str, Decimal, int]] = []
    try:
        for spec in args.banknote:
            items.append(_parse_item(spec, "banknote"))
        for spec in args.coin:
            items.append(_parse_item(spec, "coin"))
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))

    result = check_payment(
        args.jurisdiction,
        args.currency,
        items,
        db_path=args.db,
        circulating_only=args.circulating_only,
        include_policy=args.include_policy,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
