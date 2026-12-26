# Healthcare Ops AI: Prior-Authorization & Denial Appeal Generator

Automates insurance prior-authorization completeness checks, flags missing step-therapy or clinical notes, and drafts evidence-grounded payer appeal letters for clinician sign-off.

```bash
pip install -e ".[dev]"
pytest -v
prior-auth --input samples/denial_case.json --dry-run
```


---

## Demo (Dry-Run Output)

**Command:**
```bash
PYTHONPATH=src python3 -m prior_auth.cli --input samples/denial_case.json --dry-run
```

**Captured Output (`output/appeal_packet.json`):**
```json
{
  "case_id": "PA-2026-441",
  "payer_name": "BlueCross Health",
  "procedure_or_med": "Lumbar Spine MRI without contrast",
  "requires_clinician_review": true,
  "missing_documentation": [],
  "approval_readiness_score": 85,
  "medical_necessity_summary": "Lumbar Spine MRI without contrast is medically necessary for Persistent L5 radiculopathy with 8 weeks of lower back pain after inadequate response to 6 weeks physical therapy, Oral NSAIDs.",
  "confidence": 0.9,
  "mode": "dry_run"
}
```

## Test Results

**Command:** `PYTHONPATH=src pytest tests -v`
```text
tests/test_prior_auth.py::test_missing_step_therapy_lowers_readiness PASSED [100%]
1 passed in 0.24s
```

## Limitations
- **Payer Policy Rules Not Embedded:** Readiness scoring checks general documentation completeness (clinical rationale, conservative/step therapy, diagnostic support) rather than payer-specific LCD/NCD medical policies.
- **Clinician Sign-Off Required:** `requires_clinician_review` is always `true`; generated appeal letters must be reviewed and signed by a licensed clinician before submission.
- **No Payer Portal Integration:** Outputs JSON appeal packets locally; automated ePA/FHIR Da Vinci PAS submission is not included.
