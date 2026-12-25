# Release & Academic Archival Checklist (`v1.0.0`)

Follow these steps to publish `global-legal-tender-limits` `v1.0.0` as an immutable, citable open-science release with zero promotional noise.

## 1. Local Pre-Release Verification

```bash
pip install -r requirements.txt
python scripts/validate.py
python scripts/build.py
python scripts/generate_overview_svg.py
python scripts/package_release.py
python -m unittest discover -s tests -v
python scripts/audit_urls.py --fail-on-hard-errors
```

## 2. Publish GitHub Repository & Tag Release `v1.0.0`

1. Create public repository `https://github.com/86hc-compliance/global-legal-tender-limits` (empty, no auto-README).
2. Confirm clean repo root (no `.env`, scratch files, `build/`, or unrelated files).
3. Push repository and tag `v1.0.0`:
   ```bash
   git tag -a v1.0.0 -m "v1.0.0: First public release — 259 jurisdictions, 155 ISO 4217 currencies, 156/158 primary-statute/treaty files, 100% G20 cash/AML policies"
   git push origin main --tags
   ```
4. Verify `.github/workflows/ci.yml` passes on GitHub Actions (committed `SHA256SUMS.txt` check, deterministic CSV/JSON diff, SQLite semantic/unit tests).
5. Create a GitHub Release for `v1.0.0` attaching `dist/legal_tender.sqlite`, `dist/legal_tender_full.csv`, `dist/legal_tender_effective.csv`, `dist/cash_acceptance_policies.csv`, `dist/coverage_matrix.json`, `dist/legal_tender_full.json`, `dist/SHA256SUMS.txt`, and `assets/global-overview.svg`.

## 3. Mint Permanent DOI via Zenodo

1. Sign in to [Zenodo](https://zenodo.org/) → **GitHub** integration → enable `86hc-compliance/global-legal-tender-limits`.
2. Publish GitHub Release `v1.0.0` — Zenodo automatically reads `.zenodo.json` and mints both a **version DOI** and a **concept DOI** ("cite all versions").
3. Backfill the minted DOI into `CITATION.cff` (`doi: 10.5281/zenodo.XXXXXXX`), `README.md`, and `README.zh-CN.md` as a follow-up patch (`v1.0.1`).

## 4. Multi-Platform Open-Data Mirror Sync (Self-Contained Staging Bundles)

Always stage clean bundles via `python scripts/package_release.py` (never run `kaggle datasets create -p .` from the repo root):

- **Hugging Face Datasets**: Upload contents of `build/huggingface/` (uses `platforms/huggingface/README.md`, trimmed `datapackage.json` with 0 dangling paths, and `assets/global-overview.svg`).
- **Kaggle Datasets**: Run `kaggle datasets create -p build/kaggle` (uses `platforms/kaggle/dataset-metadata.json` with subtitle + resources, rewritten absolute GitHub links in `README.md`, and trimmed `datapackage.json`).
- **Datasette Lite Smoke Check**: Confirm `https://lite.datasette.io/?url=https://raw.githubusercontent.com/86hc-compliance/global-legal-tender-limits/main/dist/legal_tender.sqlite` opens cleanly in a browser after push.
- **OSF / Figshare**: Mirror the GitHub Release archive with the minted Zenodo DOI linked under `related_identifiers`.
- **Optional Wayback Snapshot Backfill**: Trigger `.github/workflows/archive-snapshots.yml` manually on GitHub Actions (`workflow_dispatch`) to backfill strictly confirmed HTTP 200 snapshots.
