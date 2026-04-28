"""Pydantic models for return reason classification."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReturnReason(str, Enum):
    """Valid return reason categories."""
    refund = "refund"
    exchange = "exchange"
    store_credit = "store_credit"
    escalate = "escalate"


class Language(str, Enum):
    """Supported languages."""
    english = "english"
    arabic = "arabic"
    mixed = "mixed"


class ConfidenceLevel(str, Enum):
    """Confidence categorization."""
    high = "high"
    medium = "medium"
    low = "low"
    uncertain = "uncertain"


class ClassificationInput(BaseModel):
    """Input for classification."""
    model_config = ConfigDict(extra="forbid")
    
    reason_text: str = Field(min_length=1, description="Customer's return reason in EN or AR")
    order_id: str | None = None
    customer_language_hint: Literal["english", "arabic"] | None = None


class SourceEvidence(BaseModel):
    """Evidence snippet from the input that supports the classification."""
    model_config = ConfigDict(extra="forbid")
    
    snippet: str = Field(description="Exact phrase from the input text")
    relevance: float = Field(ge=0.0, le=1.0, description="How well this supports the classification")
    keyword: str = Field(description="The keyword that matched")


class ReasonClassification(BaseModel):
    """Structured output from the classifier."""
    model_config = ConfigDict(extra="forbid")
    
    reason: ReturnReason
    confidence: float = Field(ge=0.0, le=1.0, description="Numerical confidence score")
    confidence_level: ConfidenceLevel
    language_detected: Language
    reasoning_en: str = Field(description="Why we chose this classification in English")
    reasoning_ar: str = Field(description="Why we chose this classification in Arabic")
    grounded: bool = Field(description="Is this grounded in the input text?")
    refusal_reason: str | None = Field(default=None, description="If not classifiable, why not")
    evidence: list[SourceEvidence] = Field(default_factory=list, description="Supporting snippets from input")
    next_actions: list[str] = Field(default_factory=list, description="Suggested next steps")
