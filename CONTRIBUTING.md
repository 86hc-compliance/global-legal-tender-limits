# Contributing to `global-legal-tender-limits`

Thank you for helping keep this dataset accurate, transparent, and citation-ready.

Please review [METHODOLOGY.md](METHODOLOGY.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before opening a pull request.

## Four-Tier Evidence Standard (Zero-Guesswork & Anti-Inflation Rules)

Every rule in `data/rules/*.json` is checked automatically by `scripts/validate.py`:

1. **`primary_statute_verbatim`** / **`monetary_treaty`**: Must include (a) a deep non-homepage official legislative, gazette, or treaty `source_url` (no NGO/third-party mirrors, foreign proxies, provincial mirrors, or `/faqs.aspx` pages), (b) a verified non-null `effective_date` (`YYYY-MM-DD`) not preceding the primary statute's enactment year, and (c) a verbatim `legal_excerpt` whose **longest inner quoted span** inside `"..."`, `“...”`, `「...」`, or `«...»` is at least **30 characters** (non-CJK) or **12 characters** (CJK).
2. **`central_bank_official`**: Must link to a deep official central bank guidance, circular, or FAQ URL (never a root homepage).
3. **`secondary_compilation`**: Use honestly whenever a primary statute deep link or verbatim clause cannot yet be verified. Never inflate a summary or secondary reference into `primary_statute_verbatim`.
4. **Forbidden Sources**: Wikipedia, placeholder hosts (`example.com`, `localhost`, etc.), bare `https://www.un.org/` links, and anonymous object-storage mirrors (`*.r2.dev`) are rejected across all tiers.
5. **No Fabricated Archive URLs**: Optional `archive_url` values may only point to confirmed HTTP 200 snapshots on `web.archive.org`, `perma.cc`, `archive.ph`, or `archive.today` (see `scripts/archive_urls.py`).

## Strict Layer Separation & `v1.0.0` Quality Gates

- Denomination legal tender caps belong in `data/rules/<iso>.json` with explicit `circulation_status` (`circulating`, `withdrawn_still_legal_tender`, `commemorative_legal_tender`, or `demonetized`), **zero** `secondary_compilation` rows for `max_amount`, `max_count`, or `not_legal_tender`, **zero** numeric-cap assertions in `delegated_to_authority` excerpts/notes, and **zero** legacy lower-tier labels (`secondary_compilation` / `central_bank_official`) contradicting Gold Tier `notes` (Gate G).
- Country–currency pairs in `data/country_currencies.json` carry explicit `tender_status` (`legal_tender`, `customary_tender`, or `subdivision_divergent`). Every `legal_tender` pair must be covered by direct or inherited rules.
- Monetary union / territory inheritance links belong in `data/rule_inheritance.json` (never duplicate rules manually across union members).
- Retail cash refusal rights, consumer mandatory-acceptance ceilings (`retail_cash_mandatory_cap_amount/currency`), and AML/tax cash ceilings (`aml_cash_limit_amount/currency`, `aml_cash_limit_operator` in `{"lt", "lte"}`, `policy_status` in `{"in_force", "enacted_pending"}`) belong in `data/cash_acceptance_policies.json` (100% deep URLs required).

## Licensing of Contributions

- Code, scripts, examples, tests, and CI configuration (`scripts/`, `examples/`, `tests/`, `.github/`): **MIT License** ([`LICENSE-CODE`](LICENSE-CODE)).
- Dataset tables, compiled artifacts, schemas, metadata, and documentation (`data/`, `dist/`, `schema/`, `datapackage.json`, `*.md`): **CC-BY-4.0** ([`LICENSE-DATA`](LICENSE-DATA)).

## Peer-Review Attestations

Qualified local legal practitioners, economists, or central bank reviewers can record `reviewed_by` (name, affiliation, ORCID, or handle) and `review_date` (`YYYY-MM-DD`) via PR or using the [Peer Review Issue Template](.github/ISSUE_TEMPLATE/peer-review.yml).

## Local Verification

For data PRs, validate, rebuild, run unit tests, and run an **incremental URL check** only on the files you changed (so unrelated flaky servers do not block your PR):

```bash
pip install -r requirements.txt
python scripts/validate.py
python scripts/build.py
python -m unittest discover -s tests -v
python scripts/audit_urls.py --files data/rules/<iso>.json --fail-on-hard-errors
```

Full-repository link audits run monthly via `.github/workflows/link-check.yml`.
