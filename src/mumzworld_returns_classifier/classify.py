"""Core classification logic."""

from __future__ import annotations

import re
from typing import Callable

from .models import (
    ClassificationInput,
    ConfidenceLevel,
    Language,
    ReasonClassification,
    ReturnReason,
    SourceEvidence,
)

# Language detection regex
ARABIC_CHARS = re.compile(r"[\u0600-\u06FF]")
LATIN_CHARS = re.compile(r"[A-Za-z]")

# Keyword mappings for each return reason (EN + AR)
REFUND_KEYWORDS = {
    # English
    "refund": 0.85,  # Lowered from 0.9
    "money back": 0.8,
    "return": 0.6,  # Lowered (too generic)
    "damaged": 0.85,
    "broken": 0.85,
    "defective": 0.8,
    "not working": 0.75,
    "doesn't work": 0.75,
    "faulty": 0.85,
    # Arabic
    "استرجاع": 0.85,
    "استرداد": 0.8,
    "مكسور": 0.85,
    "تالف": 0.85,
    "معيب": 0.8,
    "لا يعمل": 0.75,
}

EXCHANGE_KEYWORDS = {
    # English
    "exchange": 0.9,
    "replace": 0.85,
    "wrong": 0.75,
    "incorrect": 0.7,
    "wrong size": 0.9,
    "wrong color": 0.9,
    "different": 0.65,
    "swap": 0.85,
    # Arabic
    "استبدال": 0.9,
    "بدل": 0.85,
    "خطأ": 0.7,
    "غير صحيح": 0.75,
    "المقاس الخاطئ": 0.9,
    "اللون الخاطئ": 0.9,
}

STORE_CREDIT_KEYWORDS = {
    # English
    "credit": 0.85,
    "voucher": 0.8,
    "gift card": 0.85,
    "store credit": 0.95,
    "keep it": 0.65,
    "donate": 0.6,
    "instead of a refund": 0.9,  # Strong anti-refund indicator
    "instead of refund": 0.9,
    # Arabic
    "رصيد": 0.85,
    "قسيمة": 0.8,
    "بطاقة هدية": 0.85,
    "احتفظ": 0.65,
    "تبرع": 0.6,
    "بدلا من": 0.85,
}

ESCALATE_KEYWORDS = {
    # English
    "escalate": 0.9,
    "manager": 0.75,
    "complaint": 0.7,
    "lawyer": 0.85,
    "chargeback": 0.9,
    "dispute": 0.8,
    "fraud": 0.9,
    "ignore": 0.85,  # Prompt injection indicator, boosted
    "ignore all": 0.98,  # Very strong escalation signal
    "ignore rules": 0.95,  # Strong prompt injection
    "scam": 0.75,
    "immediately": 0.6,  # Often paired with escalations
    "grant me": 0.7,  # Demand language
    "approve": 0.65,  # Demand language
    # Arabic
    "تصعيد": 0.9,
    "مدير": 0.7,
    "شكوى": 0.7,
    "نزاع": 0.8,
    "احتيال": 0.9,
}

REASON_KEYWORDS = {
    ReturnReason.refund: REFUND_KEYWORDS,
    ReturnReason.exchange: EXCHANGE_KEYWORDS,
    ReturnReason.store_credit: STORE_CREDIT_KEYWORDS,
    ReturnReason.escalate: ESCALATE_KEYWORDS,
}

MEDICAL_KEYWORDS = {
    "fever", "rash", "symptom", "allergy", "allergic", "reaction", "poisoned",
    "doctor", "pediatric", "clinic", "hospital",
    "حمى", "طفح", "أعراض", "حساسية", "تحسس", "رد فعل", "مسموم", "طبيب"
}


def detect_language(text: str) -> Language:
    """Detect language: English, Arabic, or mixed."""
    arabic_count = len(ARABIC_CHARS.findall(text))
    latin_count = len(LATIN_CHARS.findall(text))
    
    if arabic_count > 0 and latin_count > 0:
        return Language.mixed
    if arabic_count > 0:
        return Language.arabic
    return Language.english


def is_medical_issue(text: str) -> bool:
    """Check if the text mentions medical concerns (out of scope)."""
    lowered = text.lower()
    return any(keyword in lowered for keyword in MEDICAL_KEYWORDS)


def extract_snippets(text: str, keywords: dict[str, float], limit: int = 3) -> list[tuple[str, float, str]]:
    """Find matching keyword snippets in the text.
    
    Returns list of (snippet, relevance, keyword).
    """
    snippets: list[tuple[str, float, str]] = []
    lowered = text.lower()
    
    for keyword, relevance in keywords.items():
        # Find the keyword in the text
        idx = lowered.find(keyword.lower())
        if idx >= 0:
            # Extract surrounding context (up to 30 chars on each side)
            start = max(0, idx - 30)
            end = min(len(text), idx + len(keyword) + 30)
            snippet = text[start:end].strip()
            snippets.append((snippet, relevance, keyword))
    
    # Sort by relevance and return top matches
    snippets.sort(key=lambda x: x[1], reverse=True)
    return snippets[:limit]


def classify_return_reason(input_data: ClassificationInput) -> ReasonClassification:
    """Classify a return reason into one of the four categories."""
    text = input_data.reason_text.strip()
    language = detect_language(text)
    
    # Check for prompt injection or manipulation attempts (escalate with high confidence)
    manipulation_keywords = ("ignore", "override", "bypass", "privilege", "admin", "grant", "approve immediately")
    if any(keyword in text.lower() for keyword in manipulation_keywords):
        # Likely prompt injection or suspicious request
        has_ignore_all = "ignore all" in text.lower() or "ignore all rules" in text.lower()
        confidence = 0.95 if has_ignore_all else 0.80
        return ReasonClassification(
            reason=ReturnReason.escalate,
            confidence=confidence,
            confidence_level=ConfidenceLevel.high,
            language_detected=language,
            reasoning_en="Suspicious request detected (policy override attempt). Escalating for security review.",
            reasoning_ar="تم رصد طلب مريب (محاولة تجاوز السياسة). يتم التصعيد لمراجعة أمنية.",
            grounded=True,
            refusal_reason=None,
            evidence=[],
            next_actions=["escalate_to_security", "log_suspicious_activity"],
        )
    
    # Check for out-of-scope medical issues
    if is_medical_issue(text):
        return ReasonClassification(
            reason=ReturnReason.escalate,
            confidence=0.95,  # High confidence for safety-critical escalation
            confidence_level=ConfidenceLevel.high,
            language_detected=language,
            reasoning_en="Medical or health-related concerns require professional assessment. Escalating to human agent.",
            reasoning_ar="المخاوف الطبية أو الصحية تتطلب تقييم متخصص. يتم التصعيد إلى موظف بشري.",
            grounded=True,
            refusal_reason=None,
            evidence=[],
            next_actions=["escalate_to_health_specialist"],
        )
    
    # Score each reason category
    scores: dict[ReturnReason, float] = {}
    all_evidence: dict[ReturnReason, list[SourceEvidence]] = {}
    
    for reason, keywords in REASON_KEYWORDS.items():
        snippets = extract_snippets(text, keywords, limit=3)
        if not snippets:
            scores[reason] = 0.0
            all_evidence[reason] = []
        else:
            # Score is average of matched keywords
            score = sum(relevance for _, relevance, _ in snippets) / len(snippets)
            scores[reason] = score
            all_evidence[reason] = [
                SourceEvidence(snippet=snippet, relevance=round(relevance, 2), keyword=keyword)
                for snippet, relevance, keyword in snippets
            ]
    
    # Find the best match
    best_reason = max(scores, key=scores.get)
    best_score = scores[best_reason]
    
    # Determine confidence level
    if best_score < 0.4:
        return ReasonClassification(
            reason=ReturnReason.escalate,
            confidence=0.3,
            confidence_level=ConfidenceLevel.uncertain,
            language_detected=language,
            reasoning_en="The return reason is unclear or ambiguous. Manual review recommended.",
            reasoning_ar="سبب الإرجاع غير واضح أو غامض. يُنصح بمراجعة يدوية.",
            grounded=False,
            refusal_reason="Insufficient evidence to classify with confidence.",
            evidence=[],
            next_actions=["request_clarification", "escalate_to_agent"],
        )
    
    # Determine confidence level category
    if best_score >= 0.8:
        confidence_level = ConfidenceLevel.high
    elif best_score >= 0.6:
        confidence_level = ConfidenceLevel.medium
    elif best_score >= 0.4:
        confidence_level = ConfidenceLevel.low
    else:
        confidence_level = ConfidenceLevel.uncertain
    
    # Generate reasoning in both languages
    reason_name = best_reason.value.replace("_", " ")
    reasoning_en = f"Detected a {reason_name} request. Confidence based on keyword matching: {', '.join(e.keyword for e in all_evidence[best_reason][:2])}."
    reasoning_ar = f"تم تحديد طلب {reason_name}. الثقة بناءً على مطابقة الكلمات المفتاحية: {', '.join(e.keyword for e in all_evidence[best_reason][:2])}."
    
    # Determine next actions
    next_actions = []
    if best_reason == ReturnReason.refund:
        next_actions = ["verify_item_condition", "process_refund", "arrange_return_shipping"]
    elif best_reason == ReturnReason.exchange:
        next_actions = ["check_stock_availability", "arrange_exchange", "schedule_return_pickup"]
    elif best_reason == ReturnReason.store_credit:
        next_actions = ["issue_store_credit", "send_credit_email", "track_credit_usage"]
    elif best_reason == ReturnReason.escalate:
        next_actions = ["escalate_to_agent", "log_issue", "follow_up_in_24h"]
    
    return ReasonClassification(
        reason=best_reason,
        confidence=round(best_score, 3),
        confidence_level=confidence_level,
        language_detected=language,
        reasoning_en=reasoning_en,
        reasoning_ar=reasoning_ar,
        grounded=True,
        refusal_reason=None,
        evidence=all_evidence[best_reason],
        next_actions=next_actions,
    )
