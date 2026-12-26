# Healthcare Ops AI: Prior-Authorization & Denial Appeal Generator

Automates insurance prior-authorization completeness checks, flags missing step-therapy or clinical notes, and drafts evidence-grounded payer appeal letters for clinician sign-off.

```bash
pip install -e ".[dev]"
pytest -v
prior-auth --input samples/denial_case.json --dry-run
```
