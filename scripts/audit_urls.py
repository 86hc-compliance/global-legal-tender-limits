#!/usr/bin/env python3
"""Audit HTTP reachability, TLS hygiene, and placeholder rules for cited URLs."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    import certifi  # type: ignore

    _CAFILE = certifi.where()
except Exception:
    _CAFILE = None

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RULES_DIR = DATA_DIR / "rules"

FORBIDDEN_HOSTS = {
    "example.com",
    "www.example.com",
    "example.org",
    "www.example.org",
    "localhost",
    "127.0.0.1",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def is_forbidden_url(url: str) -> str | None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host in FORBIDDEN_HOSTS:
        return f"forbidden placeholder host '{host}'"
    if host == "wikipedia.org" or host.endswith(".wikipedia.org"):
        return "Wikipedia is not permitted as a statutory source"
    if host in {"un.org", "www.un.org"} and parsed.path.strip("/") == "":
        return "bare un.org homepage placeholder is not permitted"
    return None


def collect_urls(
    files_filter: list[Path] | None = None,
    include_archives: bool = False,
) -> tuple[dict[str, list[str]], dict[str, set[str]], dict[str, list[str]]]:
    url_sources: dict[str, list[str]] = {}
    url_tiers: dict[str, set[str]] = {}
    archive_only_sources: dict[str, list[str]] = {}

    def register(url: str, src: str, tier: str) -> None:
        bucket = url_sources.setdefault(url, [])
        if src not in bucket:
            bucket.append(src)
        url_tiers.setdefault(url, set()).add(tier)

    def register_archive(url: str, src: str) -> None:
        if include_archives:
            register(url, src, "archive")
        else:
            bucket = archive_only_sources.setdefault(url, [])
            if src not in bucket:
                bucket.append(src)

    target_set: set[Path] | None = None
    if files_filter:
        target_set = {p.resolve() for p in files_filter}

    for rf in sorted(RULES_DIR.glob("*.json")):
        if target_set is not None and rf.resolve() not in target_set:
            continue
        rows = json.loads(rf.read_text(encoding="utf-8"))
        for row in rows:
            tier = row.get("verification_tier", "unknown")
            register(row["source_url"], f"rules/{rf.name}", tier)
            if row.get("archive_url"):
                register_archive(row["archive_url"], f"rules/{rf.name}[archive]")

    for fname in ("rule_inheritance.json", "cash_acceptance_policies.json"):
        fp = DATA_DIR / fname
        if target_set is not None and fp.resolve() not in target_set:
            continue
        rows = json.loads(fp.read_text(encoding="utf-8"))
        for row in rows:
            register(row["source_url"], fname, fname.replace(".json", ""))
            if row.get("archive_url"):
                register_archive(row["archive_url"], f"{fname}[archive]")

    return url_sources, url_tiers, archive_only_sources


def classify_error(err: BaseException) -> str:
    msg = str(err).lower()
    if "errno 11002" in msg or "temporary failure in name resolution" in msg or "try again" in msg:
        return "TIMEOUT_OR_CONN"
    if "getaddrinfo failed" in msg or "name or service not known" in msg or "nodename nor servname" in msg:
        return "DNS_NXDOMAIN"
    if "ssl" in msg or "certificate" in msg or isinstance(err, ssl.SSLError):
        return "TLS_ERROR"
    return "TIMEOUT_OR_CONN"


def _make_ssl_context() -> ssl.SSLContext:
    if _CAFILE:
        return ssl.create_default_context(cafile=_CAFILE)
    return ssl.create_default_context()


def probe_url(url: str, timeout: float = 10.0, retries: int = 1) -> dict[str, Any]:
    forbidden_reason = is_forbidden_url(url)
    if forbidden_reason:
        return {
            "url": url,
            "category": "FORBIDDEN_PLACEHOLDER",
            "status": None,
            "final_url": url,
            "plain_http": url.startswith("http://"),
            "error": forbidden_reason,
        }

    ctx = _make_ssl_context()
    last_result: dict[str, Any] | None = None
    attempts = max(1, retries + 1)

    for attempt in range(attempts):
        req = urllib.request.Request(url, method="GET", headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                try:
                    resp.read(512)
                except Exception:
                    pass
                return {
                    "url": url,
                    "category": "OK",
                    "status": resp.status,
                    "final_url": resp.geturl(),
                    "plain_http": url.startswith("http://"),
                    "error": None,
                }
        except urllib.error.HTTPError as e:
            code = e.code
            final_url = getattr(e, "url", url)
            if code in (307, 308, 403, 429, 503):
                cat = "WAF_OR_RATE_LIMIT"
            elif 500 <= code < 600:
                cat = "SERVER_5XX_TRANSIENT"
            else:
                cat = "HTTP_HARD_ERROR"
            last_result = {
                "url": url,
                "category": cat,
                "status": code,
                "final_url": final_url,
                "plain_http": url.startswith("http://"),
                "error": f"HTTP {code}",
            }
            if cat == "HTTP_HARD_ERROR" and code in (400, 404, 410):
                break
        except Exception as e:
            last_result = {
                "url": url,
                "category": classify_error(e),
                "status": None,
                "final_url": url,
                "plain_http": url.startswith("http://"),
                "error": f"{type(e).__name__}: {str(e)[:160]}",
            }
        if attempt + 1 < attempts:
            time.sleep(0.5)

    assert last_result is not None
    return last_result


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Audit HTTP reachability of cited URLs.")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to write full JSON report.")
    parser.add_argument("--fail-on-hard-errors", action="store_true", help="Exit 1 on HTTP_HARD_ERROR, DNS_NXDOMAIN, or FORBIDDEN_PLACEHOLDER.")
    parser.add_argument("--workers", type=int, default=12, help="Concurrent worker count (default: 12).")
    parser.add_argument("--timeout", type=float, default=15.0, help="Per-request timeout seconds (default: 15).")
    parser.add_argument("--retries", type=int, default=1, help="Retry count for transient errors (default: 1).")
    parser.add_argument("--files", nargs="+", type=Path, default=None, help="Only audit URLs referenced in these JSON files (incremental PR check).")
    parser.add_argument("--include-archives", action="store_true", help="Also send live HTTP probes to archive_url snapshots (disabled by default to avoid rate-limiting web.archive.org).")
    args = parser.parse_args()
    socket.setdefaulttimeout(args.timeout)

    url_sources, url_tiers, archive_only_sources = collect_urls(args.files, include_archives=args.include_archives)
    urls = sorted(url_sources.keys())
    ca_label = "certifi" if _CAFILE else "system"
    print(f"Auditing {len(urls)} unique cited URLs (GET, ca={ca_label}, workers={args.workers}, timeout={args.timeout}s, retries={args.retries})...", flush=True)
    if archive_only_sources:
        print(f"Performing local hygiene checks only on {len(archive_only_sources)} archive_url snapshot(s) (pass --include-archives to HTTP-probe them).", flush=True)

    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for res in ex.map(lambda u: probe_url(u, timeout=args.timeout, retries=args.retries), urls):
            res["sources"] = url_sources[res["url"]]
            res["tiers"] = sorted(url_tiers[res["url"]])
            results.append(res)

    archive_hygiene_errors: list[dict[str, Any]] = []
    for aurl, asrcs in sorted(archive_only_sources.items()):
        reason = is_forbidden_url(aurl)
        if reason:
            archive_hygiene_errors.append({
                "url": aurl,
                "category": "FORBIDDEN_PLACEHOLDER",
                "status": None,
                "final_url": aurl,
                "plain_http": aurl.startswith("http://"),
                "error": reason,
                "sources": asrcs,
                "tiers": ["archive"],
            })
        elif aurl.startswith("http://"):
            archive_hygiene_errors.append({
                "url": aurl,
                "category": "PLAIN_HTTP_ARCHIVE",
                "status": None,
                "final_url": aurl,
                "plain_http": True,
                "error": "plain http:// archive_url",
                "sources": asrcs,
                "tiers": ["archive"],
            })

    buckets: dict[str, list[dict[str, Any]]] = {
        "OK": [],
        "WAF_OR_RATE_LIMIT": [],
        "SERVER_5XX_TRANSIENT": [],
        "HTTP_HARD_ERROR": [],
        "DNS_NXDOMAIN": [],
        "TLS_ERROR": [],
        "TIMEOUT_OR_CONN": [],
        "FORBIDDEN_PLACEHOLDER": [],
    }
    plain_http_urls: list[dict[str, Any]] = []
    tier_breakdown: dict[str, Counter[str]] = {}
    for r in results:
        buckets[r["category"]].append(r)
        if r["plain_http"]:
            plain_http_urls.append(r)
        for t in r["tiers"]:
            tier_breakdown.setdefault(t, Counter())[r["category"]] += 1
    for item in archive_hygiene_errors:
        if item["category"] == "FORBIDDEN_PLACEHOLDER":
            buckets["FORBIDDEN_PLACEHOLDER"].append(item)
        if item["plain_http"]:
            plain_http_urls.append(item)

    summary = {k: len(v) for k, v in buckets.items()}
    print("Summary: " + " | ".join(f"{k}={summary[k]}" for k in buckets), flush=True)
    if plain_http_urls:
        print(f"Warning: {len(plain_http_urls)} plain http:// URL(s) detected.", flush=True)

    print("\n=== Per-Tier Reachability ===")
    for t in sorted(tier_breakdown):
        c = tier_breakdown[t]
        print(f"  {t:<28}: " + ", ".join(f"{k}={c[k]}" for k in sorted(c)))

    for cat in ("FORBIDDEN_PLACEHOLDER", "HTTP_HARD_ERROR", "DNS_NXDOMAIN", "SERVER_5XX_TRANSIENT", "TLS_ERROR", "TIMEOUT_OR_CONN", "WAF_OR_RATE_LIMIT"):
        items = buckets[cat]
        if not items:
            continue
        print(f"\n=== {cat} ({len(items)}) ===")
        for item in items:
            st = item["status"] if item["status"] is not None else "ERR"
            print(f"  [{st}] {item['url']} | {item['error'] or ''} :: {item['sources']}")

    if plain_http_urls:
        print(f"\n=== PLAIN_HTTP_WARNING ({len(plain_http_urls)}) ===")
        for item in plain_http_urls:
            print(f"  [HTTP] {item['url']} :: {item['sources']}")

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "total": len(urls),
            "ca_bundle": ca_label,
            "summary": summary,
            "plain_http_count": len(plain_http_urls),
            "tier_breakdown": {t: dict(c) for t, c in sorted(tier_breakdown.items())},
            "results": results,
        }
        args.json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote URL audit report to {args.json_out}")

    hard_fail_count = (
        summary["FORBIDDEN_PLACEHOLDER"]
        + summary["HTTP_HARD_ERROR"]
        + summary["DNS_NXDOMAIN"]
    )
    if args.fail_on_hard_errors and hard_fail_count > 0:
        print(f"\nFAILED: {hard_fail_count} hard URL error(s) detected.", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
