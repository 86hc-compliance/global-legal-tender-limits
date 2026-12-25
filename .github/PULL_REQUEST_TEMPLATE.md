## Summary

- Affected layer (`data/rules/*.json`, `data/rule_inheritance.json`, `data/cash_acceptance_policies.json`, `scripts/`, `docs/`):
- Jurisdiction / currency code(s) touched:

## Primary Source Evidence (Required for Data Changes)

- Official statute / central bank / treaty URL (deep link, no Wikipedia/homepages/mirrors):
- Effective date (`YYYY-MM-DD`):
- Verbatim clause excerpt (if proposing `primary_statute_verbatim` or `monetary_treaty`):

## Verification Checklist

- [ ] `python scripts/validate.py` passed locally
- [ ] `python scripts/build.py` executed and updated `dist/` + `datapackage.json` (if data/schema changed)
- [ ] `python -m unittest discover -s tests -v` passed locally
- [ ] `python scripts/audit_urls.py --files <changed-json-files> --fail-on-hard-errors` passed locally
- [ ] No fabricated `archive_url`, `effective_date`, or speculative numeric caps
- [ ] Neutral ISO 3166 nomenclature preserved
- [ ] Agree to dual licensing: MIT for code (`LICENSE-CODE`), CC-BY-4.0 for data/docs (`LICENSE-DATA`)
