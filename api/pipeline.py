"""
Standalone pipeline runner — useful for batch processing or CLI testing.
"""
from .llm_extractor import extract_clinical_entities
from .risk_scorer import compute_final_risk


def run_pipeline(discharge_text: str) -> dict:
    extracted = extract_clinical_entities(discharge_text)
    risk = compute_final_risk(extracted)
    return {
        "diagnosis": extracted["diagnosis"],
        "secondary_diagnoses": extracted["secondary_diagnoses"],
        "medications": extracted["medications"],
        "follow_up": extracted["follow_up"],
        "llm_risk": risk["llm_risk"],
        "rule_risk": risk["rule_risk"],
        "final_risk_level": risk["final_risk_level"],
        "risk_rationale": risk["risk_rationale"],
    }
