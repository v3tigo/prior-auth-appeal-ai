from __future__ import annotations

from prior_auth.generator import PriorAuthCase, PriorAuthGenerator


def test_missing_step_therapy_lowers_readiness() -> None:
    gen = PriorAuthGenerator(dry_run=True)
    res = gen.process(
        PriorAuthCase(
            case_id="PA-1",
            payer_name="Aetna",
            procedure_or_med="Knee MRI",
            diagnosis_summary="Chronic knee pain",
            prior_treatments_tried=[],
            clinical_notes="",
        )
    )
    assert res.requires_clinician_review is True
    assert len(res.missing_documentation) == 2
    assert res.approval_readiness_score < 70
