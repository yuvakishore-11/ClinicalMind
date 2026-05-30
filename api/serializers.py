from rest_framework import serializers
from .models import DischargeAnalysis


class AnalyzeRequestSerializer(serializers.Serializer):
    text = serializers.CharField(min_length=50)


class DischargeAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = DischargeAnalysis
        fields = [
            "id",
            "diagnosis",
            "secondary_diagnoses",
            "medications",
            "follow_up",
            "llm_risk",
            "rule_risk",
            "final_risk_level",
            "risk_rationale",
            "llm_provider",
            "created_at",
        ]
