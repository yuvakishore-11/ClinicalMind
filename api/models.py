from django.db import models


class DischargeAnalysis(models.Model):
    RISK_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    raw_text = models.TextField()
    diagnosis = models.TextField(blank=True)
    secondary_diagnoses = models.JSONField(default=list)
    medications = models.JSONField(default=list)
    follow_up = models.JSONField(default=list)

    # LLM signal
    llm_risk = models.CharField(max_length=10, choices=RISK_CHOICES, default="medium")
    # Rule-based signal
    rule_risk = models.CharField(max_length=10, choices=RISK_CHOICES, default="medium")
    # Final computed risk (max of both signals)
    final_risk_level = models.CharField(max_length=10, choices=RISK_CHOICES, default="medium")
    risk_rationale = models.TextField(blank=True)

    llm_provider = models.CharField(max_length=20, default="openai")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.final_risk_level.upper()}] {self.diagnosis[:60]} ({self.created_at:%Y-%m-%d})"
