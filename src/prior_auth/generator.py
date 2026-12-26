"""Pydantic schemas and prior-authorization completeness + appeal generator."""

from __future__ import annotations

import json
import os
import time
from typing import Any, Literal

import requests
from pydantic import BaseModel, Field, ValidationError


class PriorAuthCase(BaseModel):
    case_id: str
    payer_name: str
    procedure_or_med: str
    diagnosis_summary: str
    prior_treatments_tried: list[str] = Field(default_factory=list)
    denial_reason: str = ""
    clinical_notes: str = ""


class AppealDraftAI(BaseModel):
    medical_necessity_summary: str
    missing_documentation: list[str] = Field(default_factory=list)
    appeal_letter: str
    approval_readiness_score: int = Field(..., ge=0, le=100)
    confidence: float = Field(..., ge=0.0, le=1.0)


class PriorAuthOutput(BaseModel):
    case_id: str
    payer_name: str
    procedure_or_med: str
    requires_clinician_review: bool
    missing_documentation: list[str]
    approval_readiness_score: int
    medical_necessity_summary: str
    appeal_letter: str
    confidence: float
    mode: Literal["live", "dry_run"]


SYSTEM_PROMPT = """You are a healthcare revenue-cycle and prior-authorization specialist.
Draft a concise, evidence-grounded medical necessity summary and appeal letter.
Return ONLY valid JSON:
- "medical_necessity_summary": 2-sentence clinical justification
- "missing_documentation": array of any missing items needed by payer
- "appeal_letter": formal payer appeal letter referencing failed prior therapies
- "approval_readiness_score": integer 0-100
- "confidence": float 0.0-1.0
"""


def _extract_json(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    return json.loads(cleaned)


class PriorAuthGenerator:
    def __init__(
        self,
        api_key: str = "",
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        dry_run: bool = False,
    ) -> None:
        self.api_key = api_key.strip()
        self.base_url = base_url.strip().rstrip("/")
        self.model = model.strip()
        self.dry_run = dry_run or not bool(self.api_key)
        self.session = requests.Session()

    @classmethod
    def from_env(cls, force_dry_run: bool = False) -> PriorAuthGenerator:
        return cls(
            api_key=os.getenv("LLM_API_KEY", ""),
            base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            dry_run=force_dry_run,
        )

    def process(self, case: PriorAuthCase) -> PriorAuthOutput:
        missing: list[str] = []
        if not case.prior_treatments_tried:
            missing.append("Documented step-therapy / prior treatments tried")
        if not case.clinical_notes.strip():
            missing.append("Supporting clinical progress notes")

        if self.dry_run:
            ai = AppealDraftAI(
                medical_necessity_summary=(
                    f"{case.procedure_or_med} is medically necessary for "
                    f"{case.diagnosis_summary} after inadequate response to "
                    f"{', '.join(case.prior_treatments_tried) or 'conservative care'}."
                ),
                missing_documentation=missing,
                appeal_letter=(
                    f"Dear {case.payer_name} Medical Director,\n\n"
                    f"We are appealing the denial ({case.denial_reason or 'medical necessity'}) "
                    f"for {case.procedure_or_med}. The patient has documented "
                    f"{case.diagnosis_summary} and has failed standard first-line options."
                    "\n\nSincerely,\nClinical Ops"
                ),
                approval_readiness_score=85 if not missing else 55,
                confidence=0.90,
            )
            mode: Literal["live", "dry_run"] = "dry_run"
        else:
            ai = self._call_llm(case)
            mode = "live"

        combined_missing = list(dict.fromkeys(missing + ai.missing_documentation))
        return PriorAuthOutput(
            case_id=case.case_id,
            payer_name=case.payer_name,
            procedure_or_med=case.procedure_or_med,
            requires_clinician_review=True,
            missing_documentation=combined_missing,
            approval_readiness_score=ai.approval_readiness_score,
            medical_necessity_summary=ai.medical_necessity_summary,
            appeal_letter=ai.appeal_letter,
            confidence=ai.confidence,
            mode=mode,
        )

    def _call_llm(self, case: PriorAuthCase) -> AppealDraftAI:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": case.model_dump_json()},
        ]
        last_err: Exception | None = None
        for attempt in range(1, 4):
            try:
                resp = self.session.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "response_format": {"type": "json_object"},
                        "temperature": 0.1,
                        "messages": messages,
                    },
                    timeout=30,
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return AppealDraftAI.model_validate(_extract_json(content))
            except (json.JSONDecodeError, ValidationError, requests.RequestException) as err:
                last_err = err
                if attempt < 3:
                    time.sleep(attempt)
        raise RuntimeError(f"Prior-auth generation failed: {last_err}")
