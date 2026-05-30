"""
Risk scoring engine.

Combines two signals:
1. Rule-based scoring from extracted clinical entities (diagnosis keywords,
   medication count, follow-up complexity, ICU indicators).
2. LLM's own risk assessment from the extraction step.

Final risk is the higher of the two signals — conservative by design.
"""

HIGH_RISK_KEYWORDS = [
    "sepsis", "septic shock",
    "myocardial infarction", "stemi", "nstemi", "cardiac arrest",
    "stroke", "ischemic stroke", "hemorrhagic stroke",
    "pulmonary embolism",
    "respiratory failure",
    "acute kidney injury",
    "liver failure", "hepatic failure",
    "diabetic ketoacidosis", "dka",
    "meningitis", "encephalitis",
    "icu", "intensive care",
    "vasopressor", "intubation", "mechanical ventilation",
]

MEDIUM_RISK_KEYWORDS = [
    "pneumonia", "copd", "exacerbation",
    "heart failure", "chf", "atrial fibrillation",
    "deep vein thrombosis", "dvt",
    "hypertensive", "hypertension",
    "diabetes", "diabetic",
    "renal", "kidney",
    "cancer", "malignancy", "chemotherapy",
    "fracture", "fall",
    "infection", "cellulitis",
]

RISK_ORDER = {"low": 0, "medium": 1, "high": 2}
RISK_LABELS = {0: "low", 1: "medium", 2: "high"}


def _rule_based_score(extracted: dict) -> str:
    """Return 'low', 'medium', or 'high' from rule-based heuristics."""
    score = 0

    combined_text = " ".join([
        extracted.get("diagnosis", ""),
        " ".join(extracted.get("secondary_diagnoses", [])),
    ]).lower()

    for kw in HIGH_RISK_KEYWORDS:
        if kw in combined_text:
            score = max(score, 2)
            break

    if score < 2:
        for kw in MEDIUM_RISK_KEYWORDS:
            if kw in combined_text:
                score = max(score, 1)
                break

    # More than 5 medications → at least medium complexity
    if len(extracted.get("medications", [])) > 5:
        score = max(score, 1)

    # More than 3 follow-up actions → at least medium
    if len(extracted.get("follow_up", [])) > 3:
        score = max(score, 1)

    return RISK_LABELS[score]


def compute_final_risk(extracted: dict) -> dict:
    """
    Returns a dict with:
      - final_risk_level: the computed risk
      - rule_risk: rule-based signal
      - llm_risk: LLM's signal
      - risk_rationale: combined explanation
    """
    rule_risk = _rule_based_score(extracted)
    llm_risk = extracted.get("risk_level", "medium").lower()
    if llm_risk not in RISK_ORDER:
        llm_risk = "medium"

    # Take the more conservative (higher) of the two signals
    final_risk = RISK_LABELS[max(RISK_ORDER[rule_risk], RISK_ORDER[llm_risk])]

    rationale_parts = []
    if extracted.get("risk_rationale"):
        rationale_parts.append(f"LLM: {extracted['risk_rationale']}")
    rationale_parts.append(
        f"Rule engine flagged '{rule_risk}' based on diagnosis keywords and complexity."
    )
    if rule_risk != llm_risk:
        rationale_parts.append(
            f"Signals differed (LLM={llm_risk}, rules={rule_risk}); escalated to '{final_risk}'."
        )

    return {
        "final_risk_level": final_risk,
        "rule_risk": rule_risk,
        "llm_risk": llm_risk,
        "risk_rationale": " ".join(rationale_parts),
    }
