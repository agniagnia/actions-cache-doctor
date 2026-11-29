"""Typed result models used by Cache Doctor."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

Severity = Literal["error", "warning", "info"]


@dataclass(frozen=True, slots=True)
class Finding:
    rule_id: str
    severity: Severity
    message: str
    file: str
    line: int | None = None
    job: str | None = None
    step: str | None = None
    evidence: str | None = None
    recommendation: str | None = None
    reference: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
