from typing import Literal

from pydantic import BaseModel


class AIResult(BaseModel):
    """Output analisis Gemini. Skema di docs/ROADMAP.md, bagian "Output AI"."""

    risk_level: Literal["tinggi", "sedang", "rendah"]
    scam_type: str
    reasons: list[str]
    advice: list[str]
    urls_found: list[str] = []
