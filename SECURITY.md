# Security Policy & Data Integrity Reporting

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `1.x` | Yes |
| `< 1.0.0` | No (upgrade to latest release) |

## Reporting a Vulnerability or Integrity Issue

If you discover:
- A security issue in `scripts/*.py`, `examples/check_payment.py`, or GitHub Actions workflows (e.g., command injection, unsafe path handling, dependency vulnerability);
- A tampered artifact whose SHA-256 hash does not match `dist/SHA256SUMS.txt` or Zenodo release checksums; or
- A fabricated, compromised, or malicious `source_url` / `archive_url` inside `data/`,

please report it **privately** using GitHub Security Advisories (`Security` → `Report a vulnerability`) or by emailing `compliance@86hc.com` with subject `[SECURITY] global-legal-tender-limits`.

For ordinary statutory updates or corrections (e.g., newly enacted coin caps, withdrawn banknotes, updated effective dates), please open a public issue using the [Law Update Issue Template](.github/ISSUE_TEMPLATE/law-update.yml).

## Response Targets

- Acknowledgement: within 3 business days.
- Triage and remediation plan for confirmed integrity or security issues: within 7 business days.
