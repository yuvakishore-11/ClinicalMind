import os
import json
import re
from dotenv import load_dotenv

load_dotenv()

EXTRACTION_PROMPT = """You are a clinical NLP assistant. Extract structured information from the hospital discharge summary below.

Return ONLY a valid JSON object with exactly these fields:
{{
  "diagnosis": "primary diagnosis as a concise string",
  "secondary_diagnoses": ["list", "of", "secondary diagnoses"],
  "medications": ["medication name + dose", ...],
  "follow_up": ["follow-up action 1", "follow-up action 2", ...],
  "risk_level": "low" | "medium" | "high",
  "risk_rationale": "brief explanation of the assigned risk level"
}}

Rules for risk_level:
- high: life-threatening diagnoses (MI, sepsis, stroke, major organ failure), ICU admission, vasopressors, multiple critical comorbidities
- medium: serious but stable conditions, significant comorbidities, complex medication regimens
- low: routine surgical or medical admissions with uncomplicated courses

Discharge Summary:
---
{text}
---

Return only the JSON object, no markdown fences, no extra text."""


def _parse_llm_json(raw: str) -> dict:
    raw = raw.strip()
    # Strip markdown code fences if the model returns them anyway
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)


def extract_with_openai(discharge_text: str) -> dict:
    from openai import OpenAI

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = EXTRACTION_PROMPT.format(text=discharge_text)

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    raw = response.choices[0].message.content
    return _parse_llm_json(raw)


def extract_with_gemini(discharge_text: str) -> dict:
    import google.generativeai as genai

    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model = genai.GenerativeModel("gemini-1.5-flash")
    prompt = EXTRACTION_PROMPT.format(text=discharge_text)

    response = model.generate_content(prompt)
    return _parse_llm_json(response.text)


def extract_clinical_entities(discharge_text: str) -> dict:
    """
    Main entry point. Dispatches to the configured LLM provider and returns
    a normalized extraction dict.
    """
    provider = os.getenv("LLM_PROVIDER", "openai").lower()

    if provider == "gemini":
        result = extract_with_gemini(discharge_text)
    else:
        result = extract_with_openai(discharge_text)

    # Normalize fields so the rest of the pipeline can trust types
    result.setdefault("diagnosis", "")
    result.setdefault("secondary_diagnoses", [])
    result.setdefault("medications", [])
    result.setdefault("follow_up", [])
    result.setdefault("risk_level", "medium")
    result.setdefault("risk_rationale", "")

    if not isinstance(result["secondary_diagnoses"], list):
        result["secondary_diagnoses"] = [result["secondary_diagnoses"]]
    if not isinstance(result["medications"], list):
        result["medications"] = [result["medications"]]
    if not isinstance(result["follow_up"], list):
        result["follow_up"] = [result["follow_up"]]

    return result
